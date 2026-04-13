import math
import uuid
import logging
import time
from datetime import datetime
from urllib.parse import urlparse, urlencode, parse_qsl, urlunparse

import requests

from .config import LOCATION

log = logging.getLogger(__name__)

_API_URL  = "https://www.stepstone.de/public-api/resultlist/unifiedResultlist"
_BASE_URL = "https://www.stepstone.de"
_ITEMS_PER_PAGE = 20
_PAGE_DELAY     = 1.0


def _age_param(hours_old: int) -> str:
    return "age_1" if hours_old <= 24 else "age_7"


def _slug(text: str) -> str:
    return text.lower().replace(" ", "-")


def _search_url(keyword: str, page: int, age: str, cl_params: str = "") -> str:
    kw_slug  = _slug(keyword)
    loc_slug = _slug(LOCATION)
    return f"{_BASE_URL}/work/{kw_slug}/in-{loc_slug}?sort=2&page={page}&ag={age}{cl_params}"


# StepStone career-level (cl) URL param — values from StepStone.de URL facets
_EXPERIENCE_TO_CL: dict[str, int] = {
    "internship":       4,
    "entry_level":      1,
    "associate":        2,
    "mid_senior_level": 2,
    "director":         3,
    "executive":        3,
}


def _build_cl_params(experience_levels: list[str]) -> str:
    seen: set[int] = set()
    parts: list[str] = []
    for lvl in experience_levels:
        val = _EXPERIENCE_TO_CL.get(lvl)
        if val is not None and val not in seen:
            seen.add(val)
            parts.append(f"cl={val}")
    return ("&" + "&".join(parts)) if parts else ""


def _post_page(search_url: str, user_hash: str) -> dict:
    payload = {
        "url":      search_url,
        "lang":     "en",
        "siteId":   250,
        "userData": {"userHashId": user_hash},
        "fields":   ["items", "pagination"],
    }
    headers = {
        "Content-Type": "application/json",
        "User-Agent":   "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Accept":       "application/json",
    }
    resp = requests.post(_API_URL, json=payload, headers=headers, timeout=20)
    resp.raise_for_status()
    return resp.json()


def _parse_date(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except Exception:
        return None


_TRACKING_PARAMS = frozenset({"rltr", "cid", "utm_source", "utm_medium", "utm_campaign"})


def _normalize_url(raw: str) -> str:
    if not raw.startswith("http"):
        raw = _BASE_URL + raw
    parsed = urlparse(raw)
    clean_qs = urlencode([(k, v) for k, v in parse_qsl(parsed.query) if k not in _TRACKING_PARAMS])
    return urlunparse(parsed._replace(query=clean_qs))


def fetch(
    categories: dict[str, list[str]],
    hours_old: int,
    results_per_category: int,
    experience_levels: list[str] | None = None,
) -> list[dict]:
    age       = _age_param(hours_old)
    max_pages = max(1, math.ceil(results_per_category / _ITEMS_PER_PAGE))
    cl_params = _build_cl_params(experience_levels or [])
    if cl_params:
        log.info(f"  [stepstone] Career-level filter: {cl_params.lstrip('&')}")
    all_jobs: list[dict] = []
    seen_ids: set[str]   = set()

    for category, keywords in categories.items():
        for keyword in keywords:
            user_hash = str(uuid.uuid4())
            log.info(f"  [stepstone] [{category}] Keyword: {keyword!r}")

            try:
                data       = _post_page(_search_url(keyword, 1, age, cl_params), user_hash)
                pagination = data.get("pagination", {})
                total      = pagination.get("totalCount", 0)
                page_count = min(pagination.get("pageCount", 1), max_pages)
                log.info(
                    f"  [stepstone] [{category}] {keyword!r}: "
                    f"{total} total, fetching {page_count} page(s)"
                )

                raw_items = list(data.get("items", []))

                for page in range(2, page_count + 1):
                    time.sleep(_PAGE_DELAY)
                    try:
                        page_data = _post_page(_search_url(keyword, page, age, cl_params), user_hash)
                        raw_items.extend(page_data.get("items", []))
                    except Exception as e:
                        log.warning(f"  [stepstone] [{category}] page {page} error: {e}")
                        break

            except Exception as e:
                log.error(f"  [stepstone] [{category}] Failed for {keyword!r}: {e}")
                continue

            # StepStone sometimes pads results beyond totalCount — honour it
            relevant_items = raw_items[:total] if total else raw_items

            cat_count = 0
            for item in relevant_items:
                jid = str(item.get("id", "")).strip()
                if not jid or jid in seen_ids:
                    continue
                seen_ids.add(jid)

                all_jobs.append({
                    "job_url":        _normalize_url(item.get("url", "")),
                    "title":          item.get("title", ""),
                    "company":        item.get("companyName", ""),
                    "location":       item.get("location", LOCATION),
                    "description":    item.get("textSnippet", ""),
                    "date_posted":    _parse_date(item.get("datePosted")),
                    "is_reposted":    False,
                    "is_remote":      None,
                    "job_type":       None,
                    "job_level":      None,
                    "num_applicants": None,
                })
                cat_count += 1

            log.info(
                f"  [stepstone] [{category}] {keyword!r}: "
                f"{cat_count} new jobs (total so far: {len(all_jobs)})"
            )

    log.info(f"  [stepstone] Total unique jobs collected: {len(all_jobs)}")
    return all_jobs

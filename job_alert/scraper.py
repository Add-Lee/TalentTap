import math
import hashlib
import logging

from jobspy import scrape_jobs

from . import stepstone as _stepstone
from . import user_config
from .config import (
    KEYWORDS, CATEGORIES, LOCATION, INDEED_COUNTRY,
    EMPLOYMENT_TYPES, EXPERIENCE_LEVELS, WORK_TYPES, PROXIES,
)

log = logging.getLogger(__name__)


def job_id(job: dict) -> str:
    url = str(job.get("job_url", "")).strip()
    if url:
        return url
    blob = f"{job.get('title','')}|{job.get('company','')}|{job.get('location','')}"
    return hashlib.md5(blob.encode()).hexdigest()


def matched_keyword(job: dict) -> str:
    title = job.get("title", "").lower()
    for kw in KEYWORDS:
        if kw.lower() in title:
            return kw
    for kws in CATEGORIES.values():
        for kw in kws:
            if kw.lower() in title:
                return kw
    return "other"


def applicant_count(job: dict):
    for field in ("num_applicants", "applicants", "apply_count"):
        val = job.get(field)
        if val is None:
            continue
        if isinstance(val, float) and math.isnan(val):
            continue
        try:
            return int(val)
        except (ValueError, TypeError):
            pass
    return None


def fetch(site: str) -> list[dict]:
    if site == "stepstone":
        cfg = user_config.get()
        return _stepstone.fetch(
            categories=CATEGORIES,
            hours_old=cfg["hours_old"],
            results_per_category=cfg["results_per_category"],
            experience_levels=EXPERIENCE_LEVELS,
        )

    results  = []
    seen_ids = set()

    for category, keywords in CATEGORIES.items():
        combined = " OR ".join(f'"{k}"' for k in keywords)
        log.info(f"  [{site}] [{category}] Query: {combined}")

        cfg = user_config.get()
        kwargs = dict(
            site_name=[site],
            search_term=combined,
            location=LOCATION,
            results_wanted=cfg["results_per_category"],
            hours_old=cfg["hours_old"],
            proxies=PROXIES if PROXIES else None,
        )
        if site == "indeed":
            # Indeed's GraphQL API ignores job_type when hours_old is set;
            # experience level filtering is not supported via their API.
            kwargs["country_indeed"] = INDEED_COUNTRY
        if site == "linkedin":
            kwargs.update(
                linkedin_fetch_description=True,
                linkedin_experience_levels=EXPERIENCE_LEVELS,
                linkedin_work_types=WORK_TYPES,
                job_type=EMPLOYMENT_TYPES[0] if EMPLOYMENT_TYPES else None,
            )

        try:
            df = scrape_jobs(**kwargs)
        except Exception as e:
            log.error(f"  [{site}] [{category}] Scrape error: {e}")
            continue

        if df is None or df.empty:
            log.info(f"  [{site}] [{category}] 0 results")
            continue

        log.info(f"  [{site}] [{category}] {len(df)} raw rows")

        cat_count = 0
        for _, row in df.iterrows():
            d = row.to_dict()

            if site == "linkedin" and EMPLOYMENT_TYPES:
                job_emp = str(d.get("job_type") or "").lower().replace("-", "").replace(" ", "")
                if job_emp and not any(t in job_emp for t in EMPLOYMENT_TYPES):
                    log.info(f"  FILTER employment: {d.get('title')} | job_type={d.get('job_type')}")
                    continue

            jid = job_id(d)
            if jid in seen_ids:
                continue
            seen_ids.add(jid)
            results.append(d)
            cat_count += 1

        log.info(f"  [{site}] [{category}] {cat_count} jobs added (total so far: {len(results)})")

    log.info(f"  [{site}] {len(results)} total jobs across all categories")
    return results

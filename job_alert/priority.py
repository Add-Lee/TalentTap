from datetime import datetime, date, timedelta

from .rules import JOB_PRIORITY, JOB_TAGS, DISQUALIFIERS
from .db import _detect_lang

_IT_TERMS = frozenset({
    "developer", "entwickler",
    "engineer", "ingenieur",
    "architect", "architekt",
    "analyst",
    "devops", "sre", "sdet",
    "data ", "cloud", "platform",
    "security", "infosec",
    "frontend", "front-end", "front end",
    "backend",  "back-end",  "back end",
    "fullstack", "full stack", "full-stack",
    "ios ", "android",
    "machine learning", " ml ",
    " ai ", "artificial intelligence",
    "product owner", "product manager",
    "scrum master", "agile",
    "qa ", "quality assurance", "tester", "testing",
    "it support", "it specialist", "it administrator",
    "it manager", "it consultant",
    "software", "systems admin", "sysadmin",
    "network engineer", "infrastructure",
    "bi", "business intelligence",
})

_FRESH_HOURS = 48


def _norm(text: str) -> str:
    return (
        text
        .replace('\ufffd', 'ss')
        .replace('ß',  'ss')
        .replace('ä',  'ae')
        .replace('ö',  'oe')
        .replace('ü',  'ue')
        .replace('Ä',  'ae')
        .replace('Ö',  'oe')
        .replace('Ü',  'ue')
    )


def resolve(job: dict, site: str | None = None) -> int:
    if job.get("is_reposted"):
        return 100

    search_text = (
        str(job.get("company",     "")).lower() + " " +
        str(job.get("description", "")).lower()
    )
    search_norm = _norm(search_text)

    for keyword in DISQUALIFIERS:
        if _norm(keyword) in search_norm:
            return 100

    if job.get("desc_lang") == "de":
        return 100

    _site = site or job.get("site")
    if _site == "stepstone":
        def _to_dt(val) -> "datetime | None":
            if isinstance(val, datetime):
                return val
            if isinstance(val, date):
                return datetime(val.year, val.month, val.day)
            return None

        posted_dt = _to_dt(job.get("date_posted")) \
                 or _to_dt(job.get("found_at")) \
                 or datetime.now()

        if datetime.now(tz=posted_dt.tzinfo) - posted_dt <= timedelta(hours=_FRESH_HOURS):
            lang = job.get("desc_lang") or _detect_lang(
                str(job.get("title", "")) + " " + str(job.get("description", ""))
            )
            if lang == "en":
                title_lower = str(job.get("title", "")).lower()
                if any(term in title_lower for term in _IT_TERMS):
                    return 1

    for keyword, tier in JOB_PRIORITY.items():
        if _norm(keyword.lower()) in search_norm:
            return tier

    title_lower = str(job.get("title", "")).lower()
    if not any(term in title_lower for term in _IT_TERMS):
        return 50

    if _site == "indeed":
        return 50

    return 1


def resolve_tags(job: dict, site: str | None = None) -> list[str]:
    tags: list[str] = []
    seen: set[str] = set()

    if job.get("is_reposted"):
        tags.append("reposted")
        seen.add("reposted")

    if job.get("is_promoted"):
        tags.append("promoted")
        seen.add("promoted")

    search_text = (
        str(job.get("title",       "")).lower() + " " +
        str(job.get("company",     "")).lower() + " " +
        str(job.get("description", "")).lower()
    )

    for keyword in DISQUALIFIERS:
        if keyword in search_text:
            tags.append("german")
            seen.add("german")
            break

    _site = site or job.get("site")
    if _site == "indeed":
        rc = job.get("company_reviews_count")
        if rc is None or rc == 0:
            tags.append("no-reviews")
            seen.add("no-reviews")

    for term, label in JOB_TAGS.items():
        if term.lower() in search_text and label not in seen:
            seen.add(label)
            tags.append(label)

    return tags

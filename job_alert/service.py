import logging
from datetime import datetime

from . import db, scraper, priority
from .db import _detect_lang
from .scraper import matched_keyword, applicant_count, job_id
from .config import APPLICANT_CUTOFF, LOCATION

log = logging.getLogger(__name__)


def _process(job: dict, site: str, seen: set[str], silent: bool = False) -> str:
    jid     = job_id(job)
    count   = applicant_count(job)
    title   = job.get("title",   "Unknown role")
    company = job.get("company", "Unknown company")
    url     = job.get("job_url", "")
    keyword = matched_keyword(job)

    if "desc_lang" not in job:
        job["desc_lang"] = _detect_lang(
            str(job.get("title", "")) + " " + str(job.get("description", ""))
        )

    tier = priority.resolve(job, site=site)
    tags = priority.resolve_tags(job, site=site)

    if jid in seen:
        db.upsert_job(job, keyword, count, tier, site, tags)
        return "duplicate"
    seen.add(jid)

    if count is not None and count >= APPLICANT_CUTOFF:
        log.info(f"  SKIP  {title} @ {company} — {count} applicants >= cutoff")
        return "skipped"

    db.upsert_job(job, keyword, count, tier, site, tags)

    tag_str = f"  [{', '.join(tags)}]" if tags else ""

    if job.get("is_reposted"):
        log.info(f"  REPOST [tier={tier}]{tag_str} {title} @ {company} — {count or 'unknown'} applicants")
        return "reposted"

    if not silent:
        appl_str = str(count) if count is not None else "unknown"
        location = job.get("location", LOCATION)
        log.info(f"  NEW [tier={tier}]{tag_str} {title} @ {company} ({location}) — applicants: {appl_str}")
        log.info(f"        {url}")

    return "saved"


def initial_load(seen: set[str], site: str) -> None:
    log.info(f"[{site}] Initial load... ({len(seen)} URLs already known from DB)")
    jobs = scraper.fetch(site)
    counts: dict[str, int] = {"saved": 0, "skipped": 0, "reposted": 0, "duplicate": 0}

    for job in jobs:
        outcome = _process(job, site, seen, silent=True)
        counts[outcome] = counts.get(outcome, 0) + 1

    log.info(
        f"[{site}] Initial load done — "
        f"{counts['saved']} saved, {counts['reposted']} reposted, "
        f"{counts['skipped']} skipped, {counts['duplicate']} already known."
    )


def scan(seen: set[str], site: str) -> None:
    log.info(f"[{site}] Scanning... ({datetime.now().strftime('%H:%M:%S')})")
    jobs = scraper.fetch(site)
    counts: dict[str, int] = {"saved": 0, "skipped": 0, "reposted": 0, "duplicate": 0}

    for job in jobs:
        outcome = _process(job, site, seen, silent=False)
        counts[outcome] = counts.get(outcome, 0) + 1

    new_total = counts["saved"] + counts["reposted"]
    if new_total == 0 and counts["skipped"] == 0:
        log.info("  No new jobs found.")
    else:
        log.info(
            f"  {counts['saved']} new | {counts['reposted']} reposted | "
            f"{counts['skipped']} skipped | {counts['duplicate']} duplicates"
        )

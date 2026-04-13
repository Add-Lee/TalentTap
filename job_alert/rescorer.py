import logging
from . import db, priority
from .db import _detect_lang

log = logging.getLogger(__name__)


def rescore_all() -> tuple[int, int]:
    rows = db.load_all_jobs_for_rescore()
    if not rows:
        log.info("[rescorer] No jobs found.")
        return 0, 0

    tier_updates: list[tuple[int, str]]       = []
    tag_updates:  list[tuple[str | None, str]] = []
    lang_updates: list[tuple[str, str]]        = []

    for url, title, company, description, is_reposted, is_promoted, current_tier, site, date_posted, desc_lang, found_at, company_reviews_count in rows:
        job = {
            "title":                 title       or "",
            "company":               company     or "",
            "description":           description or "",
            "is_reposted":           is_reposted or False,
            "is_promoted":           is_promoted or False,
            "date_posted":           date_posted,
            "found_at":              found_at,
            "desc_lang":             desc_lang or "en",
            "company_reviews_count": company_reviews_count,
        }
        new_tier = priority.resolve(job, site=site)
        if new_tier != current_tier:
            tier_updates.append((new_tier, url))
            log.info(f"[rescorer] tier {current_tier} → {new_tier}  {(title or '')[:60]} @ {company or ''}")

        new_tags = priority.resolve_tags(job, site=site)
        tag_updates.append((",".join(new_tags) if new_tags else None, url))
        lang_updates.append((_detect_lang((title or "") + " " + (description or "")), url))

    db.bulk_update_tiers(tier_updates)
    db.bulk_update_tags(tag_updates)
    db.bulk_update_desc_lang(lang_updates)

    log.info(
        f"[rescorer] Checked {len(rows)} jobs — "
        f"{len(tier_updates)} tiers corrected, {len(tag_updates)} tags refreshed."
    )
    return len(rows), len(tier_updates)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
    total, changed = rescore_all()
    print(f"\nRescore complete — {total} jobs processed, {changed} updated.")

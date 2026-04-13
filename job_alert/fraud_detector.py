import hashlib
import logging
import re
from collections import defaultdict

from . import db

log = logging.getLogger(__name__)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _fingerprints(normalized: str) -> tuple[str, str]:
    full   = hashlib.md5(normalized.encode()).hexdigest()
    prefix = hashlib.md5(normalized[:400].encode()).hexdigest()
    return full, prefix


def detect() -> int:
    rows = db.load_all_descriptions()
    if not rows:
        log.info("[fraud] No jobs to analyse.")
        return 0

    full_groups:   dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    prefix_groups: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))

    for url, site, company, description in rows:
        if not description or not description.strip():
            continue
        normalized   = _normalize(description)
        full_hash, prefix_hash = _fingerprints(normalized)
        company_key  = (company or "").strip().lower()
        site_key     = (site    or "").strip().lower()

        full_groups[(site_key, full_hash)][company_key].append(url)
        prefix_groups[(site_key, prefix_hash)][company_key].append(url)

    fraud_urls: set[str] = set()

    for companies in full_groups.values():
        if len(companies) >= 2:
            for url_list in companies.values():
                fraud_urls.update(url_list)

    for companies in prefix_groups.values():
        if len(companies) >= 2:
            for url_list in companies.values():
                fraud_urls.update(url_list)

    db.set_fraud_flags(fraud_urls)

    log.info(f"[fraud] Analysed {len(rows)} jobs — {len(fraud_urls)} flagged as fraudulent.")
    return len(fraud_urls)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
    count = detect()
    print(f"\nFraud detection complete — {count} jobs flagged.")

#!/usr/bin/env python3
import os
import time
import logging
import pathlib

from dotenv import load_dotenv
load_dotenv(pathlib.Path(__file__).parent.parent / ".env")

from . import rules, service, db, watcher, user_config
from .config import (
    APP_NAME, LOCATION, KEYWORDS, INTERVAL,
    APPLICANT_CUTOFF, WORK_TYPES, EMPLOYMENT_TYPES, EXPERIENCE_LEVELS,
    LOG_FILE,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

_ALL_SITES = ["linkedin", "indeed", "stepstone"]


def run() -> None:
    log.info("=" * 60)
    log.info(f"  {APP_NAME} started")
    log.info(f"  Location  : {LOCATION}")
    log.info(f"  Keywords  : {len(KEYWORDS)} terms")
    log.info(f"  Interval  : {INTERVAL // 60} min")
    log.info(f"  Cutoff    : < {APPLICANT_CUTOFF} applicants")
    log.info(f"  Work types: {', '.join(WORK_TYPES) if WORK_TYPES else 'any'}")
    log.info(f"  Employment: {', '.join(EMPLOYMENT_TYPES) if EMPLOYMENT_TYPES else 'any'}")
    log.info(f"  Experience: {', '.join(EXPERIENCE_LEVELS) if EXPERIENCE_LEVELS else 'any'}")
    log.info(f"  Auth      : {'[cookie set]' if os.getenv('LI_AT_COOKIE') else '[anonymous]'}")
    log.info("=" * 60)

    rules.init()

    deleted = db.deduplicate_stepstone_urls()
    if deleted:
        log.info(f"Deduplication: removed {deleted} StepStone duplicate rows")

    seen = {site: db.load_seen_urls(site) for site in _ALL_SITES}
    log.info(f"Seen URLs loaded from DB: { {s: len(seen[s]) for s in _ALL_SITES} }")

    active_sites = user_config.get()["sites"]
    for site in active_sites:
        service.initial_load(seen[site], site)

    while True:
        time.sleep(INTERVAL)
        active_sites = user_config.get()["sites"]
        for site in active_sites:
            service.scan(seen[site], site)
        watcher.scan()


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        log.info("\nStopped.")

import os
import re
import math
import hashlib
import logging
import threading
from datetime import datetime

import psycopg2
from psycopg2 import pool as _pg_pool

_DE_HARD = frozenset({
    "wir", "nicht", "oder", "auch", "sowie", "dabei", "dazu",
    "jedoch", "zudem", "wobei", "dennoch", "daher", "deshalb",
    "bereits", "schon", "noch", "immer", "gerne", "gern",
    "außerdem", "trotzdem", "hingegen",
    "einem", "einer", "eines", "keinen", "keinem", "keiner", "keines",
    "dieser", "diese", "dieses", "diesem", "diesen",
    "jeder", "jede", "jedes", "jedem", "jeden",
    "welcher", "welche", "welches", "welchem", "welchen",
    "solcher", "solche", "solches", "solchem", "solchen",
    "unsere", "unseren", "unserem", "unserer", "unseres",
    "meinen", "meinem", "meiner", "meines",
    "ihren", "ihrem", "ihrer", "ihres",
    "seinen", "seinem", "seiner", "seines",
    "wurde", "wurden", "worden", "werden", "wird",
    "hatte", "hatten", "hätte", "hätten",
    "konnte", "konnten", "könnte", "könnten",
    "musste", "mussten", "müsste", "müssten",
    "sollte", "sollten", "wollte", "wollten",
    "durfte", "durften", "dürfte", "dürften",
    "wäre", "wären",
    "aufgaben", "anforderungen", "kenntnisse", "fähigkeiten",
    "bewerbung", "bewerber", "bewerberin", "stellenangebot",
    "berufserfahrung", "ausbildung", "abschluss", "studiengang",
    "unternehmen", "abteilung", "vergütung", "gehalt",
    "vollzeit", "teilzeit", "homeoffice",
})

_DE_SOFT = frozenset({
    "der", "die", "das", "des", "dem", "den",
    "ein", "eine", "und", "mit", "von", "bei",
    "nach", "auf", "an", "in", "im", "zu",
    "zum", "zur", "als", "ist", "sind", "hat",
    "haben", "sein", "ihre", "sich", "uns",
    "wenn", "dass", "weil", "denn", "aber",
    "durch", "ohne", "seit", "vor", "unter",
    "über", "zwischen", "gegen", "um", "bis",
})


def _detect_lang(text: str) -> str:
    if not text:
        return "en"
    if re.search(r'\bm/w\b|\bw/m\b', text, re.IGNORECASE):
        return "de"
    if re.search(r'\w+:\s*in\b', text, re.IGNORECASE):
        return "de"
    if re.search(r'\w+/in\b', text, re.IGNORECASE):
        return "de"
    sample = text[:2000].lower()
    words = re.findall(r"[a-zäöüß]+", sample)
    if len(words) < 5:
        return "en"
    for w in words:
        if any(ch in w for ch in "äöüß"):
            return "de"
        if w in _DE_HARD:
            return "de"
    soft_count = sum(1 for w in words if w in _DE_SOFT)
    return "de" if soft_count >= 3 else "en"


log = logging.getLogger(__name__)

DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     int(os.getenv("DB_PORT", "5432")),
    "dbname":   os.getenv("DB_NAME",     "JobScrap"),
    "user":     os.getenv("DB_USER",     "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS jobs (
    url                   TEXT        PRIMARY KEY,
    site                  TEXT        NOT NULL,
    found_at              TIMESTAMP   NOT NULL,
    updated_at            TIMESTAMP   NOT NULL,
    tier                  INTEGER,
    keyword               TEXT,
    title                 TEXT,
    company               TEXT,
    location              TEXT,
    applicants            INTEGER,
    date_posted           TIMESTAMP,
    is_reposted           BOOLEAN,
    is_promoted           BOOLEAN     NOT NULL DEFAULT FALSE,
    job_type              TEXT,
    is_remote             BOOLEAN,
    job_level             TEXT,
    description           TEXT,
    tags                  TEXT,
    is_fraud              BOOLEAN     NOT NULL DEFAULT FALSE,
    company_reviews_count INTEGER
);
"""

_pool: "_pg_pool.SimpleConnectionPool | None" = None
_pool_lock = threading.Lock()


def _get_pool() -> "_pg_pool.SimpleConnectionPool":
    global _pool
    with _pool_lock:
        if _pool is None or _pool.closed:
            _pool = _pg_pool.SimpleConnectionPool(1, 5, **DB_CONFIG)
    return _pool


class _ManagedConn:
    __slots__ = ("_conn",)

    def __enter__(self):
        self._conn = _get_pool().getconn()
        return self._conn

    def __exit__(self, exc_type, exc, tb):
        conn = self._conn
        try:
            if exc_type is None:
                conn.commit()
            else:
                conn.rollback()
        finally:
            _get_pool().putconn(conn)
        return False


def _connect() -> _ManagedConn:
    return _ManagedConn()


def load_seen_urls(site: str) -> set:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT url FROM jobs WHERE site = %s", (site,))
            return {row[0] for row in cur.fetchall()}


_CREATE_ANNOUNCEMENTS = """
CREATE TABLE IF NOT EXISTS announcements (
    id           TEXT      PRIMARY KEY,
    post_url     TEXT      UNIQUE,
    poster_name  TEXT,
    poster_url   TEXT,
    snippet      TEXT,
    snippet_hash TEXT      UNIQUE,
    query_used   TEXT,
    approach     TEXT,
    found_at     TIMESTAMP NOT NULL
);
"""


def ensure_db() -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(_CREATE_TABLE)
            cur.execute(_CREATE_ANNOUNCEMENTS)
            cur.execute("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS tags TEXT")
            cur.execute("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS is_fraud BOOLEAN NOT NULL DEFAULT FALSE")
            cur.execute("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS visited BOOLEAN NOT NULL DEFAULT FALSE")
            cur.execute("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS is_promoted BOOLEAN NOT NULL DEFAULT FALSE")
            cur.execute("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS desc_lang TEXT NOT NULL DEFAULT 'en'")
            cur.execute("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS company_reviews_count INTEGER")
            cur.execute("ALTER TABLE announcements ADD COLUMN IF NOT EXISTS snippet_hash TEXT")
            cur.execute("""
                UPDATE announcements
                SET snippet_hash = md5(lower(regexp_replace(snippet, '\\s+', ' ', 'g')))
                WHERE snippet_hash IS NULL AND snippet IS NOT NULL AND snippet <> ''
            """)
            cur.execute("""
                DELETE FROM announcements
                WHERE id IN (
                    SELECT id FROM (
                        SELECT id,
                               ROW_NUMBER() OVER (
                                   PARTITION BY snippet_hash
                                   ORDER BY found_at ASC
                               ) AS rn
                        FROM announcements
                        WHERE snippet_hash IS NOT NULL
                    ) ranked
                    WHERE rn > 1
                )
            """)
            cur.execute("""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_constraint
                        WHERE conname = 'announcements_snippet_hash_key'
                    ) THEN
                        ALTER TABLE announcements ADD CONSTRAINT announcements_snippet_hash_key UNIQUE (snippet_hash);
                    END IF;
                END $$;
            """)
        conn.commit()
    log.info("DB ready — tables 'jobs' and 'announcements' ensured.")


def _snippet_hash(snippet: str) -> str | None:
    if not snippet or not snippet.strip():
        return None
    normalised = " ".join(snippet[:300].lower().split())
    return hashlib.md5(normalised.encode()).hexdigest()


def insert_announcement(ann: dict) -> str:
    s_hash = _snippet_hash(ann.get("snippet", ""))
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO announcements
                    (id, post_url, poster_name, poster_url, snippet, snippet_hash,
                     query_used, approach, found_at)
                SELECT %s, %s, %s, %s, %s, %s, %s, %s, %s
                WHERE NOT EXISTS (
                    SELECT 1 FROM announcements
                    WHERE id = %s
                       OR post_url = %s
                       OR (%s IS NOT NULL AND snippet_hash = %s)
                )
                RETURNING id
                """,
                (
                    ann["id"], ann["post_url"], ann["poster_name"],
                    ann["poster_url"], ann["snippet"], s_hash,
                    ann["query_used"], ann["approach"], ann["found_at"],
                    ann["id"], ann["post_url"], s_hash, s_hash,
                ),
            )
            inserted = cur.fetchone() is not None
        conn.commit()
    return "inserted" if inserted else "duplicate"


def _nan(val) -> bool:
    return isinstance(val, float) and math.isnan(val)


def upsert_job(job: dict, keyword: str, count: int | None, tier: int, site: str, tags: list[str] | None = None) -> str:
    url         = str(job.get("job_url", "")).strip()
    now         = datetime.now()
    date_posted = job.get("date_posted")

    raw_desc    = job.get("description")
    description = "" if (raw_desc is None or _nan(raw_desc)) else str(raw_desc)
    description = description.replace("\n", " ").replace("\r", "")

    tags_str  = ",".join(tags) if tags else None
    desc_lang = _detect_lang(job.get("title", "") + " " + description)

    raw_reviews = job.get("company_reviews_count")
    company_reviews_count = int(raw_reviews) if raw_reviews is not None and not _nan(raw_reviews) else None

    raw_remote = job.get("is_remote")
    is_remote  = raw_remote if isinstance(raw_remote, bool) else str(raw_remote).lower() in ("true", "1", "yes")

    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO jobs (
                    url, site, found_at, updated_at, tier, keyword,
                    title, company, location, applicants, date_posted,
                    is_reposted, is_promoted, job_type, is_remote, job_level, description,
                    tags, desc_lang, company_reviews_count
                ) VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s
                )
                ON CONFLICT (url) DO UPDATE SET
                    applicants            = EXCLUDED.applicants,
                    updated_at            = EXCLUDED.updated_at,
                    tags                  = EXCLUDED.tags,
                    is_reposted           = EXCLUDED.is_reposted,
                    is_promoted           = EXCLUDED.is_promoted,
                    desc_lang             = EXCLUDED.desc_lang,
                    company_reviews_count = EXCLUDED.company_reviews_count
                RETURNING (xmax = 0) AS was_inserted
                """,
                (
                    url, site, now, now, tier, keyword,
                    job.get("title",       ""),
                    job.get("company",     ""),
                    job.get("location",    ""),
                    count,
                    date_posted,
                    job.get("is_reposted",  False),
                    job.get("is_promoted",  False),
                    job.get("job_type",    ""),
                    is_remote,
                    job.get("job_level",   ""),
                    description,
                    tags_str,
                    desc_lang,
                    company_reviews_count,
                ),
            )
            row = cur.fetchone()
        conn.commit()

    return "inserted" if (row and row[0]) else "updated"


def load_all_jobs_for_rescore() -> list[tuple]:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT url, title, company, description, is_reposted, is_promoted, tier, site, date_posted, desc_lang, found_at, company_reviews_count FROM jobs"
            )
            return cur.fetchall()


def bulk_update_tiers(updates: list[tuple[int, str]]) -> None:
    if not updates:
        return
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                "UPDATE jobs SET tier = %s WHERE url = %s",
                updates,
            )
        conn.commit()


def bulk_update_tags(updates: list[tuple]) -> None:
    if not updates:
        return
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                "UPDATE jobs SET tags = %s WHERE url = %s",
                updates,
            )
        conn.commit()


def bulk_update_desc_lang(updates: list[tuple[str, str]]) -> None:
    if not updates:
        return
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                "UPDATE jobs SET desc_lang = %s WHERE url = %s",
                updates,
            )
        conn.commit()


def load_all_descriptions() -> list[tuple[str, str, str, str]]:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT url, site, company, description FROM jobs WHERE description IS NOT NULL AND description <> ''"
            )
            return cur.fetchall()


_STEPSTONE_TRACKING = re.compile(r'[?&](rltr|cid|utm_source|utm_medium|utm_campaign)=[^&]*')


def _canonical_stepstone_url(url: str) -> str:
    cleaned = _STEPSTONE_TRACKING.sub('', url)
    cleaned = cleaned.rstrip('?').rstrip('&')
    cleaned = re.sub(r'\?&', '?', cleaned)
    cleaned = re.sub(r'&&+', '&', cleaned)
    return cleaned


def deduplicate_stepstone_urls() -> int:

    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT url, found_at FROM jobs WHERE site = 'stepstone' ORDER BY found_at")
            rows = cur.fetchall()

        canonical_to_keep: dict[str, str] = {}
        to_delete: list[str] = []

        for url, _ in rows:
            canon = _canonical_stepstone_url(url)
            if canon not in canonical_to_keep:
                canonical_to_keep[canon] = url
            elif canonical_to_keep[canon] != url:
                to_delete.append(url)

        if not to_delete:
            return 0

        with conn.cursor() as cur:
            cur.executemany("DELETE FROM jobs WHERE url = %s", [(u,) for u in to_delete])
        conn.commit()

    return len(to_delete)


def set_fraud_flags(fraud_urls: set[str]) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE jobs SET is_fraud = FALSE")
            if fraud_urls:
                cur.executemany(
                    "UPDATE jobs SET is_fraud = TRUE WHERE url = %s",
                    [(url,) for url in fraud_urls],
                )
        conn.commit()

import psycopg2
import psycopg2.extras
from typing import Optional
from job_alert.db import DB_CONFIG

def _connect():
    return psycopg2.connect(**DB_CONFIG)

_SORT_ORDERS = {
    "date_desc":   "found_at DESC, tier ASC",
    "date_asc":    "found_at ASC,  tier ASC",
    "tier_asc":    "tier ASC, found_at DESC",
    "posted_desc": "date_posted DESC NULLS LAST, tier ASC",
    "posted_asc":  "date_posted ASC  NULLS LAST, tier ASC",
}

def get_jobs(
    sites: Optional[list] = None,
    site: Optional[str] = None,
    max_tier: Optional[int] = None,
    tag: Optional[str] = None,
    search: Optional[str] = None,
    fraud_only: bool = False,
    hide_promoted: bool = False,
    hide_german: bool = False,
    hide_german_desc: bool = False,
    keywords: Optional[list] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    location: Optional[str] = None,
    sort_by: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict], int]:
    conditions: list[str] = []
    params: list = []

    _sites = sites if sites else ([site] if site else None)
    if _sites:
        placeholders = ",".join(["%s"] * len(_sites))
        conditions.append(f"site IN ({placeholders})")
        params.extend(_sites)

    if max_tier is not None:
        conditions.append("tier <= %s")
        params.append(max_tier)

    if tag:
        conditions.append("(tags = %s OR tags LIKE %s OR tags LIKE %s OR tags LIKE %s)")
        params.extend([tag, f"{tag},%", f"%,{tag},%", f"%,{tag}"])

    if search:
        conditions.append("(title ILIKE %s OR company ILIKE %s)")
        params.extend([f"%{search}%", f"%{search}%"])

    if fraud_only:
        conditions.append("is_fraud = TRUE")

    if hide_promoted:
        conditions.append("(is_promoted = FALSE OR is_promoted IS NULL)")

    if hide_german:
        conditions.append("(tags IS NULL OR tags NOT LIKE '%german%')")

    if hide_german_desc:
        conditions.append("desc_lang != 'de'")

    if keywords:
        conditions.append("keyword = ANY(%s)")
        params.append(keywords)

    if date_from:
        conditions.append("found_at >= %s::date")
        params.append(date_from)

    if date_to:
        conditions.append("found_at < (%s::date + INTERVAL '1 day')")
        params.append(date_to)

    if location:
        conditions.append("location ILIKE %s")
        params.append(f"%{location}%")

    conditions.append("company NOT IN (SELECT company FROM blacklisted_companies)")

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    with _connect() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(f"SELECT COUNT(*) as total FROM jobs {where}", params)
            total = cur.fetchone()["total"]

            order = _SORT_ORDERS.get(sort_by or "", _SORT_ORDERS["tier_asc"])
            cur.execute(
                f"""SELECT url, site, title, company, location,
                           CASE WHEN company IN (
                               SELECT company FROM demoted_companies WHERE expires_at > NOW()
                           ) THEN 100 ELSE tier END AS tier,
                           tags, found_at, date_posted, applicants, is_reposted, is_promoted,
                           job_type, is_remote, job_level, keyword, visited, is_fraud
                    FROM jobs {where}
                    ORDER BY {order}
                    LIMIT %s OFFSET %s""",
                params + [limit, offset],
            )
            jobs = [dict(row) for row in cur.fetchall()]

    for job in jobs:
        for key in ("found_at", "date_posted"):
            if job[key] is not None:
                job[key] = job[key].isoformat()

    return jobs, int(total)


def get_locations(q: Optional[str] = None, limit: int = 15) -> list[str]:
    with _connect() as conn:
        with conn.cursor() as cur:
            if q:
                cur.execute(
                    """SELECT DISTINCT location FROM jobs
                       WHERE location ILIKE %s AND location IS NOT NULL AND location <> ''
                       ORDER BY location LIMIT %s""",
                    (f"%{q}%", limit),
                )
            else:
                cur.execute(
                    """SELECT DISTINCT location FROM jobs
                       WHERE location IS NOT NULL AND location <> ''
                       ORDER BY location LIMIT %s""",
                    (limit,),
                )
            return [row[0] for row in cur.fetchall()]


def get_announcements(search: Optional[str], approach: Optional[str], limit: int, offset: int) -> tuple[list[dict], int]:
    conditions: list[str] = []
    params: list = []

    if search:
        conditions.append("(poster_name ILIKE %s OR snippet ILIKE %s OR query_used ILIKE %s)")
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])

    if approach:
        conditions.append("approach = %s")
        params.append(approach)

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    with _connect() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(f"SELECT COUNT(*) as total FROM announcements {where}", params)
            total = cur.fetchone()["total"]

            cur.execute(
                f"""SELECT id, post_url, poster_name, poster_url, snippet, query_used, approach, found_at
                    FROM announcements {where}
                    ORDER BY found_at DESC
                    LIMIT %s OFFSET %s""",
                params + [limit, offset],
            )
            rows = [dict(row) for row in cur.fetchall()]

    for row in rows:
        if row["found_at"] is not None:
            row["found_at"] = row["found_at"].isoformat()

    return rows, int(total)


def mark_visited(url: str) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE jobs SET visited = TRUE WHERE url = %s", (url,))
        conn.commit()


def ensure_schema() -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "ALTER TABLE jobs ADD COLUMN IF NOT EXISTS visited BOOLEAN NOT NULL DEFAULT FALSE"
            )
            cur.execute(
                "ALTER TABLE jobs ADD COLUMN IF NOT EXISTS is_promoted BOOLEAN NOT NULL DEFAULT FALSE"
            )
            cur.execute(
                "ALTER TABLE jobs ADD COLUMN IF NOT EXISTS desc_lang TEXT NOT NULL DEFAULT 'en'"
            )
            cur.execute(
                "ALTER TABLE jobs ADD COLUMN IF NOT EXISTS company_reviews_count INTEGER"
            )
            cur.execute("""
                CREATE TABLE IF NOT EXISTS applied_jobs (
                    url          TEXT PRIMARY KEY,
                    company      TEXT NOT NULL,
                    title        TEXT NOT NULL DEFAULT '',
                    cv_filename  TEXT,
                    cv_file_key  TEXT,
                    applied_at   TIMESTAMP NOT NULL DEFAULT NOW()
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS blacklisted_companies (
                    company    TEXT PRIMARY KEY,
                    reason     TEXT,
                    added_at   TIMESTAMP NOT NULL DEFAULT NOW()
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS demoted_companies (
                    company    TEXT PRIMARY KEY,
                    expires_at TIMESTAMP NOT NULL,
                    added_at   TIMESTAMP NOT NULL DEFAULT NOW()
                )
            """)
        conn.commit()


def get_applied_jobs() -> list[dict]:
    with _connect() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT url, company, title, cv_filename, cv_file_key, applied_at FROM applied_jobs ORDER BY applied_at DESC"
            )
            rows = [dict(row) for row in cur.fetchall()]
    for row in rows:
        row["applied_at"] = row["applied_at"].isoformat()
    return rows


def update_cv(url: str, cv_filename: str, cv_file_key: str) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE applied_jobs SET cv_filename = %s, cv_file_key = %s WHERE url = %s",
                (cv_filename, cv_file_key, url),
            )
        conn.commit()


def add_applied_job(url: str, company: str, title: str) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO applied_jobs (url, company, title, applied_at)
                   VALUES (%s, %s, %s, NOW())
                   ON CONFLICT (url) DO NOTHING""",
                (url, company, title),
            )
        conn.commit()


def remove_applied_job(url: str) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM applied_jobs WHERE url = %s", (url,))
        conn.commit()


def get_blacklisted_companies() -> list[dict]:
    with _connect() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT company, reason, added_at FROM blacklisted_companies ORDER BY added_at DESC"
            )
            rows = [dict(row) for row in cur.fetchall()]
    for row in rows:
        row["added_at"] = row["added_at"].isoformat()
    return rows


def add_blacklisted_company(company: str, reason: str | None = None) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO blacklisted_companies (company, reason, added_at)
                   VALUES (%s, %s, NOW())
                   ON CONFLICT (company) DO NOTHING""",
                (company, reason),
            )
        conn.commit()


def remove_blacklisted_company(company: str) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM blacklisted_companies WHERE company = %s", (company,))
        conn.commit()


def get_demoted_companies() -> list[dict]:
    with _connect() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """SELECT company, expires_at, added_at
                   FROM demoted_companies
                   WHERE expires_at > NOW()
                   ORDER BY added_at DESC"""
            )
            rows = [dict(row) for row in cur.fetchall()]
    for row in rows:
        row["expires_at"] = row["expires_at"].isoformat()
        row["added_at"]   = row["added_at"].isoformat()
    return rows


def demote_company(company: str, days: int = 14) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO demoted_companies (company, expires_at, added_at)
                   VALUES (%s, NOW() + %s * INTERVAL '1 day', NOW())
                   ON CONFLICT (company) DO UPDATE
                     SET expires_at = NOW() + %s * INTERVAL '1 day',
                         added_at   = NOW()""",
                (company, days, days),
            )
        conn.commit()


def undemote_company(company: str) -> None:
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM demoted_companies WHERE company = %s", (company,))
        conn.commit()


def get_stats() -> dict:
    with _connect() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT COUNT(*) as total FROM jobs")
            total = cur.fetchone()["total"]

            cur.execute("SELECT site, COUNT(*) as count FROM jobs GROUP BY site ORDER BY site")
            by_site = {row["site"]: row["count"] for row in cur.fetchall()}

            cur.execute("""
                SELECT
                    CASE
                        WHEN tier <= 10 THEN 'high'
                        WHEN tier <= 60 THEN 'medium'
                        ELSE 'low'
                    END AS tier_label,
                    COUNT(*) AS count
                FROM jobs
                GROUP BY tier_label
            """)
            by_tier = {row["tier_label"]: row["count"] for row in cur.fetchall()}

    return {"total": int(total), "by_site": by_site, "by_tier": by_tier}

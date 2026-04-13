"""
Run: python test_filter.py
Tests each layer independently to find exactly where the filter breaks.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import psycopg2, psycopg2.extras
import db as frontend_db
from job_alert.db import DB_CONFIG

def connect():
    return psycopg2.connect(**DB_CONFIG)

with connect() as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT desc_lang, COUNT(*) FROM jobs GROUP BY desc_lang")
        rows = cur.fetchall()
        for lang, count in rows:
            print(f"  desc_lang='{lang}': {count} jobs")

print()
print("=" * 60)
print("TEST 2: Does hide_german_desc=True reduce results?")
print("=" * 60)
jobs_all,  total_all  = frontend_db.get_jobs(site=None, max_tier=None, tag=None, search=None,
                                              fraud_only=False, hide_german_desc=False, limit=200, offset=0)
jobs_hide, total_hide = frontend_db.get_jobs(site=None, max_tier=None, tag=None, search=None,
                                              fraud_only=False, hide_german_desc=True,  limit=200, offset=0)
print(f"  Without filter : {total_all} jobs")
print(f"  With filter    : {total_hide} jobs")
print(f"  Difference     : {total_all - total_hide} German-desc jobs hidden")

print()
print("=" * 60)
print("TEST 3: Sample of jobs that WOULD be hidden")
print("=" * 60)
with connect() as conn:
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SELECT title, company, desc_lang FROM jobs WHERE desc_lang = 'de' LIMIT 5")
        for row in cur.fetchall():
            print(f"  [{row['desc_lang']}] {row['title']} @ {row['company']}")

"""Run: python test_p1.py"""
import sys, os, psycopg2, psycopg2.extras
sys.path.insert(0, os.path.dirname(__file__))
from job_alert.db import _detect_lang, DB_CONFIG

def connect():
    return psycopg2.connect(**DB_CONFIG)

with connect() as conn:
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("""
            SELECT title, company, site, tier, desc_lang,
                   LENGTH(description) as desc_len,
                   LEFT(description, 400) as snippet
            FROM jobs
            WHERE site = 'linkedin' AND tier = 1
            LIMIT 10
        """)
        rows = cur.fetchall()

for r in rows:
    detected = _detect_lang((r['snippet'] or ''))
    print(f"Title    : {r['title']}")
    print(f"Company  : {r['company']}  |  tier={r['tier']}  |  desc_len={r['desc_len']}  |  stored={r['desc_lang']}  |  detected={detected}")
    print(f"Snippet  : {repr((r['snippet'] or '')[:200])}")
    print()

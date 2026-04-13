"""
Run from project root:  python test_lang_detect.py
Shows the first 5 descriptions from the DB and what _detect_lang returns for each.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from job_alert.db import _detect_lang, _connect

with _connect() as conn:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT url, title, LEFT(description, 300) as snippet,
                   LENGTH(description) as desc_len, desc_lang
            FROM jobs
            WHERE description IS NOT NULL AND description != ''
            ORDER BY found_at DESC
            LIMIT 10
        """)
        rows = cur.fetchall()

if not rows:
    print("NO JOBS WITH DESCRIPTIONS IN DB — descriptions may not be getting stored.")
    sys.exit()

print(f"Found {len(rows)} jobs with descriptions\n")
for url, title, snippet, desc_len, stored_lang in rows:
    detected = _detect_lang(snippet or "")
    print(f"Title   : {title}")
    print(f"Desc len: {desc_len} chars  |  stored desc_lang={stored_lang}  |  detected={detected}")
    print(f"Snippet : {repr((snippet or '')[:120])}")
    print()

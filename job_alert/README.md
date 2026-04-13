# job_alert — Python Scraper Daemon

The core backend package. Polls multiple job boards every N minutes, scores each job by priority, detects German-language requirements, extracts tech-stack tags, detects duplicate-description fraud, and persists everything to PostgreSQL.

## Run

```bash
# From LinkedInJobAlerts/ directory (relative imports require -m flag)
python -m job_alert

# Or with the venv Python explicitly (Windows, no activation)
.venv\Scripts\python -m job_alert
```

> **Important:** Always run from `LinkedInJobAlerts/` using `-m job_alert`, not `python job_alert/main.py`.
> Direct execution breaks the package-relative imports (`from . import db`).

## Module overview

```
job_alert/
├── __init__.py          # Empty — marks this as a Python package
├── __main__.py          # python -m job_alert entry point → calls main.run()
├── main.py              # Startup, logging, polling loop
│
├── config.py            # Static settings — keywords, CATEGORIES, filters
├── user_config.py       # Runtime settings — editable from web UI, live-reloaded
├── setup.py             # JOB_PRIORITY rules, DISQUALIFIERS, JOB_TAGS seed data
│
├── scraper.py           # JobSpy wrapper: fetches jobs per category
├── stepstone.py         # StepStone public JSON API scraper (keyword-driven)
│
├── service.py           # Job deduplication, IT-title pre-filter, DB persistence
├── priority.py          # Tier scoring (1–100) + tag extraction
├── rescorer.py          # Retroactively re-scores all DB jobs (used by Re-evaluate)
├── fraud_detector.py    # Detects jobs with identical descriptions under different names
│
├── db.py                # PostgreSQL schema + all SQL operations
└── watcher.py           # Hiring post watcher (Playwright / Voyager / Google)
```

## Data flow

```
config.py  +  user_config.py
        ↓  (keywords, CATEGORIES, hours_old, results_per_category)
scraper.py / stepstone.py          ← fetches by IT keyword per category
        ↓  (raw job dicts)
service._process()
   ├── _IT_TERMS title gate        ← rejects non-IT titles before they touch the DB
   ├── _detect_lang()              ← pre-computes desc_lang for priority scoring
   ├── priority.resolve()          ← assigns tier 1–100
   ├── priority.resolve_tags()     ← collects all matching tech/flag tags
   └── db.upsert_job()             ← inserts new jobs, updates counts on duplicates
        ↓
   PostgreSQL jobs table
```

## Configuration

### `config.py` — static settings

Edit this file to change what gets scraped. Contains:

- **`KEYWORDS`** — flat list of all IT search terms
- **`CATEGORIES`** — groups keywords into segments (Backend, Data, QA, etc.) so each gets its own result quota
- **`LOCATION`** — target geography (default: "Germany")
- **`INTERVAL`** — seconds between polls (default: 900 = 15 min)
- **`APPLICANT_CUTOFF`** — skip jobs with ≥ this many applicants
- **`WORK_TYPES`**, **`EMPLOYMENT_TYPES`**, **`EXPERIENCE_LEVELS`** — job board-specific filters

### `user_config.py` — runtime settings

Stored in `scraper_config.json` at the repo root. Read fresh on every scrape cycle so changes take effect without restart. Editable from the ⚙ Config panel in the web UI.

| Key                    | Default              | Description                        |
|------------------------|----------------------|------------------------------------|
| `sites`                | `["lnkd","stepstone"]`     | Sites to scrape each cycle   |
| `hours_old`            | `24`                 | Max job age in hours               |
| `results_per_category` | `35`                 | Max results per keyword category   |

## Priority system

Priority is a number from **1** (highest priority) to **100** (lowest).

`priority.resolve(job, site)` evaluates passes **in order** — first match wins:

| Pass | Condition                                         | Tier returned |
|------|---------------------------------------------------|---------------|
| 1    | Job is reposted                                   | 100           |
| 2    | Description contains a disqualifier keyword       | 100           |
| 3    | `desc_lang == "de"` (German-language description) | 100           |
| 4    | StepStone + posted ≤ 48h + English + IT title     | 1             |
| 5    | Keyword in company/description matches JOB_PRIORITY | matched score |
| 6    | Title contains no IT term (`_IT_TERMS`)           | 50            |
| 7    | Site is Indeed (not yet classified)               | 50            |
| 8    | No match                                          | 1             |

### Company / keyword priorities (`setup.py`)

`JOB_PRIORITY` maps case-insensitive keywords to tier scores.
`DISQUALIFIERS` is automatically derived as all entries with score 100, excluding `adesso`.

```python
JOB_PRIORITY = {
    # FAANG → tier 1
    "google": 1, "amazon": 1, "microsoft": 1,
    # Known German tech companies → tier 50
    "zalando": 50, "n26": 50, "delivery hero": 50,
    # Low-signal companies → tier 100
    "adesso": 100,
    # German language requirements → tier 100 (become DISQUALIFIERS)
    "fließend deutsch": 100, "deutschkenntnisse": 100, ...
}
```

## Tag system

`priority.resolve_tags(job, site)` scans title + company + description and collects **all** matching tags (unlike priority scoring which stops at the first match).

Tag categories in `JOB_TAGS`:

| Category     | Examples                                      |
|--------------|-----------------------------------------------|
| Languages    | java, python, javascript, typescript, golang  |
| Frameworks   | react, vue, angular, spring, django, dotnet   |
| Cloud / Infra| aws, azure, kubernetes, docker                |
| Work style   | remote, hybrid                                |
| Signals      | english, german, ad, no-reviews               |

Structural tags prepended automatically:
- **reposted** — job was reposted
- **promoted** — job is a paid promotion
- **german** — description contains a German-language requirement
- **ad** — training course or bootcamp masquerading as a job listing
- **no-reviews** — Indeed company with zero reviews (fraud signal)

## Language detection (`db._detect_lang`)

Three-tier approach operating on title + description text:

1. **Tier 0 — Gender notation** — `m/w/d`, `Entwickler:in`, `Mitarbeiter/in` → instant `'de'`
2. **Tier 1 — Hard German words** — any single word from `_DE_HARD` (grammatically impossible in English) → instant `'de'`
3. **Tier 2 — Soft German words** — 3+ words from `_DE_SOFT` (articles, prepositions) → `'de'`

Returns `'en'` if none of the above match.

## Fraud detection (`fraud_detector.py`)

Finds jobs where multiple different company names share a near-identical description. These are typically fake listings created to harvest CVs. Flagged jobs receive `is_fraud = TRUE` in the DB and show a **FRAUD** badge in the UI.

## Rescoring (`rescorer.py`)

Re-applies the current `priority.resolve()` and `resolve_tags()` rules to every job already in the DB. Triggered by the **Re-evaluate** button in the web UI or standalone:

```bash
python -m job_alert.rescorer
```

Useful after adding new companies to `JOB_PRIORITY`, expanding `DISQUALIFIERS`, or fixing priority logic.

## Watcher (`watcher.py`)

Separate experiment for finding *hiring posts* (not job listings). Three approaches:

| Approach     | Method                              | Auth needed           |
|--------------|-------------------------------------|-----------------------|
| `playwright` | Headless Chromium, real cookie auth | `LI_AT_COOKIE`, `LI_JSESSIONID` |
| `voyager`    | Internal Voyager API                | `LI_USERNAME`, `LI_PASSWORD` |
| `google`     | Google indexed post search          | None                  |

Run standalone: `python -m job_alert.watcher`

## Database schema

### `jobs` table

| Column                  | Type      | Notes                                      |
|-------------------------|-----------|--------------------------------------------|
| `url`                   | TEXT PK   | Unique job URL                             |
| `site`                  | TEXT      | `lnkd`, `indeed`, `stepstone`              |
| `title`                 | TEXT      |                                            |
| `company`               | TEXT      |                                            |
| `location`              | TEXT      |                                            |
| `tier`                  | INTEGER   | Priority score (1 = best, 100 = worst)     |
| `tags`                  | TEXT      | Comma-separated: `"java,aws,remote"`       |
| `applicants`            | INTEGER   | Nullable                                   |
| `date_posted`           | TIMESTAMP | Original posting date                      |
| `found_at`              | TIMESTAMP | When first recorded by the scraper         |
| `updated_at`            | TIMESTAMP | Last applicant-count update                |
| `is_reposted`           | BOOLEAN   |                                            |
| `is_promoted`           | BOOLEAN   | Paid promotion                             |
| `is_fraud`              | BOOLEAN   | Duplicate-description fraud flag           |
| `is_remote`             | BOOLEAN   |                                            |
| `job_type`              | TEXT      | `fulltime`, `contract`, etc.               |
| `job_level`             | TEXT      | `entry_level`, `mid_senior_level`, etc.    |
| `description`           | TEXT      | Full job description                       |
| `desc_lang`             | TEXT      | `en` or `de` (language of description)     |
| `keyword`               | TEXT      | Which search keyword matched               |
| `visited`               | BOOLEAN   | Marked visited in the UI                   |
| `company_reviews_count` | INTEGER   | Number of company reviews (Indeed only)    |

### `announcements` table

| Column       | Type      | Notes                                      |
|--------------|-----------|--------------------------------------------|
| `id`         | TEXT PK   | MD5 hash of post_url                       |
| `post_url`   | TEXT UNIQUE |                                          |
| `poster_name`| TEXT      |                                            |
| `poster_url` | TEXT      | Profile URL of the poster                  |
| `snippet`    | TEXT      | First ~500 chars of post content           |
| `query_used` | TEXT      | The search query that found it             |
| `approach`   | TEXT      | `playwright`, `voyager`, `google`          |
| `found_at`   | TIMESTAMP |                                            |

### `applied_jobs` table

| Column       | Type      | Notes                                      |
|--------------|-----------|--------------------------------------------|
| `url`        | TEXT PK   | Job URL                                    |
| `company`    | TEXT      |                                            |
| `title`      | TEXT      |                                            |
| `applied_at` | TIMESTAMP |                                            |
| `cv_filename`| TEXT      | Original filename of the attached CV       |
| `cv_file_key`| TEXT      | SHA-256 content hash key (deduplication)   |

## Logging

- Output goes to both terminal and `job_alert/job_alert.log`
- New job: `NEW [tier=1] [java, spring, aws] Senior Java Engineer @ Zalando (Berlin) — applicants: 42`
- Skipped: `SKIP Senior Java Engineer @ Zalando — 3100 applicants >= cutoff`
- Non-IT filtered: `SKIP (non-IT title) HR Generalist @ Some Company`
- Reposted: `REPOST [tier=100] Software Engineer @ Some Company — unknown applicants`

## Known issues

- Authenticated endpoints require a valid `li_at` session cookie; without it you get limited anonymous results
- The Playwright watcher requires both `li_at` and `JSESSIONID` to avoid CSRF rejection
- StepStone job descriptions are text snippets only (not full descriptions) — `desc_lang` detection relies on whatever text is in the snippet

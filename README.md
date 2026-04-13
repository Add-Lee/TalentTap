# JobAlerts

A full-stack job monitoring system that aggregates listings from multiple job boards, ranks them by priority, detects German-language requirements, extracts tech-stack tags, flags potential fraud, and presents everything in a React dashboard.

## Architecture

```
JobAlerts/
├── job_alert/              # Python scraper daemon (polls every 15 min)
│   ├── config.py           # Static settings — keywords, location, filters
│   ├── user_config.py      # Runtime settings — editable from the web UI
│   ├── rules.py            # Priority rules, disqualifiers, and tag seed data
│   ├── scraper.py          # JobSpy wrapper (multi-board scraping)
│   ├── stepstone.py        # StepStone public JSON API scraper
│   ├── service.py          # Job filtering, deduplication, DB persistence
│   ├── priority.py         # Tier scoring + tag extraction
│   ├── rescorer.py         # Retroactive re-scoring of DB jobs
│   ├── fraud_detector.py   # Duplicate-description fraud detection
│   ├── db.py               # PostgreSQL schema and all SQL operations
│   └── watcher.py          # Hiring post watcher (3 approaches)
├── api/                    # FastAPI REST API (independent service)
│   ├── main.py             # Routes and app setup
│   ├── db.py               # Query layer for the API
│   └── requirements.txt    # API-specific Python dependencies
├── frontend/               # React + TypeScript + Tailwind dashboard
│   └── src/
├── tests/                  # Diagnostic / debug scripts
├── logs/                   # Log output (gitignored)
├── cv_uploads/             # Uploaded CVs, content-addressed (gitignored)
├── vendor/JobSpy/          # Vendored job-scraping library
├── .gitignore
└── start.ps1               # PowerShell launcher for all services
```

## How the pieces fit together

```
[job_alert daemon]
        │
        │  queries by IT keywords
        │  per category (multiple job boards)
        ↓
  priority + tag scoring
  German / fraud detection
        │
        ↓
   PostgreSQL  ←→  [FastAPI backend]  ←→  [React UI]
                    (port 8000)            (port 5173)
```

1. **job_alert** polls every 15 minutes, fetches jobs per IT-keyword category, scores them (tier 1–100), extracts tech tags, detects German language requirements, and upserts to PostgreSQL.
2. **FastAPI backend** reads the same DB and exposes REST endpoints for jobs, announcements, applied-job tracking, and CV uploads.
3. **React UI** renders a dense dark-mode dashboard with filtering, pagination, applied-job tracking, and a "Re-evaluate" button to re-run scoring on demand.

## Quick start

```powershell
# 1. Set required environment variables (PowerShell)
$env:DB_PASSWORD = "yourpassword"
$env:LI_AT_COOKIE = "your_li_at_cookie"   # improves result quality for authenticated endpoints

# 2. Launch everything
.\start.ps1
```

Services launched:

| Service              | Address                   | Purpose                        |
|----------------------|---------------------------|--------------------------------|
| FastAPI API          | http://localhost:8000     | REST API + CV file server      |
| React dev server     | http://localhost:5173     | Dashboard UI                   |
| job_alert scraper    | —                         | Background polling daemon      |

## Environment variables

| Variable         | Required              | Description                                  |
|------------------|-----------------------|----------------------------------------------|
| `DB_HOST`        | No (default: localhost) | PostgreSQL host                            |
| `DB_PORT`        | No (default: 5432)    | PostgreSQL port                              |
| `DB_NAME`        | No (default: JobScrap)| Database name                                |
| `DB_USER`        | No (default: postgres)| DB user                                      |
| `DB_PASSWORD`    | **Yes**               | DB password                                  |
| `LI_AT_COOKIE`   | Optional              | Session cookie for authenticated requests    |
| `LI_JSESSIONID`  | Optional              | CSRF token (watcher Playwright mode)         |
| `LI_USERNAME`    | Optional              | Account email (watcher Voyager mode)         |
| `LI_PASSWORD`    | Optional              | Account password (watcher Voyager mode)      |

## Runtime configuration

Scraper settings can be changed from the web UI (⚙ Config button) without restarting the daemon. They are stored in `scraper_config.json` at the repo root.

| Setting                | Default         | Description                                    |
|------------------------|-----------------|------------------------------------------------|
| `sites`                | lnkd, stepstone     | Which sites to scrape each cycle           |
| `hours_old`            | 24              | Only fetch jobs posted within this many hours  |
| `results_per_category` | 35              | Max results fetched per keyword category       |

## Database schema

Two tables in PostgreSQL — see [job_alert/README.md](job_alert/README.md) for full column details.

- **`jobs`** — scraped job listings (PK: `url`)
- **`announcements`** — hiring posts found by the watcher (PK: `id`)
- **`applied_jobs`** — jobs you have marked as applied (PK: `url`)

## Technology stack

| Layer      | Technology                                          |
|------------|-----------------------------------------------------|
| Scraper    | Python 3.12, jobspy, psycopg2, requests, playwright |
| API        | FastAPI, uvicorn, psycopg2-binary                   |
| UI         | React 18, TypeScript, Vite, Tailwind CSS            |
| Database   | PostgreSQL                                          |

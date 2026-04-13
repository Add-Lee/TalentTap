# api — FastAPI REST API

Thin API layer between the React dashboard and the PostgreSQL database. Handles job queries, applied-job tracking, CV uploads, and on-demand re-scoring.

## Run

```bash
cd LinkedInJobAlerts/api

# With venv activated
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Or with explicit venv path (Windows, no activation)
..\venv\Scripts\uvicorn main:app --reload --port 8000
```

The `--reload` flag restarts on Python file changes (development only).

## Endpoints

### Jobs

#### `GET /api/jobs`

Returns paginated job listings. All query parameters are optional.

| Param            | Type         | Description                                                   |
|------------------|--------------|---------------------------------------------------------------|
| `site`           | string (repeatable) | Filter by source: `lnkd`, `indeed`, `stepstone`. Pass multiple times for multi-select. |
| `max_tier`       | int          | Only return jobs with `tier ≤` this value                    |
| `tag`            | string       | Filter jobs whose tags contain this value (e.g. `java`)      |
| `search`         | string       | Case-insensitive match on title + company                    |
| `category`       | string       | Category name from `/api/categories` (maps to keyword set)  |
| `date_from`      | string       | Only show jobs found on or after this date (`YYYY-MM-DD`)    |
| `date_to`        | string       | Only show jobs found on or before this date (`YYYY-MM-DD`)   |
| `location`       | string       | Partial match on job location field                          |
| `fraud_only`     | bool         | Only return fraud-flagged jobs                               |
| `hide_promoted`  | bool         | Exclude promoted jobs                                        |
| `hide_german`    | bool         | Exclude jobs with a German-language requirement in description|
| `hide_german_desc` | bool       | Exclude jobs where the description language is German        |
| `limit`          | int          | Page size (default 50, max 200)                              |
| `offset`         | int          | Pagination offset (default 0)                                |

```json
{ "jobs": [ { "url": "...", "title": "...", "tier": 1, "tags": "java,aws", ... } ], "total": 2159 }
```

#### `PATCH /api/jobs/visited`

Mark a job as visited (dims the title in the UI).

```json
// Request body
{ "url": "https://..." }
```

### Announcements

#### `GET /api/announcements`

Returns paginated hiring posts found by the watcher.

| Param      | Type   | Description                                            |
|------------|--------|--------------------------------------------------------|
| `search`   | string | Searches poster name, snippet, and query used          |
| `approach` | string | `playwright`, `voyager`, or `google`                   |
| `limit`    | int    | Page size (default 100, max 200)                       |
| `offset`   | int    | Pagination offset                                      |

```json
{ "announcements": [ { "id": "...", "poster_name": "...", "approach": "playwright", ... } ], "total": 42 }
```

### Metadata

#### `GET /api/categories`

Returns all keyword categories defined in `config.py`.

```json
[ { "name": "Backend / Software", "keywords": ["Developer", "software engineer", ...] }, ... ]
```

#### `GET /api/locations`

Returns distinct job locations for autocomplete. Accepts optional `q` param for prefix filtering.

```json
[ "Berlin", "Berlin, Germany", "Munich, Germany", ... ]
```

### Admin

#### `POST /api/admin/revaluate`

Re-runs `rescorer.rescore_all()` and `fraud_detector.detect()` across all jobs in the DB. Triggered by the **Re-evaluate** button in the UI.

```json
{ "total": 2400, "rescored": 12, "fraud_flagged": 3 }
```

### Scraper configuration

#### `GET /api/scraper-config`

Returns the current runtime scraper config from `scraper_config.json`.

```json
{ "sites": ["lnkd", "stepstone"], "hours_old": 24, "results_per_category": 35 }
```

#### `PATCH /api/scraper-config`

Update one or more scraper settings. Changes take effect on the next scrape cycle (daemon reads config live).

```json
// Request body (all fields optional)
{ "sites": ["lnkd", "indeed", "stepstone"], "hours_old": 48, "results_per_category": 50 }
```

### Applied jobs

#### `GET /api/applied-jobs`

Returns all jobs you have marked as applied, sorted by most recent first.

#### `POST /api/applied-jobs`

Mark a job as applied.

```json
// Request body
{ "url": "https://...", "company": "Zalando", "title": "Backend Engineer" }
```

#### `DELETE /api/applied-jobs/{url}`

Remove a job from the applied list.

#### `POST /api/applied-jobs/cv?job_url=...`

Upload a CV (PDF/DOC/DOCX) for an applied job. Files are **content-addressed** — identical file content maps to the same key so duplicates are stored only once on disk.

Returns: `{ "cv_filename": "my_cv.pdf", "cv_file_key": "abc123...pdf" }`

CV files are stored in `frontend/backend/cv_uploads/` using a 24-char SHA-256 prefix as the filename.

#### `GET /api/cv/{file_key}`

Download a stored CV by its content-hash key.

## Files

### `main.py`

FastAPI application. CORS is configured to allow `http://localhost:5173` (Vite) and `http://localhost:3000` (CRA fallback).

### `db.py`

PostgreSQL query layer using psycopg2. Key functions:

| Function                  | Purpose                                                 |
|---------------------------|---------------------------------------------------------|
| `ensure_schema()`         | Creates tables + runs migrations on startup             |
| `get_jobs(...)`           | Dynamic WHERE clause builder for the jobs endpoint      |
| `get_announcements(...)`  | Same pattern for announcements                          |
| `get_stats()`             | Aggregate counts for the dashboard header               |
| `get_locations(q)`        | Distinct location values for autocomplete               |
| `mark_visited(url)`       | Sets `visited = TRUE`                                   |
| `get_applied_jobs()`      | Returns applied list sorted by `applied_at DESC`        |
| `add_applied_job(...)`    | Inserts or updates an applied entry                     |
| `remove_applied_job(url)` | Deletes an applied entry                                |
| `update_cv(url, name, key)` | Saves CV filename + file key to the applied entry     |

## Dependencies (`requirements.txt`)

```
fastapi
uvicorn[standard]
psycopg2-binary
python-dotenv
python-multipart    # required for file uploads (UploadFile)
```

## Environment variables

Read from OS environment or a `.env` file in this directory:

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=JobScrap
DB_USER=postgres
DB_PASSWORD=yourpassword
```

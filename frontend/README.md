# frontend — React + TypeScript Dashboard

Dark-mode job dashboard. Displays scraped jobs and hiring posts with filtering, tagging, pagination, applied-job tracking, and CV attachment.

## Run

```bash
cd LinkedInJobAlerts/frontend

npm install       # first time only
npm run dev       # Vite dev server at http://localhost:5173
```

The FastAPI backend must be running on port 8000 for data to load.

## File structure

```
src/
├── types/
│   └── job.ts                  # TypeScript interfaces — Job, Announcement
│
├── api/
│   ├── jobs.ts                 # fetch() wrappers for jobs, applied, CV, revaluate
│   └── scraper.ts              # fetch() wrappers for scraper config
│
├── hooks/
│   ├── useJobs.ts              # Job list state, refetches on filter change
│   ├── useAnnouncements.ts     # Announcement list state (same pattern)
│   └── useApplied.ts           # Applied-job tracker (synced to DB via API)
│
├── components/
│   ├── FilterBar.tsx           # Site multi-select, tier, tag, date range, location
│   ├── JobCard.tsx             # Single compact job row with CV attachment
│   ├── CompanyGroup.tsx        # Collapsible group for companies with multiple jobs
│   ├── AnnouncementRow.tsx     # Single hiring post row
│   ├── AppliedPanel.tsx        # Applied tab — list of tracked applications
│   ├── ScraperConfig.tsx       # Config panel (sites, hours_old, results_per_category)
│   ├── StatsBanner.tsx         # Job count in the header bar
│   ├── TierBadge.tsx           # Priority badge (P1 green → P100 red)
│   └── TagBadge.tsx            # Tech tag badge (color-coded by category)
│
├── App.tsx                     # Root — tabs, layout, wires hooks to components
├── main.tsx                    # React entry point (ReactDOM.createRoot)
└── index.css                   # Tailwind directives + dark base + thin scrollbars
```

## UI layout

```
┌──────────────────────────────────────────────────────────────────┐
│  💼 Job Alert  [Jobs 2159] [Announcements 42] [Applied 7]  ⚙ ⟳  │  ← Header
├──────────────────────────────────────────────────────────────────┤
│  [Search…] [Site▼] [Max tier▼] [Tag▼] [Category▼]               │  ← FilterBar
│  [From…] [To…] [Location…]  [Clear]                              │
├──────────────────────────────────────────────────────────────────┤
│  P  │ Title · Company · Tags                  │ Flags │ Apps │ Site│
│ [1] │ Senior Java Engineer · Zalando          │       │  42  │ LI │
│     │ Berlin · [java] [spring] [aws] [remote] │       │      │    │
│ ▶ COMPANY GROUP (3 jobs) ─────────────────────────────────────── │
│ [1] │ Backend Developer · Google              │       │  12  │ SS │
├──────────────────────────────────────────────────────────────────┤
│                   ← Prev  1–50 of 2159  Next →                   │
└──────────────────────────────────────────────────────────────────┘
```

Tabs:
- **Jobs** — main job list with FilterBar
- **Announcements** — hiring posts with search + source filter
- **Applied** — applications you have tracked with CV attachments

## Components

### `FilterBar.tsx`

| Control         | Behaviour                                                        |
|-----------------|------------------------------------------------------------------|
| Search          | Substring match on title + company (debounced)                  |
| Site            | Dropdown with checkboxes — select any combination of lnkd / indeed / stepstone |
| Max tier        | 1 (top only) / 10 / 50 / 100 (all)                             |
| Tag             | Single tag filter (java / python / aws / remote / …)            |
| Category        | Backend / Data / QA / Cloud / Product / IT & Ops                |
| Date from / to  | Filter by `found_at` (when the scraper first saw the job)       |
| Location        | Partial match with datalist autocomplete from `/api/locations`  |
| Clear           | Resets all filters to defaults                                   |

### `JobCard.tsx`

Two-line compact row per job:
- **Line 1:** `[TierBadge]` title (link) · company (apply toggle) · `[FRAUD]` if flagged
- **Line 2:** location · `[tag] [tag]` · date posted

Left-border color coding:
- Rose — `ad` tag (training / bootcamp listing)
- Orange — `no-reviews` tag (Indeed fraud signal)
- Green — job is in your applied list

Clicking the **company name** toggles it in your applied list.
Clicking the **title** opens the job URL and marks it as visited (dims to 50% opacity).

When a job is in the applied list, a CV attachment row appears below. Clicking the file name replaces the CV.

### `CompanyGroup.tsx`

When a company has more than one job in the current page, they are collapsed into a single group row showing the company name and job count. Clicking expands to show all jobs. Apply/CV actions work per-job within the group.

### `AppliedPanel.tsx`

Shows all applied jobs sorted by most recent. Each row has:
- Company name + job title + link
- Date applied
- CV filename (if attached)
- Remove button

### `ScraperConfig.tsx`

Floating panel (toggled by ⚙ Config in the header). Reads from and writes to `/api/scraper-config`. Changes are picked up by the daemon on its next scan cycle — no restart needed.

## Tags

### `TierBadge.tsx`

| Tier range | Display    | Color  |
|------------|------------|--------|
| ≤ 10       | P1 – P10   | Green  |
| ≤ 60       | P11 – P60  | Yellow |
| > 60       | P61 – P100 | Red    |

### `TagBadge.tsx`

| Tag              | Color           | Meaning                                      |
|------------------|-----------------|----------------------------------------------|
| `java`           | Orange          |                                              |
| `python`         | Blue            |                                              |
| `javascript`     | Yellow          |                                              |
| `typescript`     | Sky             |                                              |
| `golang`         | Cyan            |                                              |
| `rust`           | Red             |                                              |
| `kotlin`         | Violet          |                                              |
| `scala`          | Rose            |                                              |
| `cobol`          | Gray            |                                              |
| `vue`            | Emerald         |                                              |
| `react`          | Sky             |                                              |
| `angular`        | Rose            |                                              |
| `spring`         | Green           |                                              |
| `django`         | Green           |                                              |
| `fastapi`        | Teal            |                                              |
| `dotnet`         | Purple          |                                              |
| `aws`            | Amber           |                                              |
| `azure`          | Sky             |                                              |
| `kubernetes`     | Indigo          |                                              |
| `docker`         | Blue            |                                              |
| `remote`         | Violet          |                                              |
| `hybrid`         | Fuchsia         |                                              |
| `english`        | Teal            | English required (positive signal)           |
| `german`         | Amber           | German required (negative signal)            |
| `ad`             | Rose bold       | Training/bootcamp ad masquerading as a job   |
| `no-reviews`     | Orange bold     | Indeed company with zero reviews             |

## Data types (`types/job.ts`)

```typescript
interface Job {
  url:                   string;
  site:                  string;          // "lnkd" | "indeed" | "stepstone"
  title:                 string;
  company:               string;
  location:              string | null;
  tier:                  number;          // 1–100 priority score
  tags:                  string | null;   // "java,aws,remote" comma-separated
  found_at:              string;          // ISO datetime
  date_posted:           string | null;
  applicants:            number | null;
  is_reposted:           boolean;
  is_promoted:           boolean;
  is_fraud:              boolean;
  is_remote:             boolean;
  job_type:              string | null;
  job_level:             string | null;
  keyword:               string | null;
  visited:               boolean;
  cv_filename:           string | null;   // attached CV original filename
}
```

## Custom hooks

### `useJobs(query: JobQuery)`

Re-fetches on every `query` change (deep-compared by `JSON.stringify`). Returns `{ jobs, total, loading, error }`. Cancels in-flight requests when query changes before the response arrives.

### `useAnnouncements(query: AnnouncementQuery)`

Same pattern as `useJobs`, different endpoint.

### `useApplied()`

Syncs applied-job state with the DB via `/api/applied-jobs`. Exposes:
- `isApplied(company)` / `isJobApplied(url)` — query applied state
- `toggleApplied(url, company, title)` — add or remove
- `attachCv(url, file)` — upload and link a CV
- `appliedList` / `appliedCount` — for the Applied tab

## Build for production

```bash
npm run build    # outputs to dist/
npm run preview  # serve the dist/ build locally
```

The `dist/` folder can be served by any static file host or by the FastAPI backend via `StaticFiles`.

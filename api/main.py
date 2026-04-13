import sys, os, hashlib, pathlib
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv(pathlib.Path(__file__).parent.parent / ".env")

from fastapi import FastAPI, HTTPException, Query, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import db
from job_alert import rescorer, fraud_detector, user_config
from job_alert.config import CATEGORIES

app = FastAPI(title="Job Alert API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    db.ensure_schema()


class ScraperConfigUpdate(BaseModel):
    sites:                list[str] | None = None
    hours_old:            int       | None = None
    results_per_category: int       | None = None


@app.get("/api/scraper-config")
def get_scraper_config():
    return user_config.get()


@app.patch("/api/scraper-config")
def update_scraper_config(body: ScraperConfigUpdate):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    return user_config.save(updates)


@app.get("/api/locations")
def list_locations(q: str | None = Query(None)):
    return db.get_locations(q=q)


@app.get("/api/categories")
def list_categories():
    return [{"name": name, "keywords": kws} for name, kws in CATEGORIES.items()]


@app.get("/api/jobs")
def list_jobs(
    site:             list[str] | None = Query(None),
    max_tier:         int  | None      = Query(None),
    tag:              str  | None      = Query(None),
    search:           str  | None      = Query(None),
    fraud_only:       bool             = Query(False),
    hide_promoted:    bool             = Query(False),
    hide_german:      bool             = Query(False),
    hide_german_desc: bool             = Query(False),
    category:         str  | None      = Query(None),
    date_from:        str  | None      = Query(None),
    date_to:          str  | None      = Query(None),
    location:         str  | None      = Query(None),
    sort_by:          str  | None      = Query(None),
    limit:            int              = Query(50, ge=1, le=200),
    offset:           int              = Query(0,  ge=0),
):
    keywords = CATEGORIES.get(category) if category else None
    jobs, total = db.get_jobs(
        sites=site, max_tier=max_tier, tag=tag,
        search=search, fraud_only=fraud_only, hide_promoted=hide_promoted,
        hide_german=hide_german, hide_german_desc=hide_german_desc,
        keywords=keywords, date_from=date_from, date_to=date_to, location=location,
        sort_by=sort_by, limit=limit, offset=offset,
    )
    return {"jobs": jobs, "total": total}


class VisitedBody(BaseModel):
    url: str

@app.patch("/api/jobs/visited")
def mark_visited(body: VisitedBody):
    db.mark_visited(body.url)
    return {"ok": True}


@app.get("/api/announcements")
def list_announcements(
    search:   str | None = Query(None),
    approach: str | None = Query(None),
    limit:    int            = Query(100, ge=1, le=200),
    offset:   int            = Query(0,   ge=0),
):
    rows, total = db.get_announcements(search=search, approach=approach, limit=limit, offset=offset)
    return {"announcements": rows, "total": total}


@app.get("/api/stats")
def get_stats():
    return db.get_stats()


@app.post("/api/admin/revaluate")
def revaluate_all():
    total, rescored_count = rescorer.rescore_all()
    fraud_count = fraud_detector.detect()
    return {
        "total":        total,
        "rescored":     rescored_count,
        "fraud_flagged": fraud_count,
    }


class AppliedJobBody(BaseModel):
    url:     str
    company: str
    title:   str = ""

@app.get("/api/applied-jobs")
def list_applied_jobs():
    return db.get_applied_jobs()

@app.post("/api/applied-jobs", status_code=201)
def mark_applied_job(body: AppliedJobBody):
    db.add_applied_job(body.url, body.company, body.title)
    return {"ok": True}

@app.delete("/api/applied-jobs/{url:path}")
def unmark_applied_job(url: str):
    db.remove_applied_job(url)
    return {"ok": True}


_CV_DIR = pathlib.Path(__file__).parent.parent / "cv_uploads"
_CV_DIR.mkdir(exist_ok=True)
_ALLOWED_EXTS = {".pdf", ".doc", ".docx"}


@app.post("/api/applied-jobs/cv")
async def upload_cv(job_url: str = Query(...), file: UploadFile = File(...)):
    ext = pathlib.Path(file.filename or "cv.pdf").suffix.lower()
    if ext not in _ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"Only PDF/DOC/DOCX allowed, got {ext}")

    content = await file.read()
    file_key = hashlib.sha256(content).hexdigest()[:24] + ext
    dest = _CV_DIR / file_key

    if not dest.exists():
        dest.write_bytes(content)

    db.update_cv(job_url, file.filename, file_key)
    return {"cv_filename": file.filename, "cv_file_key": file_key}


class BlacklistBody(BaseModel):
    company: str
    reason:  str | None = None

@app.get("/api/blacklist")
def list_blacklist():
    return db.get_blacklisted_companies()

@app.post("/api/blacklist", status_code=201)
def add_to_blacklist(body: BlacklistBody):
    db.add_blacklisted_company(body.company, body.reason)
    return {"ok": True}

@app.delete("/api/blacklist/{company:path}")
def remove_from_blacklist(company: str):
    db.remove_blacklisted_company(company)
    return {"ok": True}


class DemoteBody(BaseModel):
    company: str
    days:    int = 14

@app.get("/api/demoted")
def list_demoted():
    return db.get_demoted_companies()

@app.post("/api/demoted", status_code=201)
def demote_company(body: DemoteBody):
    db.demote_company(body.company, body.days)
    return {"ok": True}

@app.delete("/api/demoted/{company:path}")
def undemote_company(company: str):
    db.undemote_company(company)
    return {"ok": True}


@app.get("/api/cv/{file_key:path}")
def download_cv(file_key: str):
    path = _CV_DIR / file_key
    if not path.exists():
        raise HTTPException(status_code=404, detail="CV file not found")
    return FileResponse(path, filename=file_key)

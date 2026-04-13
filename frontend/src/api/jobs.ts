import type { JobsResponse, Stats, AnnouncementsResponse } from "../types/job";

const BASE_URL = "http://localhost:8000";

export interface JobQuery {
  site?:       string[];  // multi-select: ["lnkd", "stepstone"] etc.
  max_tier?:   number;
  tag?:        string;
  search?:     string;
  fraud_only?:     boolean;
  hide_promoted?:    boolean;
  hide_german?:      boolean;
  hide_german_desc?: boolean;
  category?:         string;
  date_from?:        string;
  date_to?:          string;
  location?:         string;  // partial match on location column
  sort_by?:          string;  // tier_asc | date_desc | date_asc | posted_desc | posted_asc
  limit?:      number;
  offset?:     number;
  _v?:         number;   // bump to force a refetch — never sent to the API
}

export interface Category {
  name:     string;
  keywords: string[];
}

export async function fetchJobs(query: JobQuery = {}): Promise<JobsResponse> {
  const params = new URLSearchParams();
  if (query.site       != null) query.site.forEach(s => params.append("site", s));
  if (query.max_tier   != null) params.set("max_tier",   String(query.max_tier));
  if (query.tag        != null) params.set("tag",        query.tag);
  if (query.search     != null) params.set("search",     query.search);
  if (query.fraud_only)         params.set("fraud_only",    "true");
  if (query.hide_promoted)      params.set("hide_promoted", "true");
  if (query.hide_german)        params.set("hide_german",      "true");
  if (query.hide_german_desc)   params.set("hide_german_desc", "true");
  if (query.category   != null) params.set("category",   query.category);
  if (query.date_from  != null) params.set("date_from",  query.date_from);
  if (query.date_to    != null) params.set("date_to",    query.date_to);
  if (query.location   != null) params.set("location",   query.location);
  if (query.sort_by    != null) params.set("sort_by",    query.sort_by);
  if (query.limit      != null) params.set("limit",      String(query.limit));
  if (query.offset     != null) params.set("offset",     String(query.offset));

  const response = await fetch(`${BASE_URL}/api/jobs?${params}`);
  if (!response.ok) throw new Error(`API error ${response.status}: ${response.statusText}`);
  return response.json() as Promise<JobsResponse>;
}

export interface AnnouncementQuery {
  search?:   string;
  approach?: string;
  limit?:    number;
  offset?:   number;
}

export async function fetchAnnouncements(query: AnnouncementQuery = {}): Promise<AnnouncementsResponse> {
  const params = new URLSearchParams();
  if (query.search   != null) params.set("search",   query.search);
  if (query.approach != null) params.set("approach", query.approach);
  if (query.limit    != null) params.set("limit",    String(query.limit));
  if (query.offset   != null) params.set("offset",   String(query.offset));

  const response = await fetch(`${BASE_URL}/api/announcements?${params}`);
  if (!response.ok) throw new Error(`API error ${response.status}: ${response.statusText}`);
  return response.json() as Promise<AnnouncementsResponse>;
}

export async function fetchCategories(): Promise<Category[]> {
  const response = await fetch(`${BASE_URL}/api/categories`);
  if (!response.ok) throw new Error(`API error ${response.status}: ${response.statusText}`);
  return response.json() as Promise<Category[]>;
}

export async function fetchStats(): Promise<Stats> {
  const response = await fetch(`${BASE_URL}/api/stats`);
  if (!response.ok) throw new Error(`API error ${response.status}: ${response.statusText}`);
  return response.json() as Promise<Stats>;
}

export interface RevaluateResult {
  total:        number;
  rescored:     number;
  fraud_flagged: number;
}

export async function fetchLocations(q: string): Promise<string[]> {
  const params = new URLSearchParams();
  if (q) params.set("q", q);
  const res = await fetch(`${BASE_URL}/api/locations?${params}`);
  if (!res.ok) return [];
  return res.json();
}

export async function revaluateAll(): Promise<RevaluateResult> {
  const response = await fetch(`${BASE_URL}/api/admin/revaluate`, { method: "POST" });
  if (!response.ok) throw new Error(`Revaluate failed: ${response.status} ${response.statusText}`);
  return response.json() as Promise<RevaluateResult>;
}

export async function markJobVisited(url: string): Promise<void> {
  await fetch(`${BASE_URL}/api/jobs/visited`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
}

export interface AppliedJob {
  url:          string;
  company:      string;
  title:        string;
  cv_filename:  string | null;
  cv_file_key:  string | null;
  applied_at:   string;  // ISO 8601
}

export async function fetchAppliedJobs(): Promise<AppliedJob[]> {
  const response = await fetch(`${BASE_URL}/api/applied-jobs`);
  if (!response.ok) throw new Error(`API error ${response.status}: ${response.statusText}`);
  return response.json() as Promise<AppliedJob[]>;
}

export async function addAppliedJob(url: string, company: string, title: string): Promise<void> {
  await fetch(`${BASE_URL}/api/applied-jobs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, company, title }),
  });
}

export async function removeAppliedJob(url: string): Promise<void> {
  await fetch(`${BASE_URL}/api/applied-jobs/${encodeURIComponent(url)}`, { method: "DELETE" });
}

export async function uploadCv(jobUrl: string, file: File): Promise<{ cv_filename: string; cv_file_key: string }> {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(`${BASE_URL}/api/applied-jobs/cv?job_url=${encodeURIComponent(jobUrl)}`, {
    method: "POST",
    body: form,
  });
  if (!response.ok) throw new Error(`CV upload failed: ${response.statusText}`);
  return response.json();
}

export function cvDownloadUrl(fileKey: string): string {
  return `${BASE_URL}/api/cv/${fileKey}`;
}

export interface DemotedCompany {
  company:    string;
  expires_at: string;  // ISO 8601
  added_at:   string;
}

export async function fetchDemoted(): Promise<DemotedCompany[]> {
  const res = await fetch(`${BASE_URL}/api/demoted`);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

export async function demoteCompany(company: string, days = 14): Promise<void> {
  await fetch(`${BASE_URL}/api/demoted`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ company, days }),
  });
}

export async function undemoteCompany(company: string): Promise<void> {
  await fetch(`${BASE_URL}/api/demoted/${encodeURIComponent(company)}`, { method: "DELETE" });
}

export interface BlacklistedCompany {
  company:  string;
  reason:   string | null;
  added_at: string;  // ISO 8601
}

export async function fetchBlacklist(): Promise<BlacklistedCompany[]> {
  const res = await fetch(`${BASE_URL}/api/blacklist`);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

export async function addToBlacklist(company: string, reason?: string): Promise<void> {
  await fetch(`${BASE_URL}/api/blacklist`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ company, reason: reason ?? null }),
  });
}

export async function removeFromBlacklist(company: string): Promise<void> {
  await fetch(`${BASE_URL}/api/blacklist/${encodeURIComponent(company)}`, { method: "DELETE" });
}

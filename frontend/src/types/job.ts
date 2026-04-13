export interface Job {
  url:         string;
  site:        string;           // "lnkd" | "indeed" | "stepstone"
  title:       string;
  company:     string;
  location:    string;
  tier:        number;           // 1 = highest priority, 100 = lowest
  tags:        string | null;    // stored as "java,python,aws" — use parseTags() to split
  found_at:    string;           // ISO 8601 datetime string
  date_posted: string | null;
  applicants:  number | null;
  is_reposted:  boolean;
  is_promoted:  boolean;
  job_type:     string | null;
  is_remote:   boolean;
  job_level:   string | null;
  keyword:     string;
  visited:     boolean;
  is_fraud:    boolean;
}

export interface JobsResponse {
  jobs:  Job[];
  total: number;
}

export interface Stats {
  total:   number;
  by_site: Record<string, number>;  // e.g. { lnkd: 42, indeed: 18 }
  by_tier: Record<string, number>;  // e.g. { high: 10, medium: 30, low: 20 }
}

export interface Announcement {
  id:          string;
  post_url:    string;
  poster_name: string;
  poster_url:  string;
  snippet:     string;
  query_used:  string;
  approach:    string;   // "playwright" | "voyager" | "google"
  found_at:    string;
}

export interface AnnouncementsResponse {
  announcements: Announcement[];
  total:         number;
}

// Parse comma-separated tags string into an array of trimmed strings.
// "java,python,aws" → ["java", "python", "aws"]
export function parseTags(tags: string | null): string[] {
  if (!tags) return [];
  return tags.split(",").map(t => t.trim()).filter(Boolean);
}

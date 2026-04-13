const BASE = "http://localhost:8000";

export interface ScraperConfig {
  sites:                string[];
  hours_old:            number;
  results_per_category: number;
}

export async function getScraperConfig(): Promise<ScraperConfig> {
  const res = await fetch(`${BASE}/api/scraper-config`);
  if (!res.ok) throw new Error(`Failed to fetch scraper config: ${res.status}`);
  return res.json();
}

export async function updateScraperConfig(updates: Partial<ScraperConfig>): Promise<ScraperConfig> {
  const res = await fetch(`${BASE}/api/scraper-config`, {
    method:  "PATCH",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify(updates),
  });
  if (!res.ok) throw new Error(`Failed to update scraper config: ${res.status}`);
  return res.json();
}

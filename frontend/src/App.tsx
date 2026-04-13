import { useState } from "react";
import { FilterBar }        from "./components/FilterBar";
import { JobCard }          from "./components/JobCard";
import { CompanyGroup }     from "./components/CompanyGroup";
import { StatsBanner }      from "./components/StatsBanner";
import { AnnouncementRow }  from "./components/AnnouncementRow";
import { AppliedPanel }     from "./components/AppliedPanel";
import { useJobs }          from "./hooks/useJobs";
import { useAnnouncements } from "./hooks/useAnnouncements";
import { useApplied }       from "./hooks/useApplied";
import { useBlacklist }     from "./hooks/useBlacklist";
import { useDemoted }      from "./hooks/useDemoted";
import type { Job } from "./types/job";
import { revaluateAll }     from "./api/jobs";
import type { JobQuery, AnnouncementQuery, RevaluateResult } from "./api/jobs";
import { ScraperConfig }   from "./components/ScraperConfig";

type Tab = "jobs" | "announcements" | "applied" | "blacklist";

type JobRow =
  | { kind: "single"; job: Job }
  | { kind: "group";  company: string; jobs: Job[] };

function buildRows(jobs: Job[]): JobRow[] {
  const groups = new Map<string, Job[]>();
  for (const job of jobs) {
    const arr = groups.get(job.company) ?? [];
    arr.push(job);
    groups.set(job.company, arr);
  }

  const seen = new Set<string>();
  const rows: JobRow[] = [];
  for (const job of jobs) {
    const grp = groups.get(job.company)!;
    if (grp.length > 1) {
      if (!seen.has(job.company)) {
        seen.add(job.company);
        rows.push({ kind: "group", company: job.company, jobs: grp });
      }
    } else {
      rows.push({ kind: "single", job });
    }
  }
  return rows;
}

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>("jobs");

  const [jobQuery, setJobQuery] = useState<JobQuery>({ site: ["linkedin", "stepstone"], max_tier: 1, limit: 50, offset: 0 });
  const { jobs, total: jobTotal, loading: jobLoading, error: jobError } = useJobs(jobQuery);

  const [annQuery, setAnnQuery] = useState<AnnouncementQuery>({ limit: 100, offset: 0 });
  const { announcements, total: annTotal, loading: annLoading, error: annError } = useAnnouncements(annQuery);

  const { isApplied, isJobApplied, toggleApplied, attachCv, appliedList, appliedCount } = useApplied();
  const { isBlacklisted, blacklistCompany, unblacklistCompany, blacklistList, blacklistCount } = useBlacklist();
  const { isDemoted, demote, undemote, demotedList } = useDemoted();

  function handleBlacklist(company: string) {
    blacklistCompany(company);
    setJobQuery(prev => ({ ...prev, _v: (prev._v ?? 0) + 1 }));
  }

  const getCvFilename = (url: string): string | null =>
    appliedList.find(e => e.url === url)?.cvFilename ?? null;

  const [showConfig, setShowConfig] = useState(false);

  const [revalLoading, setRevalLoading] = useState(false);
  const [revalResult,  setRevalResult]  = useState<RevaluateResult | null>(null);
  const [revalError,   setRevalError]   = useState<string | null>(null);

  async function handleRevaluate() {
    setRevalLoading(true);
    setRevalResult(null);
    setRevalError(null);
    try {
      const result = await revaluateAll();
      setRevalResult(result);
      setJobQuery(prev => ({ ...prev, _v: (prev._v ?? 0) + 1 }));
    } catch (e) {
      setRevalError(e instanceof Error ? e.message : String(e));
    } finally {
      setRevalLoading(false);
    }
  }

  function updateJobQuery(next: Partial<JobQuery>): void {
    setJobQuery(prev => ({ ...prev, ...next }));
  }

  const jobLimit  = jobQuery.limit  ?? 100;
  const jobOffset = jobQuery.offset ?? 0;
  const annLimit  = annQuery.limit  ?? 100;
  const annOffset = annQuery.offset ?? 0;

  const rows = buildRows(jobs);

  function TabBtn({ id, label, count }: { id: Tab; label: string; count: number }) {
    const active = activeTab === id;
    return (
      <button
        onClick={() => setActiveTab(id)}
        className={`px-3 py-1 text-xs font-medium rounded transition-colors
          ${active
            ? "bg-gray-700 text-gray-100"
            : "text-gray-500 hover:text-gray-300 hover:bg-gray-800"}`}
      >
        {label}
        <span className={`ml-1.5 text-[10px] ${active ? "text-gray-400" : "text-gray-600"}`}>
          {count.toLocaleString()}
        </span>
      </button>
    );
  }

  return (
    <div className="min-h-screen bg-[#0a0a0a] flex flex-col text-gray-200">

      <header className="flex items-center justify-between px-4 py-2 bg-[#111111] border-b border-gray-800">
        <div className="flex items-center gap-3">
          <span className="text-lg">💼</span>
          <h1 className="text-sm font-bold text-gray-100 tracking-wide">Job Alert</h1>
          <div className="flex items-center gap-1 ml-2">
            <TabBtn id="jobs"          label="Jobs"          count={jobTotal} />
            <TabBtn id="announcements" label="Announcements" count={annTotal} />
            <TabBtn id="applied"       label="Applied"       count={appliedCount} />
            <TabBtn id="blacklist"     label="Blacklist"     count={blacklistCount} />
          </div>
        </div>
        <div className="flex items-center gap-2">
          {revalResult && !revalLoading && (
            <span className="text-[10px] text-green-400">
              ✓ {revalResult.rescored} rescored · {revalResult.fraud_flagged} fraud
            </span>
          )}
          {revalError && !revalLoading && (
            <span className="text-[10px] text-red-400" title={revalError}>⚠ revaluate failed</span>
          )}
          <button
            onClick={() => setShowConfig(v => !v)}
            title="Scraper settings"
            className={`px-2.5 py-1 text-xs rounded border transition-colors
              ${showConfig
                ? "bg-gray-700 border-gray-600 text-gray-200"
                : "border-gray-700 text-gray-400 hover:text-gray-200 hover:bg-gray-800"}`}
          >
            ⚙ Config
          </button>
          <button
            onClick={handleRevaluate}
            disabled={revalLoading}
            title="Re-score priorities, update tags, and re-run fraud detection on all jobs"
            className="px-2.5 py-1 text-xs rounded border border-gray-700 text-gray-400
                       hover:text-gray-200 hover:bg-gray-800 disabled:opacity-40
                       transition-colors flex items-center gap-1"
          >
            {revalLoading ? (
              <span className="animate-spin inline-block w-3 h-3 border border-gray-400 border-t-transparent rounded-full" />
            ) : "⟳"}
            Re-evaluate
          </button>
          <StatsBanner
            total={activeTab === "jobs" ? jobTotal : annTotal}
            loading={activeTab === "jobs" ? jobLoading : annLoading}
          />
        </div>
      </header>

      {showConfig && <ScraperConfig onClose={() => setShowConfig(false)} />}

      {activeTab === "jobs" && (
        <>
          <FilterBar query={jobQuery} onChange={updateJobQuery} />
          <main className="flex-1">
            {jobError && (
              <div className="mx-4 mt-3 px-3 py-2 bg-red-950 border border-red-800 text-red-400 rounded text-xs">
                {jobError} — Is the FastAPI backend running on port 8000?
              </div>
            )}
            {jobLoading && jobs.length === 0 && (
              <div className="px-4 py-3 space-y-1">
                {Array.from({ length: 10 }).map((_, i) => (
                  <div key={i} className="h-10 bg-gray-900 rounded animate-pulse" />
                ))}
              </div>
            )}
            {!jobLoading && jobs.length === 0 && !jobError && (
              <div className="text-center text-gray-600 py-20 text-sm">No jobs match the current filters.</div>
            )}
            {rows.length > 0 && (
              <>
                <div className="flex items-center gap-3 px-4 py-1 border-b border-gray-800 bg-[#0f0f0f]">
                  <div className="w-9 shrink-0 text-[10px] text-gray-500 uppercase tracking-wider">P</div>
                  <div className="flex-1 text-[10px] text-gray-500 uppercase tracking-wider">Title · Company · Tags</div>
                  <div className="w-16 text-right text-[10px] text-gray-500 uppercase tracking-wider shrink-0">Flags</div>
                  <div className="w-16 text-right text-[10px] text-gray-500 uppercase tracking-wider shrink-0">Applicants</div>
                  <div className="w-8 text-right text-[10px] text-gray-500 uppercase tracking-wider shrink-0">Site</div>
                </div>
                {rows.map(row =>
                  row.kind === "group"
                    ? <CompanyGroup
                        key={row.company}
                        company={row.company}
                        jobs={row.jobs}
                        applied={isApplied(row.company)}
                        isJobApplied={isJobApplied}
                        onToggleApplied={toggleApplied}
                        onAttachCv={attachCv}
                        getCvFilename={getCvFilename}
                        onBlacklist={handleBlacklist}
                        isDemoted={isDemoted}
                        onDemote={demote}
                        onUndemote={undemote}
                      />
                    : <JobCard
                        key={row.job.url}
                        job={row.job}
                        isJobApplied={isJobApplied}
                        onToggleApplied={toggleApplied}
                        onAttachCv={attachCv}
                        cvFilename={getCvFilename(row.job.url)}
                        onBlacklist={handleBlacklist}
                        isDemoted={isDemoted}
                        onDemote={demote}
                        onUndemote={undemote}
                      />
                )}
              </>
            )}
            {jobs.length > 0 && (
              <div className="flex justify-center items-center gap-3 py-4 border-t border-gray-800">
                <button disabled={jobOffset === 0}
                  onClick={() => updateJobQuery({ offset: Math.max(0, jobOffset - jobLimit) })}
                  className="px-3 py-1 text-xs rounded border border-gray-700 text-gray-400 disabled:opacity-30 hover:bg-gray-800">
                  ← Prev
                </button>
                <span className="text-xs text-gray-600">
                  {jobOffset + 1}–{Math.min(jobOffset + jobLimit, jobTotal)} of {jobTotal.toLocaleString()}
                </span>
                <button disabled={jobOffset + jobLimit >= jobTotal}
                  onClick={() => updateJobQuery({ offset: jobOffset + jobLimit })}
                  className="px-3 py-1 text-xs rounded border border-gray-700 text-gray-400 disabled:opacity-30 hover:bg-gray-800">
                  Next →
                </button>
              </div>
            )}
          </main>
        </>
      )}

      {activeTab === "applied" && (
        <AppliedPanel
          entries={appliedList}
          onRemove={toggleApplied}
        />
      )}

      {activeTab === "blacklist" && (
        <main className="flex-1 px-4 py-4 max-w-2xl">
          <p className="text-xs text-gray-500 mb-3">
            Companies on this list are permanently hidden from the Jobs tab.
          </p>
          {blacklistList.length === 0 && (
            <div className="text-center text-gray-600 py-16 text-sm">
              No companies blacklisted yet — click ⊘ block on any job card.
            </div>
          )}
          {blacklistList.map(entry => (
            <div key={entry.company}
                 className="flex items-center justify-between px-3 py-2 border-b border-gray-800 text-sm">
              <div>
                <span className="text-gray-200 font-medium">{entry.company}</span>
                {entry.reason && (
                  <span className="ml-2 text-xs text-gray-500">{entry.reason}</span>
                )}
                <span className="ml-2 text-[10px] text-gray-600">
                  {new Date(entry.added_at).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" })}
                </span>
              </div>
              <button
                onClick={() => unblacklistCompany(entry.company)}
                title="Remove from blacklist"
                className="text-xs text-gray-500 hover:text-red-400 px-2 py-0.5 rounded
                           hover:bg-red-950/40 transition-colors"
              >
                ✕ remove
              </button>
            </div>
          ))}
        </main>
      )}

      {activeTab === "announcements" && (
        <main className="flex-1">
          <div className="flex items-center gap-2 px-4 py-2 bg-[#111111] border-b border-gray-800 sticky top-0 z-10">
            <input
              type="search"
              placeholder="Search poster, snippet, or query…"
              value={annQuery.search ?? ""}
              onChange={e => setAnnQuery(prev => ({ ...prev, search: e.target.value || undefined, offset: 0 }))}
              className="flex-1 min-w-40 px-2.5 py-1 text-xs rounded border border-gray-700
                         bg-gray-900 text-gray-200 placeholder-gray-600
                         focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
            <select
              value={annQuery.approach ?? ""}
              onChange={e => setAnnQuery(prev => ({ ...prev, approach: e.target.value || undefined, offset: 0 }))}
              className="px-2.5 py-1 text-xs rounded border border-gray-700 bg-gray-900 text-gray-200
                         focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              <option value="">All sources</option>
              <option value="playwright">Playwright</option>
              <option value="voyager">Voyager</option>
              <option value="google">Google</option>
            </select>
          </div>

          {annError && (
            <div className="mx-4 mt-3 px-3 py-2 bg-red-950 border border-red-800 text-red-400 rounded text-xs">
              {annError}
            </div>
          )}
          {annLoading && announcements.length === 0 && (
            <div className="px-4 py-3 space-y-1">
              {Array.from({ length: 8 }).map((_, i) => (
                <div key={i} className="h-12 bg-gray-900 rounded animate-pulse" />
              ))}
            </div>
          )}
          {!annLoading && announcements.length === 0 && !annError && (
            <div className="text-center text-gray-600 py-20 text-sm">
              No announcements yet — run the watcher to populate this tab.
            </div>
          )}
          {announcements.length > 0 && (
            <>
              <div className="flex items-center gap-3 px-4 py-1 border-b border-gray-800 bg-[#0f0f0f]">
                <div className="text-[10px] text-gray-500 uppercase tracking-wider">Source · Poster · Snippet</div>
              </div>
              {announcements.map(ann => <AnnouncementRow key={ann.id} ann={ann} />)}
            </>
          )}
          {annTotal > annLimit && (
            <div className="flex justify-center items-center gap-3 py-4 border-t border-gray-800">
              <button disabled={annOffset === 0}
                onClick={() => setAnnQuery(prev => ({ ...prev, offset: Math.max(0, annOffset - annLimit) }))}
                className="px-3 py-1 text-xs rounded border border-gray-700 text-gray-400 disabled:opacity-30 hover:bg-gray-800">
                ← Prev
              </button>
              <span className="text-xs text-gray-600">
                {annOffset + 1}–{Math.min(annOffset + annLimit, annTotal)} of {annTotal.toLocaleString()}
              </span>
              <button disabled={annOffset + annLimit >= annTotal}
                onClick={() => setAnnQuery(prev => ({ ...prev, offset: annOffset + annLimit }))}
                className="px-3 py-1 text-xs rounded border border-gray-700 text-gray-400 disabled:opacity-30 hover:bg-gray-800">
                Next →
              </button>
            </div>
          )}
        </main>
      )}
    </div>
  );
}

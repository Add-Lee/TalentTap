import { useState, useRef } from "react";
import type { Job } from "../types/job";
import { parseTags } from "../types/job";
import { TagBadge }      from "./TagBadge";
import { TierBadge }     from "./TierBadge";
import { markJobVisited } from "../api/jobs";

interface Props {
  company:         string;
  jobs:            Job[];
  applied:         boolean;
  isJobApplied:    (url: string) => boolean;
  onToggleApplied: (url: string, company: string, title: string) => void;
  onAttachCv:      (url: string, file: File) => Promise<void>;
  getCvFilename:   (url: string) => string | null;
  onBlacklist:     (company: string) => void;
  isDemoted:       (company: string) => boolean;
  onDemote:        (company: string) => void;
  onUndemote:      (company: string) => void;
}

function formatDate(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short" });
}

const SITE_ICON: Record<string, string> = {
  linkedin:  "LI",
  indeed:    "IN",
  stepstone: "SS",
};

const SITE_COLOR: Record<string, string> = {
  linkedin:  "text-blue-400",
  indeed:    "text-purple-400",
  stepstone: "text-orange-400",
};

export function CompanyGroup({ company, jobs, applied, isJobApplied, onToggleApplied, onAttachCv, getCvFilename, onBlacklist, isDemoted, onDemote, onUndemote }: Props) {
  const [idx, setIdx] = useState(0);
  const [visitedSet, setVisitedSet] = useState<Set<string>>(
    () => new Set(jobs.filter(j => j.visited).map(j => j.url))
  );
  const fileInputRef = useRef<HTMLInputElement>(null);

  const job     = jobs[idx];
  const tags    = parseTags(job.tags).filter(t => t !== "reposted" && t !== "promoted");
  const multi   = jobs.length > 1;
  const visited = visitedSet.has(job.url);

  function handleTitleClick() {
    if (!visitedSet.has(job.url)) {
      setVisitedSet(prev => new Set([...prev, job.url]));
      markJobVisited(job.url);
    }
  }

  function prev() { setIdx(i => (i - 1 + jobs.length) % jobs.length); }
  function next() { setIdx(i => (i + 1) % jobs.length); }

  return (
    <div className={`flex items-start gap-2 px-4 py-2 border-b border-gray-800/60
                    transition-colors duration-100
                    ${applied
                      ? "border-l-2 border-l-green-700 bg-green-950/10 hover:bg-green-950/15"
                      : "hover:bg-gray-900"}`}>

      {/* Tier badge */}
      <div className="pt-0.5 w-9 shrink-0">
        <TierBadge tier={job.tier} />
      </div>

      {/* ── Navigation arrows (LEFT side, always visible for multi) ── */}
      {multi && (
        <div className="flex flex-col items-center justify-center gap-0.5 shrink-0 self-stretch py-0.5">
          <button
            onClick={prev}
            title="Previous posting"
            className="text-[10px] font-bold text-gray-300 hover:text-white bg-gray-800 hover:bg-gray-700
                       w-5 h-5 flex items-center justify-center rounded transition-colors"
          >
            &lt;
          </button>
          <span className="text-[9px] text-gray-500 font-mono leading-none select-none">
            {idx + 1}/{jobs.length}
          </span>
          <button
            onClick={next}
            title="Next posting"
            className="text-[10px] font-bold text-gray-300 hover:text-white bg-gray-800 hover:bg-gray-700
                       w-5 h-5 flex items-center justify-center rounded transition-colors"
          >
            &gt;
          </button>
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 min-w-0">

        {/* Line 1: title @ company */}
        <div className="flex items-baseline gap-1.5 flex-wrap leading-tight">
          <a
            href={job.url}
            target="_blank"
            rel="noopener noreferrer"
            onClick={handleTitleClick}
            className={`text-sm font-medium hover:underline
              ${visited ? "text-gray-500 hover:text-gray-400" : "text-blue-400 hover:text-blue-300"}`}
          >
            {job.title}
          </a>
          <span className="text-gray-500 text-xs">@</span>
          <button
            onClick={() => onToggleApplied(job.url, company, job.title)}
            title={isJobApplied(job.url) ? "Remove from applied" : "Mark this job as applied"}
            className={`text-xs font-medium transition-colors duration-100 cursor-pointer
              ${applied ? "text-green-400 hover:text-red-400" : "text-gray-200 hover:text-green-400"}`}
          >
            {job.company}
          </button>
        </div>

        {/* Line 2: location · tags · date */}
        <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 mt-0.5">
          <span className="text-[11px] text-gray-400">{job.location}</span>
          {tags.length > 0 && <span className="text-gray-500">·</span>}
          {tags.map(tag => <TagBadge key={tag} tag={tag} />)}
          {job.date_posted && (
            <span className="text-[11px] text-gray-400">
              · {formatDate(job.date_posted)}
            </span>
          )}
        </div>

        {/* Line 3: CV attachment (only when this specific job is applied) */}
        {isJobApplied(job.url) && (
          <div className="mt-0.5">
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.doc,.docx"
              className="hidden"
              onChange={async e => {
                const file = e.target.files?.[0];
                if (file) await onAttachCv(job.url, file);
                e.target.value = "";
              }}
            />
            {getCvFilename(job.url) ? (
              <span
                onClick={() => fileInputRef.current?.click()}
                title="Click to replace CV"
                className="text-[10px] text-green-500 cursor-pointer hover:text-green-400"
              >
                📎 {getCvFilename(job.url)}
              </span>
            ) : (
              <button
                onClick={() => fileInputRef.current?.click()}
                className="text-[10px] text-gray-500 hover:text-gray-300 cursor-pointer"
              >
                📎 attach CV
              </button>
            )}
          </div>
        )}
      </div>

      {/* Flags column — reposted / promoted / action buttons */}
      <div className="w-16 flex flex-col items-end gap-0.5 shrink-0 pt-0.5">
        {job.is_reposted && <span className="text-[9px] font-bold px-1 rounded bg-amber-900/50 text-amber-400">REPOST</span>}
        {job.is_promoted && <span className="text-[9px] font-bold px-1 rounded bg-yellow-900/50 text-yellow-400">PROMO</span>}
        {isDemoted(company)
          ? <button
              onClick={() => onUndemote(company)}
              title={`Remove demotion for "${company}"`}
              className="text-[9px] px-1 rounded bg-orange-900/50 text-orange-400 hover:bg-orange-900/80
                         transition-colors duration-100 leading-tight"
            >
              ↑ restore
            </button>
          : <button
              onClick={() => onDemote(company)}
              title={`Demote "${company}" to P100 for 2 weeks`}
              className="text-[9px] px-1 rounded text-gray-600 hover:text-orange-400 hover:bg-orange-950/40
                         transition-colors duration-100 leading-tight"
            >
              ↓ demote
            </button>
        }
        <button
          onClick={() => onBlacklist(company)}
          title={`Blacklist "${company}" — hide all their jobs`}
          className="text-[9px] px-1 rounded text-gray-600 hover:text-red-400 hover:bg-red-950/40
                     transition-colors duration-100 leading-tight"
        >
          ⊘ block
        </button>
      </div>

      {/* Applicants — fixed column */}
      <div className="w-16 text-right text-[11px] font-mono shrink-0 pt-0.5 text-gray-400">
        {job.applicants != null ? job.applicants.toLocaleString() : "—"}
      </div>

      {/* Site label */}
      <div className={`w-8 text-right text-[11px] font-bold shrink-0 pt-0.5 ${SITE_COLOR[job.site] ?? "text-gray-500"}`}>
        {SITE_ICON[job.site] ?? job.site}
      </div>
    </div>
  );
}

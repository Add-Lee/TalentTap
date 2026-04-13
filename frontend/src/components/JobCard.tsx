import { useState, useRef } from "react";
import type { Job } from "../types/job";
import { parseTags } from "../types/job";
import { TagBadge }      from "./TagBadge";
import { TierBadge }     from "./TierBadge";
import { markJobVisited } from "../api/jobs";

interface Props {
  job:             Job;
  isJobApplied:    (url: string) => boolean;
  onToggleApplied: (url: string, company: string, title: string) => void;
  onAttachCv:      (url: string, file: File) => Promise<void>;
  cvFilename:      string | null;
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

export function JobCard({ job, isJobApplied, onToggleApplied, onAttachCv, cvFilename, onBlacklist, isDemoted, onDemote, onUndemote }: Props) {
  const tags = parseTags(job.tags).filter(t => t !== "reposted" && t !== "promoted");
  const isAd       = tags.includes("ad");
  const noReviews  = tags.includes("no-reviews");
  const [visited, setVisited] = useState(job.visited);
  const fileInputRef = useRef<HTMLInputElement>(null);

  function handleTitleClick() {
    if (!visited) {
      setVisited(true);
      markJobVisited(job.url);
    }
  }

  return (
    <div className={`flex items-start gap-3 px-4 py-2 border-b border-gray-800/60
                    transition-colors duration-100
                    ${isAd
                      ? "border-l-2 border-l-rose-600 bg-rose-950/20 hover:bg-rose-950/30"
                      : noReviews
                        ? "border-l-2 border-l-orange-500 bg-orange-950/20 hover:bg-orange-950/30"
                      : isJobApplied(job.url)
                        ? "border-l-2 border-l-green-700 bg-green-950/10 hover:bg-green-950/15"
                        : "hover:bg-gray-900"}
                    ${visited ? "opacity-50" : ""}`}>

      {/* Tier badge */}
      <div className="pt-0.5 w-9 shrink-0">
        <TierBadge tier={job.tier} />
      </div>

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
            onClick={() => onToggleApplied(job.url, job.company, job.title)}
            title={isJobApplied(job.url) ? "Remove from applied" : "Mark this job as applied"}
            className={`text-xs font-medium transition-colors duration-100 cursor-pointer
              ${isJobApplied(job.url) ? "text-green-400 hover:text-red-400" : "text-gray-200 hover:text-green-400"}`}
          >
            {job.company}
          </button>
          {job.is_fraud && (
            <span
              title="Same description found under multiple company names — likely fraudulent"
              className="text-[10px] font-bold px-1 py-0 rounded bg-red-900/60 text-red-400 border border-red-700"
            >
              FRAUD
            </span>
          )}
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

        {/* Line 3: CV attachment (only when applied) */}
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
            {cvFilename ? (
              <span
                onClick={() => fileInputRef.current?.click()}
                title="Click to replace CV"
                className="text-[10px] text-green-500 cursor-pointer hover:text-green-400"
              >
                📎 {cvFilename}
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
        {isDemoted(job.company)
          ? <button
              onClick={() => onUndemote(job.company)}
              title={`Remove demotion for "${job.company}"`}
              className="text-[9px] px-1 rounded bg-orange-900/50 text-orange-400 hover:bg-orange-900/80
                         transition-colors duration-100 leading-tight"
            >
              ↑ restore
            </button>
          : <button
              onClick={() => onDemote(job.company)}
              title={`Demote "${job.company}" to P100 for 2 weeks`}
              className="text-[9px] px-1 rounded text-gray-600 hover:text-orange-400 hover:bg-orange-950/40
                         transition-colors duration-100 leading-tight"
            >
              ↓ demote
            </button>
        }
        <button
          onClick={() => onBlacklist(job.company)}
          title={`Blacklist "${job.company}" — hide all their jobs`}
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

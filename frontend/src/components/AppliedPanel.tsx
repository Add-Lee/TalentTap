import type { AppliedEntry } from "../hooks/useApplied";
import { cvDownloadUrl } from "../api/jobs";

interface Props {
  entries:  AppliedEntry[];
  onRemove: (url: string, company: string, title: string) => void;
}

function formatAppliedDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    day:   "2-digit",
    month: "short",
    year:  "numeric",
  });
}

export function AppliedPanel({ entries, onRemove }: Props) {
  if (entries.length === 0) {
    return (
      <div className="text-center text-gray-600 py-20 text-sm">
        No applications tracked yet — click a company name on any job card to mark it as applied.
      </div>
    );
  }

  return (
    <main className="flex-1">
      <div className="flex items-center gap-3 px-4 py-1.5 border-b border-gray-800 bg-[#0f0f0f]">
        <div className="flex-1 text-[10px] text-gray-500 uppercase tracking-wider">Job / Company</div>
        <div className="w-36 text-[10px] text-gray-500 uppercase tracking-wider">CV</div>
        <div className="w-28 text-[10px] text-gray-500 uppercase tracking-wider text-right">Applied on</div>
        <div className="w-8" />
      </div>

      {entries.map(({ url, company, title, appliedAt, cvFilename, cvFileKey }) => (
        <div
          key={url}
          className="flex items-center gap-3 px-4 py-2.5 border-b border-gray-800/60
                     hover:bg-gray-900 transition-colors duration-100"
        >
          <div className="w-1.5 h-1.5 rounded-full bg-green-500 shrink-0" />
          <div className="flex-1 min-w-0">
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-sm text-blue-400 hover:underline hover:text-blue-300 block truncate"
            >
              {title || url}
            </a>
            <span className="text-[11px] text-green-400 font-medium">{company}</span>
          </div>
          <div className="w-36 shrink-0 truncate">
            {cvFilename && cvFileKey ? (
              <a
                href={cvDownloadUrl(cvFileKey)}
                target="_blank"
                rel="noopener noreferrer"
                title={`Download ${cvFilename}`}
                className="text-[10px] text-blue-400 hover:text-blue-300 hover:underline"
              >
                📎 {cvFilename}
              </a>
            ) : (
              <span className="text-[10px] text-gray-600">—</span>
            )}
          </div>
          <div className="w-28 text-right text-[11px] text-gray-500 font-mono shrink-0">
            {formatAppliedDate(appliedAt)}
          </div>
          <button
            onClick={() => onRemove(url, company, title)}
            title="Remove from applied list"
            className="w-8 text-right text-[11px] text-gray-600 hover:text-red-400 transition-colors shrink-0"
          >
            ✕
          </button>
        </div>
      ))}

      <div className="px-4 py-3 text-[11px] text-gray-600 border-t border-gray-800/40">
        {entries.length} {entries.length === 1 ? "application" : "applications"} tracked · stored in PostgreSQL
      </div>
    </main>
  );
}

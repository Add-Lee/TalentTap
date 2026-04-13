import type { Announcement } from "../types/job";

interface Props {
  ann: Announcement;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

const APPROACH_STYLE: Record<string, string> = {
  "playwright":   "bg-blue-900/40  text-blue-300  border border-blue-700",
  "voyager":      "bg-purple-900/40 text-purple-300 border border-purple-700",
  "google":       "bg-amber-900/40 text-amber-300  border border-amber-700",
};

export function AnnouncementRow({ ann }: Props) {
  return (
    <div className="flex items-start gap-3 px-4 py-2.5 border-b border-gray-800/60
                    hover:bg-gray-900 transition-colors duration-100">

      {/* Approach badge */}
      <span className={`shrink-0 mt-0.5 px-1.5 py-0 rounded text-[10px] font-bold leading-5
                        ${APPROACH_STYLE[ann.approach] ?? "bg-gray-800 text-gray-400"}`}>
        {ann.approach}
      </span>

      {/* Main content */}
      <div className="flex-1 min-w-0">

        {/* Line 1: poster name → post link */}
        <div className="flex items-baseline gap-1.5 flex-wrap leading-tight">
          {ann.poster_url ? (
            <a href={ann.poster_url} target="_blank" rel="noopener noreferrer"
               className="text-sm font-medium text-gray-200 hover:text-white hover:underline">
              {ann.poster_name}
            </a>
          ) : (
            <span className="text-sm font-medium text-gray-200">{ann.poster_name}</span>
          )}
          <span className="text-gray-600 text-xs">·</span>
          <a href={ann.post_url} target="_blank" rel="noopener noreferrer"
             className="text-xs text-blue-400 hover:text-blue-300 hover:underline truncate max-w-xs">
            view post ↗
          </a>
        </div>

        {/* Line 2: snippet */}
        {ann.snippet && (
          <p className="text-[11px] text-gray-400 mt-0.5 line-clamp-2">{ann.snippet}</p>
        )}

        {/* Line 3: matched query + date */}
        <div className="flex items-center gap-3 mt-0.5 text-[10px] text-gray-600">
          <span>query: <span className="text-gray-500 italic">{ann.query_used}</span></span>
          <span>{formatDate(ann.found_at)}</span>
        </div>
      </div>
    </div>
  );
}

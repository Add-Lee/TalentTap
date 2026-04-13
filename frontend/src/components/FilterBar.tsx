import { useEffect, useState, useRef } from "react";
import type { JobQuery, Category } from "../api/jobs";
import { fetchCategories, fetchLocations } from "../api/jobs";

interface Props {
  query:    JobQuery;
  onChange: (next: Partial<JobQuery>) => void;
}

const ALL_TAGS = [
  "java", "python", "javascript", "typescript",
  "react", "vue", "angular", "spring", "django", "fastapi", "dotnet",
  "aws", "azure", "kubernetes", "docker",
  "remote", "hybrid", "english", "cobol",
];

const INPUT_CLS = `
  px-2.5 py-1 text-xs rounded border border-gray-700
  bg-gray-900 text-gray-200 placeholder-gray-600
  focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500
`.trim();

const SITES = [
  { value: "linkedin",  label: "LN" },
  { value: "stepstone", label: "StepStone" },
  { value: "indeed",    label: "Indeed" },
];

function MultiSelectDropdown({ selected, onChange: onChangeProp }: {
  selected: string[];
  onChange: (next: string[]) => void;
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  const label = `Site${selected.length ? ` (${selected.length})` : ""}`;

  function toggle(value: string) {
    const next = selected.includes(value)
      ? selected.filter(x => x !== value)
      : [...selected, value];
    onChangeProp(next);
  }

  return (
    <div ref={ref} className="relative">
      <button
        onClick={() => setOpen(o => !o)}
        className={`${INPUT_CLS} flex items-center gap-1.5 cursor-pointer whitespace-nowrap`}
      >
        <span>{label}</span>
        <span className="text-gray-500 text-[10px]">▾</span>
      </button>
      {open && (
        <div className="absolute left-0 top-full mt-1 z-50 bg-[#1a1a1a] border border-gray-700 rounded shadow-lg py-1 min-w-full">
          {SITES.map(({ value, label: sLabel }) => (
            <label
              key={value}
              className="flex items-center gap-2 px-3 py-1.5 text-xs text-gray-200 hover:bg-gray-800 cursor-pointer"
            >
              <input
                type="checkbox"
                checked={selected.includes(value)}
                onChange={() => toggle(value)}
                className="accent-blue-500"
              />
              {sLabel}
            </label>
          ))}
        </div>
      )}
    </div>
  );
}

export function FilterBar({ query, onChange }: Props) {
  const [categories,     setCategories]     = useState<Category[]>([]);
  const [locationSuggs,  setLocationSuggs]  = useState<string[]>([]);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    fetchCategories().then(setCategories).catch(() => {});
  }, []);

  function handleLocationInput(value: string) {
    onChange({ location: value || undefined, offset: 0 });
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      fetchLocations(value).then(setLocationSuggs).catch(() => {});
    }, 250);
  }

  const hasFilters = query.search || (query.site && query.site.length > 0) || query.max_tier != null
    || query.tag || query.fraud_only || query.hide_promoted || query.hide_german
    || query.hide_german_desc || query.category || query.date_from || query.date_to || query.location
    || query.sort_by;

  return (
    <div className="flex flex-wrap items-center gap-2 px-4 py-2 bg-[#111111] border-b border-gray-800 sticky top-0 z-10">

      <input
        type="search"
        placeholder="Search title or company…"
        value={query.search ?? ""}
        onChange={e => onChange({ search: e.target.value || undefined, offset: 0 })}
        className={`${INPUT_CLS} flex-1 min-w-40`}
      />

      <input
        type="search"
        list="location-suggestions"
        placeholder="City or region…"
        value={query.location ?? ""}
        onChange={e => handleLocationInput(e.target.value)}
        className={`${INPUT_CLS} w-36`}
      />
      <datalist id="location-suggestions">
        {locationSuggs.map(loc => <option key={loc} value={loc} />)}
      </datalist>

      <select
        value={query.category ?? ""}
        onChange={e => onChange({ category: e.target.value || undefined, offset: 0 })}
        className={INPUT_CLS}
      >
        <option value="">All categories</option>
        {categories.map(c => (
          <option key={c.name} value={c.name}>{c.name}</option>
        ))}
      </select>

      <MultiSelectDropdown
        selected={query.site ?? []}
        onChange={next => onChange({ site: next.length ? next : undefined, offset: 0 })}
      />

      <select
        value={query.max_tier ?? ""}
        onChange={e => onChange({ max_tier: e.target.value ? Number(e.target.value) : undefined, offset: 0 })}
        className={INPUT_CLS}
      >
        <option value="">Any priority</option>
        <option value="1">P1 only</option>
        <option value="50">≤ P50</option>
        <option value="100">≤ P100</option>
      </select>

      <select
        value={query.sort_by ?? ""}
        onChange={e => onChange({ sort_by: e.target.value || undefined, offset: 0 })}
        className={INPUT_CLS}
        title="Sort order"
      >
        <option value="">Sort: Priority</option>
        <option value="date_desc">Sort: Newest first</option>
        <option value="date_asc">Sort: Oldest first</option>
        <option value="posted_desc">Sort: Posted ↓</option>
        <option value="posted_asc">Sort: Posted ↑</option>
      </select>

      <select
        value={query.tag ?? ""}
        onChange={e => onChange({ tag: e.target.value || undefined, offset: 0 })}
        className={INPUT_CLS}
      >
        <option value="">All tags</option>
        {ALL_TAGS.map(t => <option key={t} value={t}>{t}</option>)}
      </select>

      <input
        type="date"
        value={query.date_from ?? ""}
        onChange={e => onChange({ date_from: e.target.value || undefined, offset: 0 })}
        title="Show jobs found on or after this date"
        className={INPUT_CLS}
      />
      <span className="text-gray-600 text-xs">→</span>
      <input
        type="date"
        value={query.date_to ?? ""}
        onChange={e => onChange({ date_to: e.target.value || undefined, offset: 0 })}
        title="Show jobs found on or before this date"
        className={INPUT_CLS}
      />

      <button
        onClick={() => onChange({ fraud_only: !query.fraud_only, offset: 0 })}
        title="Show only jobs flagged as potentially fraudulent"
        className={`px-2.5 py-1 text-xs rounded border transition-colors ${
          query.fraud_only
            ? "bg-red-900/60 border-red-700 text-red-400"
            : "border-gray-700 text-gray-500 hover:text-gray-200 hover:bg-gray-800"
        }`}
      >
        Fraud only
      </button>

      <button
        onClick={() => onChange({ hide_promoted: !query.hide_promoted, offset: 0 })}
        title="Hide promoted/sponsored jobs"
        className={`px-2.5 py-1 text-xs rounded border transition-colors ${
          query.hide_promoted
            ? "bg-yellow-900/60 border-yellow-700 text-yellow-400"
            : "border-gray-700 text-gray-500 hover:text-gray-200 hover:bg-gray-800"
        }`}
      >
        Hide promoted
      </button>

      <button
        onClick={() => onChange({ hide_german: !query.hide_german, offset: 0 })}
        title="Hide jobs requiring German language proficiency"
        className={`px-2.5 py-1 text-xs rounded border transition-colors ${
          query.hide_german
            ? "bg-blue-900/60 border-blue-700 text-blue-400"
            : "border-gray-700 text-gray-500 hover:text-gray-200 hover:bg-gray-800"
        }`}
      >
        Hide German req
      </button>

      <button
        onClick={() => onChange({ hide_german_desc: !query.hide_german_desc, offset: 0 })}
        title="Hide jobs whose description is written in German"
        className={`px-2.5 py-1 text-xs rounded border transition-colors ${
          query.hide_german_desc
            ? "bg-blue-900/60 border-blue-700 text-blue-400"
            : "border-gray-700 text-gray-500 hover:text-gray-200 hover:bg-gray-800"
        }`}
      >
        Hide German jobs
      </button>

      {hasFilters && (
        <button
          onClick={() => onChange({
            search: undefined, site: undefined, max_tier: undefined, tag: undefined,
            fraud_only: false, hide_promoted: false, hide_german: false, hide_german_desc: false,
            category: undefined, date_from: undefined, date_to: undefined,
            location: undefined, sort_by: undefined, offset: 0,
          })}
          className="px-2.5 py-1 text-xs text-gray-500 hover:text-gray-200 hover:bg-gray-800 rounded transition-colors"
        >
          ✕ Clear
        </button>
      )}
    </div>
  );
}

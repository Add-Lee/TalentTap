import { useState, useEffect } from "react";
import { getScraperConfig, updateScraperConfig } from "../api/scraper";
import type { ScraperConfig } from "../api/scraper";

const ALL_SITES = [
  { value: "linkedin",  label: "LN"        },
  { value: "stepstone", label: "StepStone" },
  { value: "indeed",    label: "Indeed"    },
];

const INPUT_CLS = `
  w-full px-2.5 py-1 text-xs rounded border border-gray-700
  bg-gray-900 text-gray-200
  focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500
`.trim();

export function ScraperConfig({ onClose }: { onClose: () => void }) {
  const [cfg,     setCfg]     = useState<ScraperConfig | null>(null);
  const [saving,  setSaving]  = useState(false);
  const [saved,   setSaved]   = useState(false);
  const [error,   setError]   = useState<string | null>(null);

  useEffect(() => {
    getScraperConfig().then(setCfg).catch(e => setError(String(e)));
  }, []);

  async function handleSave() {
    if (!cfg) return;
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      const updated = await updateScraperConfig(cfg);
      setCfg(updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (e) {
      setError(String(e));
    } finally {
      setSaving(false);
    }
  }

  function toggleSite(site: string) {
    if (!cfg) return;
    const sites = cfg.sites.includes(site)
      ? cfg.sites.filter(s => s !== site)
      : [...cfg.sites, site];
    setCfg({ ...cfg, sites });
  }

  return (
    <div className="px-4 py-3 bg-[#111111] border-b border-gray-800 flex flex-wrap items-end gap-6">

      {/* Sites */}
      <div>
        <div className="text-[10px] text-gray-500 uppercase tracking-wider mb-1.5">Sites to scrape</div>
        <div className="flex gap-3">
          {ALL_SITES.map(({ value, label }) => (
            <label key={value} className="flex items-center gap-1.5 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={cfg?.sites.includes(value) ?? false}
                onChange={() => toggleSite(value)}
                className="accent-blue-500 w-3 h-3"
              />
              <span className="text-xs text-gray-300">{label}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Hours old */}
      <div>
        <label className="text-[10px] text-gray-500 uppercase tracking-wider block mb-1.5">
          Max job age (hours)
        </label>
        <input
          type="number"
          min={1}
          max={720}
          value={cfg?.hours_old ?? ""}
          onChange={e => cfg && setCfg({ ...cfg, hours_old: Number(e.target.value) })}
          className={`${INPUT_CLS} w-24`}
        />
      </div>

      {/* Results per category */}
      <div>
        <label className="text-[10px] text-gray-500 uppercase tracking-wider block mb-1.5">
          Results per category
        </label>
        <input
          type="number"
          min={5}
          max={200}
          value={cfg?.results_per_category ?? ""}
          onChange={e => cfg && setCfg({ ...cfg, results_per_category: Number(e.target.value) })}
          className={`${INPUT_CLS} w-24`}
        />
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2 ml-auto">
        {error && <span className="text-[10px] text-red-400">{error}</span>}
        {saved && <span className="text-[10px] text-green-400">✓ Saved</span>}
        <button
          onClick={handleSave}
          disabled={saving || !cfg}
          className="px-3 py-1 text-xs rounded border border-blue-700 text-blue-400
                     hover:bg-blue-900/30 disabled:opacity-40 transition-colors"
        >
          {saving ? "Saving…" : "Save"}
        </button>
        <button
          onClick={onClose}
          className="px-2.5 py-1 text-xs rounded border border-gray-700 text-gray-500
                     hover:text-gray-200 hover:bg-gray-800 transition-colors"
        >
          ✕
        </button>
      </div>
    </div>
  );
}

import { useState, useCallback, useEffect } from "react";
import { fetchBlacklist, addToBlacklist, removeFromBlacklist } from "../api/jobs";
import type { BlacklistedCompany } from "../api/jobs";

export function useBlacklist() {
  const [blacklist, setBlacklist] = useState<Map<string, BlacklistedCompany>>(new Map());

  useEffect(() => {
    fetchBlacklist()
      .then(rows => setBlacklist(new Map(rows.map(r => [r.company, r]))))
      .catch(() => {});
  }, []);

  const isBlacklisted = useCallback(
    (company: string) => blacklist.has(company),
    [blacklist]
  );

  const blacklistCompany = useCallback((company: string) => {
    const entry: BlacklistedCompany = { company, reason: null, added_at: new Date().toISOString() };
    setBlacklist(prev => new Map(prev).set(company, entry));
    addToBlacklist(company).catch(() => {});
  }, []);

  const unblacklistCompany = useCallback((company: string) => {
    setBlacklist(prev => {
      const next = new Map(prev);
      next.delete(company);
      return next;
    });
    removeFromBlacklist(company).catch(() => {});
  }, []);

  const blacklistList = Array.from(blacklist.values())
    .sort((a, b) => b.added_at.localeCompare(a.added_at));

  return { isBlacklisted, blacklistCompany, unblacklistCompany, blacklistList, blacklistCount: blacklistList.length };
}

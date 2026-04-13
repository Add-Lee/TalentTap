import { useState, useCallback, useEffect } from "react";
import { fetchDemoted, demoteCompany, undemoteCompany } from "../api/jobs";
import type { DemotedCompany } from "../api/jobs";

export function useDemoted() {
  const [demoted, setDemoted] = useState<Map<string, DemotedCompany>>(new Map());

  useEffect(() => {
    fetchDemoted()
      .then(rows => setDemoted(new Map(rows.map(r => [r.company, r]))))
      .catch(() => {});
  }, []);

  const isDemoted = useCallback(
    (company: string) => demoted.has(company),
    [demoted]
  );

  const demote = useCallback((company: string, days = 14) => {
    const expires = new Date(Date.now() + days * 86400_000).toISOString();
    const entry: DemotedCompany = { company, expires_at: expires, added_at: new Date().toISOString() };
    setDemoted(prev => new Map(prev).set(company, entry));
    demoteCompany(company, days).catch(() => {});
  }, []);

  const undemote = useCallback((company: string) => {
    setDemoted(prev => {
      const next = new Map(prev);
      next.delete(company);
      return next;
    });
    undemoteCompany(company).catch(() => {});
  }, []);

  const demotedList = Array.from(demoted.values())
    .sort((a, b) => b.added_at.localeCompare(a.added_at));

  return { isDemoted, demote, undemote, demotedList };
}

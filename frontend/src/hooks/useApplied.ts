import { useState, useCallback, useEffect } from "react";
import { fetchAppliedJobs, addAppliedJob, removeAppliedJob, uploadCv } from "../api/jobs";

export interface AppliedEntry {
  url:         string;
  company:     string;
  title:       string;
  cvFilename:  string | null;
  cvFileKey:   string | null;
  appliedAt:   string;
}

type AppliedMap = Map<string, AppliedEntry>;

export function useApplied() {
  const [applied, setApplied] = useState<AppliedMap>(new Map());

  useEffect(() => {
    fetchAppliedJobs()
      .then(rows => setApplied(new Map(rows.map(r => [r.url, {
        url:        r.url,
        company:    r.company,
        title:      r.title,
        cvFilename: r.cv_filename ?? null,
        cvFileKey:  r.cv_file_key ?? null,
        appliedAt:  r.applied_at,
      }]))))
      .catch(() => {});
  }, []);

  const isJobApplied = useCallback(
    (url: string) => applied.has(url),
    [applied]
  );

  const isApplied = useCallback(
    (company: string) => {
      for (const entry of applied.values()) {
        if (entry.company === company) return true;
      }
      return false;
    },
    [applied]
  );

  const toggleApplied = useCallback((url: string, company: string, title: string) => {
    setApplied(prev => {
      const next = new Map(prev);
      if (next.has(url)) {
        next.delete(url);
        removeAppliedJob(url).catch(() => {});
      } else {
        next.set(url, { url, company, title, cvFilename: null, cvFileKey: null, appliedAt: new Date().toISOString() });
        addAppliedJob(url, company, title).catch(() => {});
      }
      return next;
    });
  }, []);

  const attachCv = useCallback(async (url: string, file: File) => {
    const result = await uploadCv(url, file);
    setApplied(prev => {
      const next  = new Map(prev);
      const entry = next.get(url);
      if (entry) next.set(url, { ...entry, cvFilename: result.cv_filename, cvFileKey: result.cv_file_key });
      return next;
    });
  }, []);

  const appliedList: AppliedEntry[] = Array.from(applied.values())
    .sort((a, b) => b.appliedAt.localeCompare(a.appliedAt));

  return { isApplied, isJobApplied, toggleApplied, attachCv, appliedList, appliedCount: appliedList.length };
}

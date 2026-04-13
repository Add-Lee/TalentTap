import { useState, useEffect } from "react";
import { fetchJobs, type JobQuery } from "../api/jobs";
import type { Job } from "../types/job";

export function useJobs(query: JobQuery): {
  jobs:    Job[];
  total:   number;
  loading: boolean;
  error:   string | null;
} {
  const [jobs,    setJobs]    = useState<Job[]>([]);
  const [total,   setTotal]   = useState(0);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    setLoading(true);
    setError(null);

    fetchJobs(query)
      .then(data => {
        if (cancelled) return;
        setJobs(data.jobs);
        setTotal(data.total);
      })
      .catch(err => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : String(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => { cancelled = true; };
  }, [JSON.stringify(query)]); // eslint-disable-line react-hooks/exhaustive-deps

  return { jobs, total, loading, error };
}

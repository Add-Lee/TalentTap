import { useState, useEffect } from "react";
import { fetchAnnouncements, type AnnouncementQuery } from "../api/jobs";
import type { Announcement } from "../types/job";

export function useAnnouncements(query: AnnouncementQuery): {
  announcements: Announcement[];
  total:         number;
  loading:       boolean;
  error:         string | null;
} {
  const [announcements, setAnnouncements] = useState<Announcement[]>([]);
  const [total,         setTotal]         = useState(0);
  const [loading,       setLoading]       = useState(false);
  const [error,         setError]         = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    fetchAnnouncements(query)
      .then(data => {
        if (cancelled) return;
        setAnnouncements(data.announcements);
        setTotal(data.total);
      })
      .catch(err => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : String(err));
      })
      .finally(() => { if (!cancelled) setLoading(false); });

    return () => { cancelled = true; };
  }, [JSON.stringify(query)]); // eslint-disable-line react-hooks/exhaustive-deps

  return { announcements, total, loading, error };
}

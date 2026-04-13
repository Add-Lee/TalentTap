interface Props {
  total:   number;
  loading: boolean;
}

export function StatsBanner({ total, loading }: Props) {
  if (loading) {
    return <span className="text-xs text-gray-500 animate-pulse">Loading…</span>;
  }
  return (
    <span className="text-xs text-gray-500">
      <span className="font-semibold text-gray-300">{total.toLocaleString()}</span> jobs
    </span>
  );
}

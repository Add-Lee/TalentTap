interface Props {
  tag: string;
}

const TAG_COLORS: Record<string, string> = {
  java:       "bg-orange-900/40 text-orange-300",
  python:     "bg-blue-900/40   text-blue-300",
  javascript: "bg-yellow-900/40 text-yellow-300",
  typescript: "bg-blue-900/40   text-blue-300",
  react:      "bg-cyan-900/40   text-cyan-300",
  vue:        "bg-green-900/40  text-green-300",
  angular:    "bg-red-900/40    text-red-300",
  spring:     "bg-green-900/40  text-green-400",
  django:     "bg-emerald-900/40 text-emerald-300",
  fastapi:    "bg-teal-900/40   text-teal-300",
  dotnet:     "bg-purple-900/40 text-purple-300",
  aws:        "bg-amber-900/40  text-amber-300",
  azure:      "bg-sky-900/40    text-sky-300",
  kubernetes: "bg-indigo-900/40 text-indigo-300",
  docker:     "bg-blue-900/40   text-blue-400",
  remote:     "bg-violet-900/40 text-violet-300",
  hybrid:     "bg-fuchsia-900/40 text-fuchsia-300",
  english:    "bg-gray-800      text-gray-400",
  cobol:      "bg-stone-800     text-stone-400",
  reposted:   "bg-amber-900/50  text-amber-400",
  german:     "bg-red-900/50    text-red-400",
  promoted:   "bg-yellow-900/50 text-yellow-400",
  ad:           "bg-rose-600/80   text-white font-bold tracking-wide",
  "no-reviews": "bg-orange-500/80 text-white font-bold tracking-wide",
};

export function TagBadge({ tag }: Props) {
  const colorClass = TAG_COLORS[tag] ?? "bg-gray-800 text-gray-400";
  return (
    <span className={`inline-block px-1.5 py-0 rounded text-[10px] font-medium leading-5 ${colorClass}`}>
      {tag}
    </span>
  );
}

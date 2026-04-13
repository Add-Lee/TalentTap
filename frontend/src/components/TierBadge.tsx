interface Props {
  tier: number;
}

function tierStyle(tier: number): string {
  if (tier <= 10) return "bg-green-900/40  text-green-400  border border-green-700";
  if (tier <= 60) return "bg-yellow-900/40 text-yellow-400 border border-yellow-700";
  return                 "bg-red-900/40    text-red-400    border border-red-700";
}

export function TierBadge({ tier }: Props) {
  return (
    <span className={`inline-block px-1.5 py-0 rounded text-[11px] font-bold leading-5 ${tierStyle(tier)}`}>
      P{tier}
    </span>
  );
}

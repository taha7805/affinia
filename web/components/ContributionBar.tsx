const SIGNAL_META: Record<string, { label: string; color: string }> = {
  semantic: { label: "Semantic", color: "#6366f1" },
  category: { label: "Category", color: "#d946ef" },
  quality: { label: "Quality", color: "#10b981" },
  popularity: { label: "Popularity", color: "#f59e0b" },
  Collaborative: { label: "Collaborative", color: "#3b82f6" },
};

export function ContributionBar({
  contributions,
}: {
  contributions: Record<string, number>;
}) {
  const entries = Object.entries(contributions).filter(([, v]) => v > 0);
  if (entries.length === 0) return null;

  return (
    <div>
      <div className="flex h-2 overflow-hidden rounded-full bg-white/5">
        {entries.map(([key, val]) => (
          <div
            key={key}
            style={{
              width: `${val}%`,
              background: SIGNAL_META[key]?.color ?? "#64748b",
            }}
            title={`${SIGNAL_META[key]?.label ?? key}: ${val}%`}
          />
        ))}
      </div>
      <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1">
        {entries.map(([key, val]) => (
          <span key={key} className="flex items-center gap-1.5 text-[11px] text-white/55">
            <span
              className="h-2 w-2 rounded-full"
              style={{ background: SIGNAL_META[key]?.color ?? "#64748b" }}
            />
            {SIGNAL_META[key]?.label ?? key} {val}%
          </span>
        ))}
      </div>
    </div>
  );
}

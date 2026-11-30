import { Badge, Card } from "./ui";

export default function ProfileCompletion({ completion, compact = false }) {
  if (!completion) return null;

  const pct = Math.min(100, Math.max(0, Math.round(completion.percentage || 0)));
  const connected = completion.connected || [];
  const missing = completion.missing || [];
  const total = connected.length + missing.length;

  return (
    <Card
      variant={compact ? "tinted" : "default"}
      title={compact ? null : "Technical profile completion"}
      className={compact ? "p-4 sm:p-5" : ""}
    >
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="relative w-14 h-14 shrink-0">
            <svg className="w-14 h-14 -rotate-90" viewBox="0 0 36 36" aria-hidden="true">
              <circle cx="18" cy="18" r="15.5" fill="none" stroke="#E7DFD3" strokeWidth="3" />
              <circle
                cx="18"
                cy="18"
                r="15.5"
                fill="none"
                stroke="#1B4332"
                strokeWidth="3"
                strokeDasharray={`${pct} ${100 - pct}`}
                strokeLinecap="round"
                className="transition-all duration-700"
              />
            </svg>
            <span className="absolute inset-0 flex items-center justify-center text-xs font-bold font-mono tabular-nums text-[#1B4332]">
              {pct}%
            </span>
          </div>
          <div>
            <p className="text-sm font-semibold text-stone-900">
              <span className="font-mono tabular-nums">{connected.length}</span> of{" "}
              <span className="font-mono tabular-nums">{total}</span> platforms connected
            </p>
            <p className="text-xs text-stone-500 mt-0.5">
              Connect handles and click Sync to refresh verified radar metrics.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {connected.map((p) => (
            <Badge key={p} variant="verified" dot size="sm">
              {p}
            </Badge>
          ))}
          {missing.map((p) => (
            <Badge key={p} variant="neutral" size="sm">
              {p}
            </Badge>
          ))}
        </div>
      </div>
    </Card>
  );
}

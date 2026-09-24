import { Card } from "./Placement";

/**
 * ProfileCompletion — shows connected platforms and missing ones.
 */
export default function ProfileCompletion({ completion }) {
  if (!completion) return null;

  return (
    <Card title="Technical profile completion">
      <div className="flex items-center gap-4 mb-4">
        <div className="relative w-16 h-16">
          <svg className="w-16 h-16 -rotate-90" viewBox="0 0 36 36">
            <circle cx="18" cy="18" r="16" fill="none" stroke="#e7e5e4" strokeWidth="2.5" />
            <circle
              cx="18" cy="18" r="16" fill="none"
              stroke="#10b981" strokeWidth="2.5"
              strokeDasharray={`${completion.percentage} ${100 - completion.percentage}`}
              strokeLinecap="round"
              className="transition-all duration-700"
            />
          </svg>
          <span className="absolute inset-0 flex items-center justify-center text-sm font-extrabold">
            {completion.percentage}%
          </span>
        </div>
        <div>
          <p className="text-sm font-bold">{completion.connected.length} of {completion.connected.length + completion.missing.length} platforms connected</p>
        </div>
      </div>

      {completion.connected.length > 0 && (
        <div className="mb-3">
          <p className="text-xs font-bold uppercase tracking-wider text-stone-400 mb-1">Connected</p>
          <div className="flex flex-wrap gap-2">
            {completion.connected.map(p => (
              <span key={p} className="px-3 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-xs font-bold">
                ✓ {p}
              </span>
            ))}
          </div>
        </div>
      )}

      {completion.missing.length > 0 && (
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-stone-400 mb-1">Missing</p>
          <div className="flex flex-wrap gap-2">
            {completion.missing.map(p => (
              <span key={p} className="px-3 py-1.5 rounded-full bg-stone-100 text-stone-500 text-xs font-bold">
                ○ {p}
              </span>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
}

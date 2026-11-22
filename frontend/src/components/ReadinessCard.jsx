import { motion } from "framer-motion";

/**
 * ReadinessCard — displays a readiness score with label, status, and breakdown link.
 * score can be null (not available), a number 0-100, or "N/A".
 */
export default function ReadinessCard({
  label,
  score,
  confidence,
  status,
  evidenceCoverage,
  evidence_coverage,
  detail,
  onViewBreakdown,
  actionText,
  className = "",
}) {
  const cov = evidenceCoverage ?? evidence_coverage;
  const displayScore = score != null ? Math.round(score) : null;
  const isPartial = status === "PARTIAL";
  const isUnavailable = status === "UNAVAILABLE" || (displayScore == null && !isPartial);

  const colorKey = displayScore == null ? "stone" :
    displayScore >= 70 ? "emerald" :
    displayScore >= 40 ? "amber" : "rose";

  const colorClasses = {
    emerald: "text-emerald-600",
    amber: "text-amber-600",
    rose: "text-rose-600",
    stone: "text-stone-600",
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className={`bg-white rounded-[28px] p-6 border border-stone-200 shadow-sm flex flex-col justify-between h-full ${className}`}
    >
      <div>
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs uppercase tracking-wider font-bold text-stone-500">{label}</p>
          {status === "MODEL" ? (
            <span className="px-2 py-0.5 rounded-full bg-indigo-50 text-[9px] font-extrabold uppercase tracking-wider text-indigo-700 border border-indigo-200/80">
              Institutional Model
            </span>
          ) : status === "DEMO_MODEL" ? (
            <span className="px-2 py-0.5 rounded-full bg-indigo-50 text-[9px] font-extrabold uppercase tracking-wider text-indigo-700 border border-indigo-200/80">
              Calibrated AI Model
            </span>
          ) : isPartial ? (
            <span className="px-2 py-0.5 rounded-full bg-amber-50 text-[9px] font-extrabold uppercase tracking-wider text-amber-700 border border-amber-200/80">
              Partial Evidence
            </span>
          ) : status === "HEURISTIC" ? (
            <span className="px-2 py-0.5 rounded-full bg-stone-100 text-[9px] font-bold uppercase tracking-wider text-stone-500">
              Readiness Indicator
            </span>
          ) : isUnavailable ? (
            <span className="px-2 py-0.5 rounded-full bg-stone-100 text-[9px] font-bold uppercase tracking-wider text-stone-400">
              No Evidence
            </span>
          ) : null}
        </div>

        <div className="mt-3">
          {displayScore != null ? (
            <div className="flex items-end gap-2">
              <span className={`text-4xl font-extrabold font-mono ${colorClasses[colorKey]}`}>
                {displayScore}
              </span>
              <span className="text-stone-400 text-sm font-bold mb-1">/ 100</span>
              {isPartial && (
                <span className="text-[10px] font-bold text-amber-600 mb-1.5 uppercase tracking-wider bg-amber-50 px-1.5 py-0.5 rounded">
                  Partial
                </span>
              )}
            </div>
          ) : (
            <p className="text-base font-bold text-stone-400 mt-1">Not available yet</p>
          )}
        </div>

        {/* Evidence coverage metric */}
        {cov != null && (
          <div className="mt-3 pt-2.5 border-t border-stone-100">
            <div className="flex items-center justify-between text-[10px] font-bold text-stone-500 mb-1">
              <span className="uppercase tracking-wider">Evidence coverage</span>
              <span className="font-mono text-stone-800">{Math.round(cov)}%</span>
            </div>
            <div className="w-full bg-stone-100 h-1.5 rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-500 ${
                  cov >= 60 ? "bg-emerald-500" : cov >= 30 ? "bg-amber-500" : "bg-rose-400"
                }`}
                style={{ width: `${Math.min(100, Math.max(4, cov))}%` }}
              />
            </div>
          </div>
        )}

        {confidence && (
          <p className="text-[10px] uppercase tracking-wider font-bold text-stone-400 mt-2">
            Confidence: <span className={confidence === "HIGH" ? "text-emerald-700" : confidence === "MEDIUM" ? "text-amber-700" : "text-stone-500"}>{confidence}</span>
          </p>
        )}

        {detail && <p className="text-xs text-stone-500 mt-2 leading-relaxed">{detail}</p>}
      </div>

      {onViewBreakdown && displayScore != null && (
        <button
          onClick={onViewBreakdown}
          className="mt-3 text-xs font-bold text-emerald-700 hover:text-emerald-900 transition-colors text-left"
        >
          {actionText || (status === "MODEL" || status === "DEMO_MODEL" ? "Why this estimate? →" : "View breakdown →")}
        </button>
      )}
    </motion.div>
  );
}

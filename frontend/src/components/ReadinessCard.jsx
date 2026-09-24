import { motion } from "framer-motion";

/**
 * ReadinessCard — displays a readiness score with label, status, and breakdown link.
 * score can be null (not available), a number 0-100, or "N/A".
 */
export default function ReadinessCard({ label, score, confidence, status, detail, onViewBreakdown, className = "" }) {
  const displayScore = score != null ? Math.round(score) : null;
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
        <p className="text-xs uppercase tracking-wider font-bold text-stone-500">{label}</p>
        {status === "HEURISTIC" ? (
          <span className="inline-block mt-1 px-2 py-0.5 rounded-full bg-stone-100 text-[9px] font-bold uppercase tracking-wider text-stone-500">
            Readiness Indicator
          </span>
        ) : (
          <div className="h-5 mt-1" />
        )}
        <div className="mt-3">
          {displayScore != null ? (
            <div className="flex items-end gap-2">
              <span className={`text-4xl font-extrabold font-mono ${colorClasses[colorKey]}`}>
                {displayScore}
              </span>
              <span className="text-stone-400 text-sm font-bold mb-1">/ 100</span>
            </div>
          ) : (
            <p className="text-base font-bold text-stone-400 mt-1">Not available yet</p>
          )}
        </div>
        {confidence && (
          <p className="text-[10px] uppercase tracking-wider font-bold text-stone-400 mt-2">
            Confidence: {confidence}
          </p>
        )}
        {detail && <p className="text-xs text-stone-500 mt-2 leading-relaxed">{detail}</p>}
      </div>
      {onViewBreakdown && displayScore != null && (
        <button
          onClick={onViewBreakdown}
          className="mt-3 text-xs font-bold text-emerald-700 hover:text-emerald-900 transition-colors text-left"
        >
          View breakdown →
        </button>
      )}
    </motion.div>
  );
}

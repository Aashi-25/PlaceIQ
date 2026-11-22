import { motion } from "framer-motion";

export default function InterviewReadinessModal({ readiness, onClose }) {
  if (!readiness) return null;

  const {
    score = 0,
    band = "MODERATE",
    band_message = "",
    coverage_pct = 0,
    layer_breakdown = {},
    factor_contributions = [],
    gaps = [],
    recommendations = [],
    interpretation = "",
    disclaimer = "",
  } = readiness;

  const bandColors = {
    STRONG: { bg: "bg-emerald-50", border: "border-emerald-200", text: "text-emerald-800", badge: "bg-emerald-100 text-emerald-800 border-emerald-300" },
    HIGH: { bg: "bg-teal-50", border: "border-teal-200", text: "text-teal-800", badge: "bg-teal-100 text-teal-800 border-teal-300" },
    MODERATE: { bg: "bg-amber-50", border: "border-amber-200", text: "text-amber-800", badge: "bg-amber-100 text-amber-800 border-amber-300" },
    LOW: { bg: "bg-rose-50", border: "border-rose-200", text: "text-rose-800", badge: "bg-rose-100 text-rose-800 border-rose-300" },
  };

  const currentTheme = bandColors[band] || bandColors.MODERATE;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      className="bg-white rounded-[28px] p-6 sm:p-8 border border-stone-200/80 shadow-xl space-y-6 max-w-4xl mx-auto"
    >
      {/* Header bar */}
      <div className="flex flex-wrap items-start justify-between gap-4 pb-4 border-b border-stone-100">
        <div>
          <div className="flex items-center gap-2 mb-1.5 flex-wrap">
            <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-[10px] font-extrabold uppercase tracking-wider text-emerald-700 border border-emerald-200">
              Gate 3 Evaluation
            </span>
            <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider border ${currentTheme.badge}`}>
              {band} BAND
            </span>
            <span className="text-xs text-stone-400">
              Coverage: {coverage_pct}%
            </span>
          </div>
          <h3 className="text-xl sm:text-2xl font-extrabold text-stone-900 tracking-tight">
            Technical Interview Readiness Index
          </h3>
          <p className="text-xs text-stone-500 mt-1 max-w-2xl leading-relaxed">
            Multidimensional evaluation measuring practical evidence, depth of CS fundamentals, and engineering activity.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="text-right">
            <div className="text-3xl font-black text-stone-900 leading-none">
              {score}
              <span className="text-sm text-stone-400 font-medium">/100</span>
            </div>
            <p className="text-[10px] text-stone-400 font-semibold uppercase tracking-wider mt-0.5">Readiness Index</p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="w-8 h-8 rounded-full border border-stone-200 flex items-center justify-center text-stone-400 hover:text-stone-700 hover:bg-stone-100 transition-colors"
              title="Close view"
            >
              ✕
            </button>
          )}
        </div>
      </div>

      {/* Summary Interpretation Callout */}
      <div className={`p-4 rounded-2xl border ${currentTheme.bg} ${currentTheme.border}`}>
        <p className={`text-xs font-semibold leading-relaxed ${currentTheme.text}`}>
          <span className="font-extrabold uppercase tracking-wider mr-1.5">Assessment:</span>
          {interpretation || band_message}
        </p>
      </div>

      {/* 3 Core Weighted Layers */}
      <div className="space-y-3">
        <h4 className="text-xs font-extrabold uppercase tracking-widest text-stone-500">
          Architectural Layer Composition
        </h4>
        <div className="grid md:grid-cols-3 gap-4">
          {Object.entries(layer_breakdown).map(([key, layer]) => (
            <div
              key={key}
              className="p-4 rounded-2xl bg-stone-50/80 border border-stone-200/60 flex flex-col justify-between space-y-3"
            >
              <div>
                <div className="flex items-center justify-between text-xs font-bold text-stone-800">
                  <span>{layer.label}</span>
                  <span className="text-stone-500 text-[11px]">{layer.weight_pct}% weight</span>
                </div>
                <div className="mt-2 flex items-baseline gap-1.5">
                  <span className="text-2xl font-black text-stone-900">{layer.raw_score}</span>
                  <span className="text-[11px] text-stone-400">raw score</span>
                </div>
                <div className="w-full bg-stone-200/70 h-2 rounded-full overflow-hidden mt-1.5">
                  <div
                    className="bg-emerald-600 h-full rounded-full transition-all duration-500"
                    style={{ width: `${Math.min(100, Math.max(0, layer.raw_score))}%` }}
                  />
                </div>
              </div>

              <div className="text-[10px] text-stone-500 space-y-1 border-t border-stone-200/50 pt-2">
                {Object.entries(layer.factors || {}).slice(0, 3).map(([factorName, fScore]) => (
                  <div key={factorName} className="flex justify-between items-center">
                    <span className="truncate pr-1 text-stone-600">{factorName.replace(/_/g, " ")}</span>
                    <span className="font-bold text-stone-700">{fScore}</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Factor Attribution (SHAP-style Delta from Neutral Baseline 50) */}
      {factor_contributions.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-extrabold uppercase tracking-widest text-stone-500">
              Factor Influence on Readiness Score
            </h4>
            <span className="text-[10px] text-stone-400 font-medium">Relative to neutral baseline (50)</span>
          </div>

          <div className="grid sm:grid-cols-2 gap-2.5">
            {factor_contributions.map((fc) => {
              const isPositive = fc.contribution >= 0;
              return (
                <div
                  key={fc.factor}
                  className="flex items-center justify-between p-2.5 rounded-xl border border-stone-100 bg-stone-50/50 text-xs"
                >
                  <div className="truncate pr-2">
                    <span className="font-bold text-stone-800">{fc.label}</span>
                    <span className="text-stone-400 text-[10px] ml-1.5">({fc.score}/100)</span>
                  </div>
                  <span
                    className={`font-black text-xs shrink-0 px-2 py-0.5 rounded-md ${
                      isPositive
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-rose-100 text-rose-800"
                    }`}
                  >
                    {isPositive ? `+${fc.contribution}` : fc.contribution}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Targeted Recommendations Roadmap */}
      {recommendations.length > 0 && (
        <div className="space-y-3">
          <h4 className="text-xs font-extrabold uppercase tracking-widest text-stone-500">
            Actionable Improvement Plan
          </h4>
          <div className="grid sm:grid-cols-2 gap-3">
            {recommendations.map((rec, idx) => (
              <div
                key={idx}
                className="p-3.5 rounded-2xl border border-stone-200/80 bg-white hover:border-emerald-300 transition-colors shadow-2xs space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold text-stone-900">{rec.action}</span>
                  <span className="text-[10px] font-bold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded-full">
                    {rec.timeline}
                  </span>
                </div>
                <p className="text-[11px] text-stone-600 leading-snug">{rec.detail}</p>
                {rec.resource && (
                  <p className="text-[10px] text-stone-400 font-medium">
                    Recommended: <span className="text-stone-600 font-semibold">{rec.resource}</span>
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Disclaimer */}
      {disclaimer && (
        <div className="pt-3 border-t border-stone-100 text-[11px] text-stone-400 italic leading-relaxed">
          💡 <span className="font-semibold text-stone-500">Methodology Note:</span> {disclaimer}
        </div>
      )}
    </motion.div>
  );
}

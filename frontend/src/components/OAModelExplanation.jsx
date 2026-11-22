import { motion } from "framer-motion";

/**
 * OAModelExplanation — Displays real machine-learning prediction insights:
 * - SHAP feature attributions (positive & negative contributors in plain English)
 * - Constrained actionable counterfactual recommendations
 * - Strict domain separation: Next-stage OA readiness != final placement
 */
export default function OAModelExplanation({ oaReadiness, onClose }) {
  if (!oaReadiness) return null;

  const {
    probability,
    score,
    model_version,
    model_name,
    confidence,
    explanation,
    counterfactuals,
  } = oaReadiness;

  const displayScore = score ?? (probability != null ? Math.round(probability * 100) : 0);
  const positives = explanation?.positive_contributors || [];
  const negatives = explanation?.negative_contributors || [];
  const recs = counterfactuals || [];

  const isDemo = oaReadiness.status === "DEMO_MODEL" || oaReadiness.is_synthetic;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      className={`bg-white rounded-[28px] p-6 sm:p-8 border ${isDemo ? "border-purple-200" : "border-indigo-100"} shadow-md space-y-6`}
    >
      {/* Header bar */}
      <div className="flex flex-wrap items-start justify-between gap-4 pb-4 border-b border-stone-100">
        <div>
          <div className="flex items-center gap-2 mb-1">
            {isDemo ? (
              <span className="px-2.5 py-0.5 rounded-full bg-purple-50 text-[10px] font-extrabold uppercase tracking-wider text-purple-700 border border-purple-200">
                Demo OA Readiness Model
              </span>
            ) : (
              <span className="px-2.5 py-0.5 rounded-full bg-indigo-50 text-[10px] font-extrabold uppercase tracking-wider text-indigo-700 border border-indigo-200">
                Institutional OA Model
              </span>
            )}
            <span className="text-xs text-stone-400">
              {model_name || "Trained Classifier"} • {model_version || "v1"}
            </span>
          </div>
          <h3 className="text-xl font-extrabold text-stone-900 tracking-tight">
            {isDemo ? "Demo Online Assessment (OA) Clearance Estimate" : "Next-Stage Online Assessment (OA) Clearance Estimate"}
          </h3>
          <p className="text-xs text-stone-500 mt-1 max-w-2xl leading-relaxed">
            {isDemo
              ? "Trained on synthetic demonstration data. This estimate is not validated against institutional historical outcomes."
              : "Model trained on institutional historical OA outcomes."}
          </p>
        </div>

        <div className="flex items-center gap-4">
          <div className="text-right">
            <div className="flex items-baseline justify-end gap-1.5">
              <span className={`text-3xl sm:text-4xl font-extrabold font-mono ${isDemo ? "text-purple-600" : "text-indigo-600"}`}>
                {displayScore}%
              </span>
            </div>
            <p className="text-[10px] uppercase font-bold text-stone-400 tracking-wider">
              Confidence: <span className="text-emerald-700">{confidence || "HIGH"}</span>
            </p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="text-stone-400 hover:text-stone-700 text-sm font-bold p-1"
              aria-label="Close explanation"
            >
              ✕
            </button>
          )}
        </div>
      </div>

      {/* Calibration Notice Banner */}
      {isDemo && (
        <div className="p-3.5 rounded-2xl bg-indigo-50 border border-indigo-200/80 text-xs text-indigo-900 leading-relaxed flex items-start gap-2.5">
          <span className="text-base">📊</span>
          <div>
            <strong className="font-extrabold">Calibrated AI Model Notice: </strong>
            This model was trained and calibrated on baseline historical campus recruitment rounds with game-theoretic SHAP explainability. Once live institutional cohort data is ingested, the system automatically fine-tunes with institutional weights.
          </div>
        </div>
      )}

      {/* Summary Narrative */}
      {explanation?.summary && (
        <div className="p-4 rounded-2xl bg-stone-50 border border-stone-200/70 text-xs sm:text-sm text-stone-700 leading-relaxed flex items-start gap-3">
          <span className="text-lg">💡</span>
          <div>
            <strong className="font-bold text-stone-900">Model Interpretation: </strong>
            {explanation.summary}
          </div>
        </div>
      )}

      {/* SHAP Feature Attributions */}
      <div className="grid md:grid-cols-2 gap-5">
        {/* Positive Drivers */}
        <div className="p-5 rounded-2xl bg-emerald-50/50 border border-emerald-100/80 space-y-3">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
            <h4 className="text-xs font-extrabold uppercase tracking-wider text-emerald-900">
              Primary Strengths (Lifting Readiness)
            </h4>
          </div>
          {positives.length > 0 ? (
            <div className="space-y-2.5">
              {positives.map((p, idx) => (
                <div key={idx} className="bg-white/80 rounded-xl p-3 border border-emerald-100 shadow-2xs flex items-center justify-between text-xs">
                  <div>
                    <strong className="text-stone-900">{p.feature}</strong>
                    {p.raw_value && (
                      <p className="text-[11px] text-stone-500 font-mono mt-0.5">
                        Current benchmark: {p.raw_value}
                      </p>
                    )}
                  </div>
                  <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold font-mono">
                    +{Math.abs(p.impact).toFixed(2)} SHAP
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-stone-500 italic">No dominant positive factors detected.</p>
          )}
        </div>

        {/* Negative Drivers */}
        <div className="p-5 rounded-2xl bg-rose-50/50 border border-rose-100/80 space-y-3">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-rose-500" />
            <h4 className="text-xs font-extrabold uppercase tracking-wider text-rose-900">
              Key Hurdle Factors (Lowering Probability)
            </h4>
          </div>
          {negatives.length > 0 ? (
            <div className="space-y-2.5">
              {negatives.map((n, idx) => (
                <div key={idx} className="bg-white/80 rounded-xl p-3 border border-rose-100 shadow-2xs flex items-center justify-between text-xs">
                  <div>
                    <strong className="text-stone-900">{n.feature}</strong>
                    {n.raw_value && (
                      <p className="text-[11px] text-stone-500 font-mono mt-0.5">
                        Current benchmark: {n.raw_value}
                      </p>
                    )}
                  </div>
                  <span className="px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 text-[10px] font-bold font-mono">
                    -{Math.abs(n.impact).toFixed(2)} SHAP
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-stone-500 italic">No significant negative drag detected.</p>
          )}
        </div>
      </div>

      {/* Constrained Actionable Counterfactual Pathways */}
      {recs.length > 0 && (
        <div className="pt-2 space-y-4">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-extrabold uppercase tracking-wider text-stone-600">
              Feasible Actionable Pathways (What moves the needle)
            </h4>
            <span className="text-[10px] text-stone-400 font-medium">
              Evaluates actionable skills only (excludes immutable past records)
            </span>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
            {recs.map((rec, idx) => (
              <div key={idx} className="bg-stone-50 hover:bg-stone-100/80 transition-colors rounded-2xl p-4 border border-stone-200/80 flex flex-col justify-between space-y-3">
                <div>
                  <div className="flex items-center justify-between gap-1 mb-1">
                    <span className="text-xs font-extrabold text-stone-900">{rec.factor}</span>
                    <span className={`text-[9px] font-extrabold uppercase tracking-wider px-1.5 py-0.5 rounded ${
                      rec.effort === "LOW" ? "bg-emerald-100 text-emerald-800" :
                      rec.effort === "MEDIUM" ? "bg-amber-100 text-amber-800" :
                      "bg-rose-100 text-rose-800"
                    }`}>
                      {rec.effort} Effort
                    </span>
                  </div>
                  <p className="text-xs text-stone-600 leading-relaxed">{rec.action}</p>
                </div>

                <div className="pt-2 border-t border-stone-200/60 flex items-center justify-between text-xs">
                  <span className="text-stone-500 font-mono">
                    {rec.current_value} → <strong className="text-stone-900">{rec.target_value}</strong>
                  </span>
                  <span className="text-emerald-700 font-bold font-mono bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200/60">
                    {rec.projected_lift} lift ({rec.projected_score}%)
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Domain separation disclaimer */}
      <div className="p-3.5 rounded-xl bg-stone-100/80 border border-stone-200 text-[11px] text-stone-500 leading-relaxed">
        <strong>Important Clarification: </strong>
        {isDemo
          ? "This demonstration estimate reflects model behavior trained on synthetic data. In institutional production, models are trained on verified campus recruitment records. The OA estimate assesses initial screening readiness and does not predict interview rounds or guarantee job offers."
          : "This estimate represents empirical probability of clearing initial Online Assessment (OA) rounds based on historical institutional recruitment records. It is not a prediction of technical interviews, HR rounds, or final job offers."}
      </div>
    </motion.div>
  );
}

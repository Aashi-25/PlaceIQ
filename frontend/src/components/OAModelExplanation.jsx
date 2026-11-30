import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  BarChart,
  Bar,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge, Button, Card, EmptyState } from "./ui";

const IMMUTABLE_KEYWORDS = [
  "10th",
  "12th",
  "marks_10",
  "marks_12",
  "branch",
  "prior oa",
  "prior_oa",
  "min_cgpa",
  "track",
];

function isImmutableFactor(featureName = "") {
  const low = featureName.toLowerCase();
  return IMMUTABLE_KEYWORDS.some((kw) => low.includes(kw));
}

function LockIcon() {
  return (
    <svg className="w-3 h-3 shrink-0" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 10-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 002.25-2.25v-6.75a2.25 2.25 0 00-2.25-2.25H6.75a2.25 2.25 0 00-2.25 2.25v6.75a2.25 2.25 0 002.25 2.25z" />
    </svg>
  );
}

const BOOST_STEPS = [5, 10, 15];

export default function OAModelExplanation({ oaReadiness, onClose }) {
  const [selectedBoost, setSelectedBoost] = useState(15);

  if (!oaReadiness) return null;

  const {
    status,
    probability,
    score,
    model_version,
    model_name,
    confidence,
    explanation,
    counterfactuals,
    message,
  } = oaReadiness;

  const isUnavailable = status === "UNAVAILABLE" || (score == null && probability == null);
  const isDemo = status === "DEMO_MODEL" || oaReadiness.is_synthetic;

  const positives = explanation?.positive_contributors || [];
  const negatives = explanation?.negative_contributors || [];
  const recs = counterfactuals || [];

  const divergingData = useMemo(() => {
    const posRows = positives.map((p) => ({
      feature: p.feature,
      shap: Math.abs(Number(p.impact) || 0),
      raw_value: p.raw_value,
      immutable: isImmutableFactor(p.feature),
    }));
    const negRows = negatives.map((n) => ({
      feature: n.feature,
      shap: -Math.abs(Number(n.impact) || 0),
      raw_value: n.raw_value,
      immutable: isImmutableFactor(n.feature),
    }));
    return [...posRows, ...negRows]
      .sort((a, b) => Math.abs(b.shap) - Math.abs(a.shap))
      .slice(0, 8);
  }, [positives, negatives]);

  const lockedFactors = useMemo(
    () => [...positives, ...negatives].filter((item) => isImmutableFactor(item.feature)),
    [positives, negatives],
  );

  if (isUnavailable) {
    return (
      <Card title="Gate 2 · OA Clearance Prediction & SHAP Attribution">
        <EmptyState
          title="OA model prediction unavailable"
          description={
            message ||
            "Complete an institutional diagnostic test or ensure OA model artifacts are loaded to view SHAP feature explanations."
          }
        />
      </Card>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      <Card>
        {/* Header */}
        <div className="flex flex-wrap items-start justify-between gap-4 pb-5 border-b border-[#EFE7DA]">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <Badge variant={isDemo ? "demo" : "verified"} dot size="md">
                {isDemo ? "DEMO_MODEL" : "MODEL"}
              </Badge>
              {model_name && (
                <Badge variant="neutral" size="sm" className="font-mono">
                  {model_name}
                  {model_version ? ` · ${model_version}` : ""}
                </Badge>
              )}
              {confidence && (
                <Badge variant="neutral" size="sm">
                  {confidence} confidence
                </Badge>
              )}
            </div>
            <h3 className="text-lg sm:text-xl font-bold tracking-tight text-stone-900">
              OA Clearance Readiness:{" "}
              <span className="font-mono tabular-nums text-[#1B4332]">
                {score != null ? `${score}%` : `${Math.round((probability || 0) * 100)}%`}
              </span>
            </h3>
            <p className="text-xs text-stone-500 mt-1 leading-relaxed">
              Game-theoretic SHAP feature attribution for Online Assessment (Gate 2) clearance.
              Strict separation: OA readiness does not guarantee interview or final offer selection.
            </p>
          </div>

          {onClose && (
            <Button variant="ghost" size="sm" onClick={onClose}>
              Close ✕
            </Button>
          )}
        </div>

        {/* Demo Mode Callout */}
        {isDemo && (
          <div className="mt-4 rounded-xl bg-amber-50/90 border border-amber-200/90 px-4 py-3 text-xs text-amber-900 flex items-start gap-2.5">
            <span className="font-mono font-bold uppercase text-[10px] bg-amber-100 border border-amber-300 px-2 py-0.5 rounded-full shrink-0 mt-0.5">
              Synthetic Weights
            </span>
            <p className="leading-relaxed">
              This classifier runs on synthetic baseline training data (`DEMO_MODEL`). Predictions
              and SHAP attributions automatically re-calibrate once institutional OA records are
              imported and retrained.
            </p>
          </div>
        )}

        {/* Plain English Summary */}
        {explanation?.summary && (
          <div className="mt-5 p-4 rounded-xl bg-[#F3ECE1]/85 border border-[#E3D8C8] text-xs sm:text-sm text-stone-800 leading-relaxed">
            {explanation.summary}
          </div>
        )}

        {/* Diverging SHAP Chart + Locked Factors */}
        <div className="grid lg:grid-cols-12 gap-6 mt-6">
          <div className="lg:col-span-7">
            <div className="flex items-center justify-between mb-3">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-stone-600">
                SHAP Feature Impact (Positive vs. Drag)
              </h4>
              <div className="flex items-center gap-3 text-[11px] font-medium">
                <span className="inline-flex items-center gap-1.5 text-emerald-800">
                  <span className="w-2.5 h-2.5 rounded-sm bg-[#1B4332]" />
                  Lifts odds
                </span>
                <span className="inline-flex items-center gap-1.5 text-rose-800">
                  <span className="w-2.5 h-2.5 rounded-sm bg-rose-500" />
                  Lowers odds
                </span>
              </div>
            </div>

            {divergingData.length > 0 ? (
              <div className="rounded-xl border border-[#E7DFD3] bg-[#FAF6F0]/70 p-3 sm:p-4 h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={divergingData}
                    layout="vertical"
                    margin={{ top: 4, right: 16, left: 10, bottom: 4 }}
                  >
                    <XAxis
                      type="number"
                      tick={{ fontSize: 10, fill: "#78716c", fontFamily: "Geist Mono" }}
                      axisLine={{ stroke: "#E7DFD3" }}
                      tickLine={false}
                      tickFormatter={(v) => (v > 0 ? `+${v.toFixed(2)}` : v.toFixed(2))}
                    />
                    <YAxis
                      type="category"
                      dataKey="feature"
                      width={138}
                      tick={{ fontSize: 11, fill: "#1c1917", fontWeight: 500 }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <ReferenceLine x={0} stroke="#A8A29E" strokeDasharray="3 3" />
                    <Tooltip
                      cursor={{ fill: "rgba(231, 223, 211, 0.35)" }}
                      contentStyle={{
                        backgroundColor: "#FFFDF9",
                        border: "1px solid #DFD4C2",
                        borderRadius: "12px",
                        fontSize: "12px",
                        boxShadow: "0 6px 18px rgba(28,25,23,0.08)",
                      }}
                      formatter={(val) => [
                        `${val >= 0 ? "+" : ""}${Number(val).toFixed(3)} log-odds`,
                        "SHAP Impact",
                      ]}
                    />
                    <Bar dataKey="shap" radius={[4, 4, 4, 4]} barSize={16}>
                      {divergingData.map((entry, idx) => (
                        <Cell
                          key={idx}
                          fill={entry.shap >= 0 ? "#1B4332" : "#e11d48"}
                          fillOpacity={entry.immutable ? 0.65 : 0.92}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="grid sm:grid-cols-2 gap-4">
                <ContributorColumn title="Positive Drivers" items={positives} positive />
                <ContributorColumn title="Negative Drivers" items={negatives} positive={false} />
              </div>
            )}
          </div>

          {/* Right Panel: Detailed Driver Chips & Immutable Locks */}
          <div className="lg:col-span-5 space-y-4">
            <div className="rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] p-4 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-600">
                  Feature Controllability
                </span>
                <Badge variant="neutral" size="sm">
                  Constrained Policy
                </Badge>
              </div>

              {lockedFactors.length > 0 ? (
                <div className="space-y-1.5">
                  <p className="text-[11px] text-stone-500">
                    Locked historical/academic attributes cannot be altered by simulations:
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {lockedFactors.map((f, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#EFE7DA] border border-[#DFD4C2] text-[11px] font-medium text-stone-700"
                      >
                        <LockIcon />
                        <span>{f.feature}</span>
                        {f.raw_value && (
                          <span className="font-mono tabular-nums text-stone-500">
                            ({f.raw_value})
                          </span>
                        )}
                      </span>
                    ))}
                  </div>
                </div>
              ) : (
                <p className="text-xs text-stone-500">
                  10th/12th scores, branch, and past OA records remain locked in counterfactual estimates.
                </p>
              )}
            </div>

            <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
              {[...positives.map((x) => ({ ...x, dir: 1 })), ...negatives.map((x) => ({ ...x, dir: -1 }))]
                .slice(0, 6)
                .map((item, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between gap-2 px-3 py-2 rounded-xl bg-[#FFFDF9] border border-[#E7DFD3] text-xs"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        {isImmutableFactor(item.feature) && (
                          <span className="text-stone-400" title="Locked immutable attribute">
                            <LockIcon />
                          </span>
                        )}
                        <span className="font-medium text-stone-900 truncate">{item.feature}</span>
                      </div>
                      {item.raw_value && (
                        <p className="text-[11px] font-mono tabular-nums text-stone-500">
                          Value: {item.raw_value}
                        </p>
                      )}
                    </div>
                    <Badge variant={item.dir > 0 ? "eligible" : "blocked"} size="sm" className="font-mono tabular-nums">
                      {item.dir > 0 ? "+" : "-"}
                      {Math.abs(Number(item.impact) || 0).toFixed(2)}
                    </Badge>
                  </div>
                ))}
            </div>
          </div>
        </div>

        {/* Counterfactual Actionable Scenarios */}
        {recs.length > 0 && (
          <div className="mt-6 pt-5 border-t border-[#EFE7DA] space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-stone-700">
                  Actionable Counterfactual Boosts
                </h4>
                <p className="text-xs text-stone-500 mt-0.5">
                  Bounded improvement increments calculated against your current baseline.
                </p>
              </div>
              <div className="flex items-center gap-1 bg-[#F3ECE1] p-1 rounded-xl border border-[#E3D8C8]">
                <span className="text-[10px] font-semibold uppercase tracking-wider text-stone-500 px-2">
                  Step Window
                </span>
                {BOOST_STEPS.map((step) => (
                  <button
                    key={step}
                    type="button"
                    onClick={() => setSelectedBoost(step)}
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-mono tabular-nums font-semibold transition-colors cursor-pointer ${
                      selectedBoost === step
                        ? "bg-[#1B4332] text-[#FAF6F0]"
                        : "text-stone-600 hover:text-stone-900"
                    }`}
                  >
                    +{step}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid md:grid-cols-3 gap-4">
              {recs.map((rec, idx) => {
                const isPending = rec.projected_lift === "Pending Evidence";
                const rawLift = !isPending
                  ? parseFloat(String(rec.projected_lift || "").replace(/[^\d.-]/g, ""))
                  : null;
                const scaleFactor = selectedBoost / 15;
                const scaledLift =
                  rawLift != null && !Number.isNaN(rawLift) && rec.factor !== "Active Backlogs"
                    ? Math.max(1, Math.round(rawLift * scaleFactor))
                    : rawLift;
                const baseScore = score ?? Math.round((probability || 0) * 100);
                const scaledScore =
                  scaledLift != null && baseScore != null
                    ? Math.min(99, baseScore + scaledLift)
                    : rec.projected_score;

                return (
                  <div
                    key={idx}
                    className="rounded-2xl bg-[#FAF6F0] border border-[#E7DFD3] p-4 flex flex-col justify-between space-y-3"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2 mb-1.5">
                        <span className="text-xs font-semibold text-stone-900">{rec.factor}</span>
                        <Badge
                          variant={
                            rec.effort === "LOW"
                              ? "eligible"
                              : rec.effort === "MEDIUM"
                                ? "warning"
                                : "blocked"
                          }
                          size="sm"
                        >
                          {rec.effort} Effort
                        </Badge>
                      </div>
                      <p className="text-xs text-stone-600 leading-relaxed">{rec.action}</p>
                    </div>

                    <div className="pt-2.5 border-t border-[#E3D8C8] space-y-2">
                      <div className="flex items-center justify-between text-[11px] font-mono tabular-nums text-stone-500">
                        <span>Now: {rec.current_value}</span>
                        <span>→</span>
                        <span className="text-stone-800 font-semibold">{rec.target_value}</span>
                      </div>

                      {!isPending && scaledLift != null ? (
                        <div className="flex items-center justify-between">
                          <Badge variant="verified" size="sm" className="font-mono tabular-nums">
                            +{scaledLift}% est. lift
                          </Badge>
                          <span className="text-xs font-mono tabular-nums font-bold text-[#1B4332]">
                            {scaledScore}% OA
                          </span>
                        </div>
                      ) : (
                        <Badge variant="warning" size="sm">
                          Complete diagnostic test first
                        </Badge>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </Card>
    </motion.div>
  );
}

function ContributorColumn({ title, items, positive }) {
  return (
    <div className="rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] p-3.5 space-y-2">
      <h5 className={`text-xs font-semibold ${positive ? "text-emerald-800" : "text-rose-800"}`}>
        {title}
      </h5>
      {items.length ? (
        items.map((item, idx) => (
          <div key={idx} className="flex justify-between text-xs bg-[#FFFDF9] p-2 rounded-lg border border-[#EFE7DA]">
            <span className="font-medium text-stone-800">{item.feature}</span>
            <span className="font-mono tabular-nums font-semibold">
              {positive ? "+" : "-"}
              {Math.abs(Number(item.impact) || 0).toFixed(2)}
            </span>
          </div>
        ))
      ) : (
        <p className="text-xs text-stone-400">None highlighted</p>
      )}
    </div>
  );
}

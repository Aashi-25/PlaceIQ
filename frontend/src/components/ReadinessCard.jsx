import { motion, useReducedMotion } from "framer-motion";
import { Badge, Button, Card } from "./ui";
import { RollingNumber, SMOOTH_SPRING, getMotionTransition } from "./motion";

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
  modelName,
  modelVersion,
  className = "",
}) {
  const cov = evidenceCoverage ?? evidence_coverage;
  const displayScore = score != null ? Math.round(score) : null;
  const isPartial = status === "PARTIAL";
  const isUnavailable = status === "UNAVAILABLE" || (displayScore == null && !isPartial);

  const tone =
    displayScore == null
      ? { bar: "bg-stone-300", text: "text-stone-400" }
      : displayScore >= 70
        ? { bar: "bg-emerald-600", text: "text-[#1B4332]" }
        : displayScore >= 45
          ? { bar: "bg-amber-500", text: "text-amber-700" }
          : { bar: "bg-rose-500", text: "text-rose-700" };

  const statusMeta =
    status === "PARTIAL"
      ? { variant: "warning", text: "Partial Data" }
      : status === "UNAVAILABLE"
        ? { variant: "neutral", text: "Needs Data" }
        : displayScore != null
          ? displayScore >= 70
            ? { variant: "eligible", text: "Strong" }
            : displayScore >= 45
              ? { variant: "warning", text: "Moderate" }
              : { variant: "blocked", text: "Needs Focus" }
          : null;

  const prefersReducedMotion = useReducedMotion();

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={getMotionTransition(prefersReducedMotion, SMOOTH_SPRING)}
      className="h-full"
    >
      <Card
        variant={onViewBreakdown && displayScore != null ? "interactive" : "default"}
        className={`flex flex-col justify-between h-full ${className}`}
      >
        <div>
          <div className="flex items-start justify-between gap-2 mb-3">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500 leading-snug">
              {label}
            </span>
            {statusMeta && (
              <Badge variant={statusMeta.variant} dot size="sm">
                {statusMeta.text}
              </Badge>
            )}
          </div>

          {modelName && null}

          {isUnavailable ? (
            <div className="py-1.5">
              <p className="text-xl font-bold tracking-tight text-stone-400 font-mono">
                Unavailable
              </p>
              <p className="text-xs text-stone-500 mt-1.5 leading-relaxed">
                {detail || "Insufficient synced evidence to evaluate this track."}
              </p>
            </div>
          ) : (
            <div>
              <div className="flex items-baseline gap-1.5">
                <span className={`text-3xl sm:text-4xl font-bold tracking-tight font-mono tabular-nums ${tone.text}`}>
                  {displayScore != null ? <RollingNumber value={displayScore} /> : "—"}
                </span>
                <span className="text-xs font-semibold font-mono tabular-nums text-stone-400">
                  {status === "MODEL" || status === "DEMO_MODEL" ? "%" : "/ 100"}
                </span>
              </div>

              {isPartial && (
                <p className="text-[11px] font-semibold text-amber-800 mt-1.5">
                  Add more coding profiles or projects for a sharper estimate
                </p>
              )}

              {detail && (
                <p className="text-xs text-stone-600 mt-2 leading-relaxed">
                  {detail}
                </p>
              )}
            </div>
          )}
        </div>

        {(cov != null || confidence || (onViewBreakdown && displayScore != null)) && (
          <div className="mt-4 pt-3.5 border-t border-[#EFE7DA] space-y-2.5">
            {(cov != null || confidence) && (
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="text-stone-500 font-medium">Data connected</span>
                  <span className="font-mono tabular-nums font-semibold text-stone-700">
                    {cov ?? 0}%
                    {confidence ? ` · ${confidence}` : ""}
                  </span>
                </div>
                <div className="w-full h-1.5 rounded-full bg-[#EFE7DA] overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${Math.min(100, Math.max(0, cov ?? 0))}%` }}
                    transition={getMotionTransition(prefersReducedMotion, SMOOTH_SPRING)}
                    className={`h-full rounded-full ${tone.bar}`}
                  />
                </div>
              </div>
            )}

            {onViewBreakdown && displayScore != null && (
              <Button
                variant="ghost"
                size="sm"
                onClick={onViewBreakdown}
                className="w-full justify-between px-2.5 text-[#1B4332]"
                rightIcon={<span>→</span>}
              >
                {actionText ||
                  (status === "MODEL" || status === "DEMO_MODEL"
                    ? "See what drives this"
                    : "See score details")}
              </Button>
            )}
          </div>
        )}
      </Card>
    </motion.div>
  );
}

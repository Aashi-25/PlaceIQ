import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Badge, Button, Card } from "./ui";

export default function ScoreBreakdown({
  title,
  score,
  confidence,
  components,
  label,
  evidenceCoverage,
  evidence_coverage,
}) {
  const [expanded, setExpanded] = useState(false);
  const cov = evidenceCoverage ?? evidence_coverage;

  const strong = (components || []).filter((c) => c.score != null && c.score >= 60);
  const needs = (components || []).filter((c) => c.score != null && c.score < 60);
  const missing = (components || []).filter((c) => c.score == null);

  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h3 className="text-base sm:text-lg font-semibold tracking-tight text-stone-900">
            {title}
          </h3>
          {label && (
            <p className="text-xs text-stone-500 mt-0.5">{label}</p>
          )}
        </div>
        <div className="flex items-center gap-2.5">
          {score != null && (
            <span className="text-2xl sm:text-3xl font-bold font-mono tabular-nums text-[#1B4332]">
              {Math.round(score)}
              <span className="text-xs font-normal text-stone-400">/100</span>
            </span>
          )}
          <Badge variant={confidence === "HIGH" ? "verified" : "neutral"} size="sm">
            {confidence || "EVALUATED"}
          </Badge>
        </div>
      </div>

      {cov != null && (
        <div className="mb-4 p-3 rounded-xl bg-[#FAF6F0] border border-[#E7DFD3]">
          <div className="flex items-center justify-between text-xs mb-1.5">
            <span className="font-medium text-stone-600">Signal evidence coverage</span>
            <span className="font-mono tabular-nums font-semibold text-stone-900">{cov}%</span>
          </div>
          <div className="w-full h-1.5 rounded-full bg-[#E7DFD3] overflow-hidden">
            <div
              className="h-full rounded-full bg-[#1B4332] transition-all duration-500"
              style={{ width: `${Math.min(100, cov)}%` }}
            />
          </div>
        </div>
      )}

      {strong.length > 0 && (
        <div className="mb-3">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-800 mb-2">
            Strong Signals ({strong.length})
          </p>
          <div className="space-y-1.5">
            {strong.map((c) => (
              <ComponentRow key={c.name} item={c} variant="strong" />
            ))}
          </div>
        </div>
      )}

      {needs.length > 0 && (
        <div className="mb-3">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-amber-800 mb-2">
            Needs Work ({needs.length})
          </p>
          <div className="space-y-1.5">
            {needs.map((c) => (
              <ComponentRow key={c.name} item={c} variant="needs" />
            ))}
          </div>
        </div>
      )}

      {missing.length > 0 && (
        <div className="mb-2">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-stone-500 mb-2">
            Not Yet Recorded ({missing.length})
          </p>
          <div className="flex flex-wrap gap-1.5">
            {missing.map((c) => (
              <Badge key={c.name} variant="neutral" size="sm">
                {c.name}
              </Badge>
            ))}
          </div>
        </div>
      )}

      {(components || []).length > 0 && (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setExpanded((v) => !v)}
          className="mt-2 px-2 text-[#1B4332]"
        >
          {expanded ? "Hide component weights ↑" : "Show detailed component weights ↓"}
        </Button>
      )}

      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden"
          >
            <div className="mt-3 pt-3 border-t border-[#EFE7DA] space-y-2">
              {(components || []).map((c) => (
                <div
                  key={c.name}
                  className="flex items-center justify-between text-xs p-2.5 rounded-xl bg-[#FAF6F0] border border-[#E7DFD3]"
                >
                  <div className="min-w-0 pr-3">
                    <span className="font-semibold text-stone-800 block">{c.name}</span>
                    {c.detail && (
                      <span className="text-[11px] text-stone-500 block mt-0.5">
                        {c.detail}
                      </span>
                    )}
                  </div>
                  <div className="text-right shrink-0 font-mono tabular-nums">
                    <span className="font-semibold text-stone-900 block">
                      {c.score != null ? `${Math.round(c.score)}/100` : "Unassessed"}
                    </span>
                    {c.weight != null && (
                      <span className="text-[10px] text-stone-400">
                        wt {Math.round(c.weight * 100)}%
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
  );
}

function ComponentRow({ item, variant }) {
  const barCls = variant === "strong" ? "bg-emerald-600" : "bg-amber-500";
  const textCls = variant === "strong" ? "text-emerald-800" : "text-amber-800";
  return (
    <div className="flex items-center justify-between gap-3 px-3 py-2 rounded-xl bg-[#FAF6F0] border border-[#EFE7DA] text-xs">
      <span className="font-medium text-stone-800 truncate">{item.name}</span>
      <div className="flex items-center gap-2.5 shrink-0">
        <div className="w-20 h-1.5 rounded-full bg-[#E7DFD3] overflow-hidden">
          <div
            className={`h-full rounded-full ${barCls}`}
            style={{ width: `${Math.min(100, Math.max(0, item.score || 0))}%` }}
          />
        </div>
        <span className={`font-mono tabular-nums font-semibold w-9 text-right ${textCls}`}>
          {Math.round(item.score)}
        </span>
      </div>
    </div>
  );
}

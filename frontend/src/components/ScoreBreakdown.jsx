import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Card } from "./Placement";

/**
 * ScoreBreakdown — expandable component score breakdown for readiness indicators.
 */
export default function ScoreBreakdown({ title, score, confidence, components, label, evidenceCoverage, evidence_coverage }) {
  const [expanded, setExpanded] = useState(false);
  const cov = evidenceCoverage ?? evidence_coverage;

  const strong = (components || []).filter(c => c.score != null && c.score >= 60);
  const needs = (components || []).filter(c => c.score != null && c.score < 60);
  const missing = (components || []).filter(c => c.score == null);

  return (
    <Card>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-extrabold tracking-tight">{title}</h3>
          {label && (
            <span className="inline-block mt-1 px-2 py-0.5 rounded-full bg-stone-100 text-[9px] font-bold uppercase tracking-wider text-stone-500">
              {label}
            </span>
          )}
        </div>
        {score != null && (
          <div className="text-right">
            <span className="text-3xl font-extrabold font-mono text-emerald-600">{Math.round(score)}</span>
            <span className="text-stone-400 text-sm font-bold ml-1">/ 100</span>
            {confidence && (
              <p className="text-[9px] uppercase tracking-wider font-bold text-stone-400">
                {confidence} confidence
              </p>
            )}
            {cov != null && (
              <p className="text-[9px] uppercase tracking-wider font-bold text-emerald-700">
                {Math.round(cov)}% evidence coverage
              </p>
            )}
          </div>
        )}
      </div>

      <button
        onClick={() => setExpanded(!expanded)}
        className="text-xs font-bold text-emerald-700 hover:text-emerald-900 mb-4 transition-colors"
      >
        {expanded ? "Hide details ↑" : "Show component breakdown ↓"}
      </button>

      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden"
          >
            {strong.length > 0 && (
              <div className="mb-4">
                <p className="text-xs font-bold uppercase tracking-wider text-emerald-700 mb-2">Strong signals</p>
                {strong.map(c => (
                  <ComponentBar key={c.name} name={c.name} score={c.score} source={c.source} color="emerald" />
                ))}
              </div>
            )}

            {needs.length > 0 && (
              <div className="mb-4">
                <p className="text-xs font-bold uppercase tracking-wider text-amber-700 mb-2">Needs improvement</p>
                {needs.map(c => (
                  <ComponentBar key={c.name} name={c.name} score={c.score} source={c.source} color="amber" />
                ))}
              </div>
            )}

            {missing.length > 0 && (
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-stone-400 mb-2">Not assessed</p>
                {missing.map(c => (
                  <div key={c.name} className="flex justify-between py-2 border-b border-stone-100">
                    <span className="text-sm">{c.name}</span>
                    <span className="text-xs text-stone-400 font-bold">No data</span>
                  </div>
                ))}
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
  );
}

const BAR_STYLES = {
  emerald: { text: "text-emerald-600", bar: "bg-emerald-500" },
  amber: { text: "text-amber-600", bar: "bg-amber-500" },
  rose: { text: "text-rose-600", bar: "bg-rose-500" },
  stone: { text: "text-stone-600", bar: "bg-stone-500" },
};

function ComponentBar({ name, score, source, color = "emerald" }) {
  const styles = BAR_STYLES[color] || BAR_STYLES.stone;
  return (
    <div className="py-2 border-b border-stone-100">
      <div className="flex justify-between items-center">
        <span className="text-sm font-bold">{name}</span>
        <span className={`text-sm font-bold font-mono ${styles.text}`}>
          {Math.round(score)}
        </span>
      </div>
      <div className="h-1.5 bg-stone-100 rounded-full mt-1.5">
        <div
          className={`h-1.5 ${styles.bar} rounded-full transition-all duration-500`}
          style={{ width: `${Math.min(100, score)}%` }}
        />
      </div>
      {source && (
        <p className="text-[10px] text-stone-400 mt-0.5">Source: {source.replaceAll("_", " ")}</p>
      )}
    </div>
  );
}

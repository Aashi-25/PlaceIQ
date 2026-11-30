import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import api from "../api/axios";
import {
  Badge,
  Button,
  Card as UiCard,
  CardSkeleton,
  EmptyState,
} from "./ui";

export const inputClass =
  "w-full rounded-2xl border border-stone-300 bg-[#FAF6F0] px-4 py-3 text-sm text-stone-900 placeholder:text-stone-400 focus:outline-none focus:border-emerald-600 focus:ring-2 focus:ring-emerald-500/15 transition-all";

export const buttonClass =
  "inline-flex items-center justify-center gap-2 rounded-full bg-stone-900 px-6 py-3 text-xs font-bold uppercase tracking-wider text-white hover:bg-emerald-700 active:scale-[0.98] transition-all disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer shadow-sm";

const RESOURCE_CACHE = new Map();

export function clearResourceCache() {
  RESOURCE_CACHE.clear();
}

export function useResource(url, revision = 0) {
  const cached = revision === 0 ? RESOURCE_CACHE.get(url) : null;
  const [state, setState] = useState(() =>
    cached
      ? { data: cached, loading: false, error: null }
      : { data: null, loading: true, error: null },
  );

  useEffect(() => {
    let active = true;
    const hit = revision === 0 ? RESOURCE_CACHE.get(url) : null;
    if (hit) {
      setState({ data: hit, loading: false, error: null });
    } else {
      setState({ data: null, loading: true, error: null });
    }

    api
      .get(url)
      .then((r) => {
        RESOURCE_CACHE.set(url, r.data);
        if (active) setState({ data: r.data, loading: false, error: null });
      })
      .catch((e) => {
        if (active && !hit)
          setState({
            data: null,
            loading: false,
            error:
              e.response?.data?.detail ||
              "Unable to load data. Check the connection and retry.",
          });
      });
    return () => {
      active = false;
    };
  }, [url, revision]);
  return state;
}

export function Card({ title, subtitle, action, variant = "default", children, className = "" }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22 }}
    >
      <UiCard
        title={title}
        subtitle={subtitle}
        action={action}
        variant={variant}
        className={className}
      >
        {children}
      </UiCard>
    </motion.div>
  );
}

export function PageTitle({ title, subtitle, eyebrow = null, action = null }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
      <div className="min-w-0">
        {eyebrow && (
          <Badge variant="verified" dot size="sm" className="mb-3">
            {eyebrow}
          </Badge>
        )}
        <h1 className="text-2xl sm:text-3xl md:text-4xl font-extrabold tracking-tight text-stone-900 leading-tight">
          {title}
        </h1>
        {subtitle && (
          <p className="text-sm text-stone-500 mt-2 max-w-3xl whitespace-pre-line leading-relaxed">
            {subtitle}
          </p>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function State({ loading, error }) {
  if (loading)
    return (
      <div aria-label="Loading">
        <CardSkeleton rows={3} />
      </div>
    );
  if (error)
    return (
      <UiCard className="border-rose-200 bg-rose-50/40">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <p role="alert" className="text-sm font-medium text-rose-800">
            {typeof error === "string" ? error : JSON.stringify(error)}
          </p>
          <Button
            variant="destructive"
            size="sm"
            onClick={() => window.location.reload()}
          >
            Retry
          </Button>
        </div>
      </UiCard>
    );
  return null;
}

export function Metric({ label, value, detail, badge = null, className = "" }) {
  const strVal = value == null ? "" : String(value);
  const isText =
    value == null ||
    (typeof value === "string" &&
      value.length > 9 &&
      !/^\d+(\s*\/\s*\d+)?%?$/.test(value.trim()));

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22 }}
      className={`rounded-[28px] bg-white p-6 border border-stone-200/90 border-b-2 border-b-stone-300/80 shadow-[0_6px_20px_-6px_rgba(28,25,23,0.09),0_2px_4px_rgba(28,25,23,0.05),inset_0_1px_0_rgba(255,255,255,0.95)] flex flex-col justify-between h-full ${className}`}
    >
      <div>
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs uppercase tracking-wider font-bold text-stone-500">
            {label}
          </p>
          {badge}
        </div>
        <div className="mt-4">
          {isText ? (
            <p className="text-base font-bold text-stone-500">
              {strVal || "Unavailable"}
            </p>
          ) : (
            <p className="text-3xl sm:text-4xl font-extrabold tracking-tight text-emerald-600 font-mono tabular-nums">
              {value}
            </p>
          )}
        </div>
      </div>
      {detail && (
        <p className="text-xs text-stone-500 mt-3 pt-2.5 border-t border-stone-100 leading-relaxed">
          {detail}
        </p>
      )}
    </motion.div>
  );
}

export function EligibilityTable({ companies }) {
  if (!companies.length)
    return (
      <EmptyState
        title="No company criteria imported yet"
        description="Once the Training & Placement Cell imports visiting company policies, deterministic eligibility checks will appear here."
      />
    );

  return (
    <div className="overflow-x-auto max-h-[540px] rounded-2xl border border-stone-200">
      <table className="w-full text-sm text-left border-collapse">
        <thead className="sticky top-0 z-10 bg-[#FAF6F0] border-b border-stone-200">
          <tr className="text-xs uppercase tracking-wider font-bold text-stone-500">
            <th className="py-3.5 px-4">Company / Role</th>
            <th className="py-3.5 px-4">Track</th>
            <th className="py-3.5 px-4">Eligibility</th>
            <th className="py-3.5 px-4">Policy Comparisons</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-stone-100 bg-white">
          {companies.map((c) => {
            const badgeVariant =
              c.status === "ELIGIBLE"
                ? "eligible"
                : c.status === "BLOCKED"
                  ? "blocked"
                  : "neutral";

            return (
              <tr
                key={c.id}
                className="hover:bg-[#FAF6F0]/70 transition-colors align-top"
              >
                <td className="py-3.5 px-4">
                  <span className="font-bold text-stone-900 block">
                    {c.company_name}
                  </span>
                  <span className="text-xs text-stone-500 block mt-0.5">
                    {c.role_name}
                  </span>
                </td>
                <td className="py-3.5 px-4">
                  <Badge variant="neutral" size="sm">
                    {c.company_track}
                  </Badge>
                </td>
                <td className="py-3.5 px-4">
                  <Badge variant={badgeVariant} dot size="sm">
                    {c.status || "Criteria available"}
                  </Badge>
                </td>
                <td className="py-3.5 px-4 text-xs text-stone-600 space-y-1">
                  {c.reasons?.map((r, i) => (
                    <p
                      key={i}
                      className="font-mono tabular-nums text-[11px] text-rose-800 bg-rose-50 border border-rose-200/80 rounded-xl px-2.5 py-1 inline-block mr-1.5 mb-1"
                    >
                      <span className="capitalize font-sans font-bold">
                        {r.factor.replaceAll("_", " ")}:
                      </span>{" "}
                      {String(r.actual ?? "N/A")} (req {r.operator}{" "}
                      {Array.isArray(r.required)
                        ? r.required.join(", ")
                        : r.required}
                      )
                    </p>
                  ))}
                  {c.missing?.map((m) => (
                    <p key={m} className="text-amber-800 text-[11px] font-semibold">
                      Needs verification: {m}
                    </p>
                  ))}
                  {!c.status && c.criteria && (
                    <p className="font-mono tabular-nums text-[11px] text-stone-600">
                      CGPA &ge; {c.criteria.min_cgpa} &middot; 10th &ge;{" "}
                      {c.criteria.min_10th}% &middot; 12th &ge; {c.criteria.min_12th}%
                      &middot; Max backlogs: {c.criteria.max_active_backlogs}
                    </p>
                  )}
                  {c.status === "ELIGIBLE" && (!c.reasons || !c.reasons.length) && (
                    <span className="text-emerald-700 font-semibold">
                      All academic &amp; backlog thresholds cleared
                    </span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

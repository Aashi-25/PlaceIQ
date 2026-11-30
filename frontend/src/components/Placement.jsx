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
  "w-full rounded-xl border border-[#DDD3C4] bg-[#FFFDF9] px-3.5 py-2.5 text-sm text-stone-900 placeholder:text-stone-400 focus:outline-none focus:border-emerald-600 focus:ring-2 focus:ring-emerald-600/15 transition-all";

export const buttonClass =
  "inline-flex items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-4 py-2.5 text-xs font-semibold tracking-tight text-[#FAF6F0] hover:bg-[#143325] active:scale-[0.98] transition-all disabled:opacity-45 disabled:cursor-not-allowed cursor-pointer shadow-xs";

export function useResource(url, revision = 0) {
  const [state, setState] = useState({
    data: null,
    loading: true,
    error: null,
  });
  useEffect(() => {
    let active = true;
    setState({ data: null, loading: true, error: null });
    api
      .get(url)
      .then((r) => {
        if (active) setState({ data: r.data, loading: false, error: null });
      })
      .catch((e) => {
        if (active)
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

export function PageTitle({ title, subtitle, eyebrow = "PlaceIQ / Placement Intelligence", action = null }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        {eyebrow && (
          <Badge variant="verified" dot size="sm">
            {eyebrow}
          </Badge>
        )}
        <h1 className="text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight text-stone-900 mt-3 leading-tight">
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
      className={`rounded-2xl bg-[#FFFDF9] p-5 border border-[#E7DFD3] shadow-[0_1px_2px_rgba(28,25,23,0.04)] flex flex-col justify-between h-full ${className}`}
    >
      <div>
        <div className="flex items-center justify-between gap-2">
          <p className="text-[11px] uppercase tracking-wider font-semibold text-stone-500">
            {label}
          </p>
          {badge}
        </div>
        <div className="mt-3">
          {isText ? (
            <p className="text-base font-semibold text-stone-500">
              {strVal || "Unavailable"}
            </p>
          ) : (
            <p className="text-3xl sm:text-4xl font-bold tracking-tight text-[#1B4332] font-mono tabular-nums">
              {value}
            </p>
          )}
        </div>
      </div>
      {detail && (
        <p className="text-xs text-stone-500 mt-3 pt-2.5 border-t border-[#EFE7DA] leading-relaxed">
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
    <div className="overflow-x-auto max-h-[540px] rounded-xl border border-[#E7DFD3]">
      <table className="w-full text-sm text-left border-collapse">
        <thead className="sticky top-0 z-10 bg-[#F3ECE1] border-b border-[#E3D8C8]">
          <tr className="text-[11px] uppercase tracking-wider font-semibold text-stone-600">
            <th className="py-3 px-4">Company / Role</th>
            <th className="py-3 px-4">Track</th>
            <th className="py-3 px-4">Eligibility</th>
            <th className="py-3 px-4">Policy Comparisons</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#EFE7DA] bg-[#FFFDF9]">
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
                className="hover:bg-[#FAF6F0]/80 transition-colors align-top"
              >
                <td className="py-3.5 px-4">
                  <span className="font-semibold text-stone-900 block">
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
                    <p key={i} className="font-mono tabular-nums text-[11px] text-rose-800 bg-rose-50/70 border border-rose-200/70 rounded-lg px-2.5 py-1 inline-block mr-1.5 mb-1">
                      <span className="capitalize font-sans font-semibold">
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
                    <p key={m} className="text-amber-800 text-[11px] font-medium">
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
                    <span className="text-emerald-800 font-medium">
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

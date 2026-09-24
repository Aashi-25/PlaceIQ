import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import api from "../api/axios";
export const inputClass =
  "w-full rounded-2xl border border-stone-300 bg-[#FAF6F0] px-4 py-3 text-sm focus:outline-none focus:border-emerald-600";
export const buttonClass =
  "rounded-full bg-stone-900 px-6 py-3 text-xs font-bold uppercase tracking-wider text-white hover:bg-emerald-700 disabled:opacity-40 disabled:cursor-not-allowed";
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
export function Card({ title, children, className = "" }) {
  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className={`bg-white rounded-[28px] sm:rounded-[32px] p-6 sm:p-8 border border-stone-200 shadow-sm ${className}`}
    >
      {title && (
        <h2 className="text-xl font-extrabold tracking-tight mb-5">{title}</h2>
      )}
      {children}
    </motion.section>
  );
}
export function PageTitle({ title, subtitle }) {
  return (
    <div>
      <span className="px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase tracking-widest">
        PlaceIQ / Placement intelligence
      </span>
      <h1 className="text-3xl md:text-5xl font-extrabold tracking-tight mt-4">
        {title}
      </h1>
      {subtitle && (
        <p className="text-stone-500 mt-3 max-w-3xl whitespace-pre-line leading-relaxed">
          {subtitle}
        </p>
      )}
    </div>
  );
}
export function State({ loading, error }) {
  if (loading)
    return (
      <Card>
        <div className="animate-pulse space-y-5" aria-label="Loading">
          <div className="h-7 w-1/2 bg-stone-200 rounded" />
          <div className="h-24 bg-stone-100 rounded-2xl" />
        </div>
      </Card>
    );
  if (error)
    return (
      <Card>
        <p role="alert" className="text-rose-700">
          {typeof error === "string" ? error : JSON.stringify(error)}
        </p>
        <button
          className={`${buttonClass} mt-4`}
          onClick={() => window.location.reload()}
        >
          Retry
        </button>
      </Card>
    );
  return null;
}
export function Metric({ label, value, detail, className = "" }) {
  const isText = typeof value === "string" && (value.length > 5 || isNaN(parseInt(value[0])));
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className={`bg-white rounded-[28px] p-6 border border-stone-200 shadow-sm flex flex-col justify-between h-full ${className}`}
    >
      <div>
        <p className="text-xs uppercase tracking-wider font-bold text-stone-500">
          {label}
        </p>
        <div className="h-5 mt-1" />
        <div className="mt-3">
          {isText ? (
            <p className="text-base font-bold text-stone-400 mt-1">
              {value}
            </p>
          ) : (
            <p className="text-4xl font-extrabold text-emerald-600 font-mono">
              {value ?? "Unavailable"}
            </p>
          )}
        </div>
        {detail && <p className="text-xs text-stone-500 mt-2 leading-relaxed">{detail}</p>}
      </div>
    </motion.div>
  );
}
export function EligibilityTable({ companies }) {
  if (!companies.length)
    return (
      <p className="text-stone-500">
        No company criteria have been imported yet.
      </p>
    );
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm text-left">
        <thead>
          <tr className="text-xs uppercase text-stone-500 border-b">
            <th className="p-3">Company / role</th>
            <th className="p-3">Track</th>
            <th className="p-3">Eligibility</th>
            <th className="p-3">Policy comparisons</th>
          </tr>
        </thead>
        <tbody>
          {companies.map((c) => (
            <tr key={c.id} className="border-b border-stone-100">
              <td className="p-3 font-bold">
                {c.company_name}
                <span className="block font-normal text-stone-500">
                  {c.role_name}
                </span>
              </td>
              <td className="p-3">{c.company_track}</td>
              <td className="p-3">
                <span
                  className={`rounded-full px-3 py-1 text-xs font-bold ${c.status === "ELIGIBLE" ? "bg-emerald-100 text-emerald-800" : c.status === "BLOCKED" ? "bg-amber-100 text-amber-800" : "bg-stone-100"}`}
                >
                  {c.status || "Criteria available"}
                </span>
              </td>
              <td className="p-3 space-y-1">
                {c.reasons?.map((r, i) => (
                  <p key={i}>
                    {r.factor.replaceAll("_", " ")}: {String(r.actual)};
                    requires {r.operator}{" "}
                    {Array.isArray(r.required)
                      ? r.required.join(", ")
                      : r.required}
                  </p>
                ))}
                {c.missing?.map((m) => (
                  <p key={m} className="text-stone-500">
                    Needs verification: {m}
                  </p>
                ))}
                {!c.status && c.criteria && (
                  <p>
                    CGPA minimum: {c.criteria.min_cgpa} / 10th minimum:{" "}
                    {c.criteria.min_10th}% / 12th minimum: {c.criteria.min_12th}
                    % / Maximum backlogs: {c.criteria.max_active_backlogs}
                  </p>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

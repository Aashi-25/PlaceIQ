import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import {
  Card,
  PageTitle,
  Metric,
  State,
  useResource,
  inputClass,
} from "../components/Placement";
import { TabSelector, SpringHoverCard, RollingNumber } from "../components/motion";
import { useAuth } from "../context/AuthContext";

const TRACK_TABS = [
  { id: "ALL", label: "All tracks" },
  { id: "SERVICE", label: "Service" },
  { id: "PRODUCT", label: "Product" },
  { id: "TECHNICAL", label: "Technical" },
];

const FACTOR_LABELS = {
  cgpa: "CGPA Cutoff",
  marks_10: "10th % Cutoff",
  marks_12: "12th % Cutoff",
  active_backlogs: "Active Backlogs",
  branch: "Branch Restriction",
  batch: "Batch Restriction",
};

function formatFactor(factor) {
  if (!factor) return "None";
  return FACTOR_LABELS[factor] || factor.replaceAll("_", " ");
}

function matchesTrack(company, track) {
  if (track === "ALL") return true;
  const current = (company.company_track || "").toUpperCase();
  const extraTrack = String(company.criteria?.additional_criteria?.track || "").toUpperCase();
  if (track === "TECHNICAL") {
    return (
      current === "TECHNICAL" ||
      extraTrack === "TECHNICAL" ||
      (current === "PRODUCT" &&
        /\b(technical|mts|sde|software|developer|engineer|architect|ml|data)\b/i.test(
          company.role_name || "",
        ))
    );
  }
  return current === track;
}

function matchesCriteriaFilter(company, filterKey) {
  const crit = company.criteria;
  if (filterKey === "ALL") return true;
  if (filterKey === "HAS_VISITS") return (company.visits?.length || 0) > 0;
  if (!crit) return false;
  switch (filterKey) {
    case "CGPA_LE_7":
      return crit.min_cgpa <= 7.0;
    case "CGPA_LE_8":
      return crit.min_cgpa <= 8.0;
    case "NO_BACKLOGS":
      return crit.max_active_backlogs === 0;
    case "ALLOWS_BACKLOGS":
      return crit.max_active_backlogs > 0;
    case "NO_BOARD_CUTOFF":
      return crit.min_10th === 0 && crit.min_12th === 0;
    case "OPEN_BRANCHES":
      return !crit.branches || crit.branches.length === 0;
    default:
      return true;
  }
}

function deadBacklogsValue(criteria) {
  if (!criteria?.additional_criteria) return null;
  const extra = criteria.additional_criteria;
  return extra.max_dead_backlogs ?? extra.dead_backlogs ?? null;
}

function SnapshotDiffBadge({ current, snapshot }) {
  if (!current || !snapshot) return null;
  const keys = ["min_cgpa", "min_10th", "min_12th", "max_active_backlogs"];
  const changed =
    keys.some((k) => current[k] !== snapshot[k]) ||
    JSON.stringify(current.branches || []) !== JSON.stringify(snapshot.branches || []) ||
    JSON.stringify(current.batches || []) !== JSON.stringify(snapshot.batches || []);
  if (!changed) {
    return (
      <span className="px-2.5 py-0.5 rounded-full bg-stone-100 text-stone-600 text-[10px] font-bold uppercase tracking-wider">
        Matches active rules
      </span>
    );
  }
  return (
    <span className="px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 border border-amber-200 text-[10px] font-bold uppercase tracking-wider">
      Differs from active criteria
    </span>
  );
}

function CohortTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const item = payload[0]?.payload;
  if (!item) return null;
  return (
    <div className="bg-white rounded-2xl border border-stone-200 shadow-lg p-3.5 text-xs space-y-1.5 max-w-xs">
      <p className="font-extrabold text-stone-900">
        {item.company_name} — {item.role_name}
      </p>
      <p className="text-stone-500 font-semibold">{item.company_track} Track</p>
      <div className="pt-1 space-y-0.5 font-mono">
        <p className="text-emerald-700 font-bold">Eligible: {item.eligible_count}</p>
        <p className="text-amber-700 font-bold">Blocked: {item.blocked_count}</p>
        {item.unknown_count > 0 && (
          <p className="text-stone-500">Unknown: {item.unknown_count}</p>
        )}
      </div>
      {item.primary_bottleneck && (
        <p className="text-[11px] text-stone-600 pt-1 border-t border-stone-100">
          Primary bottleneck: <strong>{formatFactor(item.primary_bottleneck)}</strong> (
          {item.primary_bottleneck_count})
        </p>
      )}
    </div>
  );
}

export default function Companies() {
  const { profile } = useAuth();
  const [search, setSearch] = useState("");
  const [track, setTrack] = useState("ALL");
  const [branch, setBranch] = useState("ALL");
  const [criteriaFilter, setCriteriaFilter] = useState("ALL");
  const [batch, setBatch] = useState("");
  const [expandedId, setExpandedId] = useState(null);

  const { data, loading, error } = useResource(
    `/api/companies/intelligence${batch ? `?batch=${batch}` : ""}`,
  );

  const companies = data?.companies || [];
  const availableBranches = data?.available_branches || [];
  const availableBatches = data?.available_batches || [];

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return companies.filter((c) => {
      if (!matchesTrack(c, track)) return false;
      if (branch !== "ALL") {
        const allowed = (c.criteria?.branches || []).map((b) => String(b).toUpperCase());
        if (allowed.length > 0 && !allowed.includes(branch)) return false;
      }
      if (!matchesCriteriaFilter(c, criteriaFilter)) return false;
      if (q) {
        const haystack = [
          c.company_name,
          c.role_name,
          c.company_track,
          ...(c.criteria?.branches || []),
          ...(c.criteria?.batches || []),
          c.primary_bottleneck || "",
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(q)) return false;
      }
      return true;
    });
  }, [companies, search, track, branch, criteriaFilter]);

  const summary = useMemo(() => {
    const withCohort = filtered.filter((c) => c.eligible_pct != null);
    const avgPct = withCohort.length
      ? Math.round(
          withCohort.reduce((acc, c) => acc + c.eligible_pct, 0) / withCohort.length,
        )
      : null;

    const factorTotals = {};
    for (const c of filtered) {
      for (const [factor, count] of Object.entries(c.reason_distribution || {})) {
        factorTotals[factor] = (factorTotals[factor] || 0) + count;
      }
    }
    const topEntry = Object.entries(factorTotals).sort((a, b) => b[1] - a[1])[0] || null;
    return {
      avgPct,
      topFactor: topEntry ? formatFactor(topEntry[0]) : "None",
      topCount: topEntry ? topEntry[1] : 0,
    };
  }, [filtered]);

  const chartData = useMemo(
    () =>
      filtered.slice(0, 15).map((c) => ({
        ...c,
        shortLabel:
          c.company_name.length > 14 ? `${c.company_name.slice(0, 12)}…` : c.company_name,
      })),
    [filtered],
  );

  const hasActiveFilters =
    search !== "" || track !== "ALL" || branch !== "ALL" || criteriaFilter !== "ALL" || batch !== "";

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <PageTitle
          title="Company Intelligence"
          subtitle="Evaluate active cutoff policies, cohort eligibility bottlenecks, and historical visit criteria snapshots across recruiters."
        />
        {profile?.role === "ADMIN" && (
          <Link
            to="/admin"
            className="px-5 py-2.5 rounded-full bg-stone-900 text-white text-xs font-bold uppercase tracking-wider hover:bg-emerald-700 transition-colors"
          >
            Manage criteria in Admin →
          </Link>
        )}
      </div>

      {/* Search & Filter Controls */}
      <Card>
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <TabSelector
              tabs={TRACK_TABS}
              activeTab={track}
              onChange={setTrack}
              layoutId="companyTrackFilter"
            />
            {hasActiveFilters && (
              <button
                type="button"
                onClick={() => {
                  setSearch("");
                  setTrack("ALL");
                  setBranch("ALL");
                  setCriteriaFilter("ALL");
                  setBatch("");
                }}
                className="text-xs font-bold text-emerald-700 hover:text-emerald-900 uppercase tracking-wider"
              >
                Reset filters
              </button>
            )}
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-stone-500 mb-1.5">
                Search companies
              </label>
              <input
                aria-label="Search companies"
                className={inputClass}
                placeholder="Company, role, or branch..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-stone-500 mb-1.5">
                Branch eligibility
              </label>
              <select
                aria-label="Filter by branch"
                className={inputClass}
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
              >
                <option value="ALL">All branches</option>
                {availableBranches.map((b) => (
                  <option key={b} value={b}>
                    Open to {b}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-stone-500 mb-1.5">
                Criteria filter
              </label>
              <select
                aria-label="Filter by criteria"
                className={inputClass}
                value={criteriaFilter}
                onChange={(e) => setCriteriaFilter(e.target.value)}
              >
                <option value="ALL">All criteria rules</option>
                <option value="CGPA_LE_7">Min CGPA ≤ 7.0</option>
                <option value="CGPA_LE_8">Min CGPA ≤ 8.0</option>
                <option value="NO_BACKLOGS">Zero active backlogs (0)</option>
                <option value="ALLOWS_BACKLOGS">Allows active backlogs (&gt; 0)</option>
                <option value="NO_BOARD_CUTOFF">No 10th / 12th cutoff (0%)</option>
                <option value="OPEN_BRANCHES">Open to all branches</option>
                <option value="HAS_VISITS">Has visit snapshots</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-stone-500 mb-1.5">
                Cohort batch
              </label>
              <select
                aria-label="Filter cohort batch"
                className={inputClass}
                value={batch}
                onChange={(e) => setBatch(e.target.value)}
              >
                <option value="">All graduating batches</option>
                {availableBatches.map((b) => (
                  <option key={b} value={b}>
                    Batch {b}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </Card>

      <State loading={loading} error={error} />

      {data && (
        <>
          {/* Summary KPI Row */}
          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-5">
            <Metric
              label="Matching opportunities"
              value={filtered.length}
              detail={`Showing ${filtered.length} of ${companies.length} configured roles`}
            />
            <Metric
              label="Cohort evaluated"
              value={data.cohort_size}
              detail={batch ? `Filtered to Batch ${batch}` : "All enrolled students in cohort"}
            />
            <Metric
              label="Avg. eligible share"
              value={summary.avgPct != null ? `${summary.avgPct}%` : "Unavailable"}
              detail="Mean deterministic cohort pass rate across matching companies"
            />
            <Metric
              label="Primary cohort bottleneck"
              value={summary.topFactor}
              detail={
                summary.topCount > 0
                  ? `${summary.topCount} student-company policy blocks`
                  : "No active policy blocks across visible companies"
              }
            />
          </div>

          {/* Recharts Cohort Eligibility Breakdown */}
          {filtered.length > 0 && data.cohort_size > 0 && (
            <Card title="Per-company cohort eligibility breakdown">
              <p className="text-xs text-stone-500 mb-5">
                Deterministic eligibility distribution across {data.cohort_size} students. Hover any bar to inspect the primary lockout bottleneck.
              </p>
              <div className="w-full h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={chartData}
                    margin={{ top: 8, right: 16, left: -12, bottom: 12 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" vertical={false} />
                    <XAxis
                      dataKey="shortLabel"
                      tick={{ fill: "#57534e", fontSize: 11, fontWeight: 600 }}
                      axisLine={{ stroke: "#d6d3d1" }}
                      tickLine={false}
                    />
                    <YAxis
                      tick={{ fill: "#78716c", fontSize: 11 }}
                      axisLine={false}
                      tickLine={false}
                      allowDecimals={false}
                    />
                    <Tooltip content={<CohortTooltip />} cursor={{ fill: "#fafaf9" }} />
                    <Legend wrapperStyle={{ fontSize: "12px", paddingTop: "8px" }} />
                    <Bar
                      dataKey="eligible_count"
                      name="Eligible"
                      stackId="cohort"
                      fill="#10b981"
                      radius={[0, 0, 4, 4]}
                    />
                    <Bar
                      dataKey="blocked_count"
                      name="Blocked"
                      stackId="cohort"
                      fill="#f59e0b"
                    />
                    <Bar
                      dataKey="unknown_count"
                      name="Unknown"
                      stackId="cohort"
                      fill="#a8a29e"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              {filtered.length > 15 && (
                <p className="text-[11px] text-stone-400 mt-3">
                  Chart shows the first 15 matching opportunities; all {filtered.length} companies appear below.
                </p>
              )}
            </Card>
          )}

          {/* Company Criteria & Snapshot Inspector */}
          <Card title="Company criteria">
            {!filtered.length ? (
              <div className="py-10 text-center space-y-2">
                <p className="text-stone-700 font-bold">
                  No companies match your current search or filters.
                </p>
                <p className="text-xs text-stone-500">
                  Try clearing one of the track, branch, or cutoff filters.
                </p>
              </div>
            ) : (
              <div className="space-y-5">
                {filtered.map((c) => {
                  const crit = c.criteria;
                  const deadBacklogs = deadBacklogsValue(crit);
                  const isExpanded = expandedId === c.id;
                  const total = c.cohort_total || 0;
                  const eligWidth = total ? (c.eligible_count / total) * 100 : 0;
                  const blockWidth = total ? (c.blocked_count / total) * 100 : 0;
                  const extraPairs = Object.entries(crit?.additional_criteria || {}).filter(
                    ([k]) => !["max_dead_backlogs", "dead_backlogs"].includes(k),
                  );

                  return (
                    <SpringHoverCard
                      key={c.id}
                      className="rounded-3xl border border-stone-200 bg-[#FAF6F0]/55 p-5 sm:p-6 space-y-4"
                    >
                      {/* Header */}
                      <div className="flex flex-wrap items-start justify-between gap-4">
                        <div>
                          <div className="flex flex-wrap items-center gap-2.5">
                            <h3 className="text-lg font-extrabold text-stone-900 tracking-tight">
                              {c.company_name}
                            </h3>
                            <span
                              className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider border ${
                                c.company_track === "PRODUCT"
                                  ? "bg-indigo-50 text-indigo-700 border-indigo-200"
                                  : "bg-emerald-50 text-emerald-700 border-emerald-200"
                              }`}
                            >
                              {c.company_track}
                            </span>
                            {c.snapshot_differs && (
                              <span className="px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 border border-amber-200 text-[10px] font-extrabold uppercase tracking-wider">
                                Snapshot drift detected
                              </span>
                            )}
                          </div>
                          <p className="text-sm text-stone-600 font-medium mt-0.5">
                            {c.role_name}
                          </p>
                        </div>

                        <div className="flex items-center gap-3">
                          <div className="text-right">
                            <p className="text-xs font-mono font-extrabold text-emerald-700">
                              <RollingNumber value={c.eligible_count} /> eligible
                              <span className="text-stone-400 mx-1.5">/</span>
                              <span className="text-amber-700">{c.blocked_count} blocked</span>
                            </p>
                            <p className="text-[11px] text-stone-500">
                              {c.eligible_pct != null
                                ? `${c.eligible_pct}% of ${total} students`
                                : "No students in cohort"}
                            </p>
                          </div>
                        </div>
                      </div>

                      {/* Cohort progress bar & primary bottleneck */}
                      {total > 0 && (
                        <div className="space-y-2">
                          <div className="h-2.5 w-full bg-stone-200 rounded-full overflow-hidden flex">
                            <div
                              className="h-full bg-emerald-500 transition-all duration-500"
                              style={{ width: `${eligWidth}%` }}
                              title={`Eligible: ${c.eligible_count}`}
                            />
                            <div
                              className="h-full bg-amber-500 transition-all duration-500"
                              style={{ width: `${blockWidth}%` }}
                              title={`Blocked: ${c.blocked_count}`}
                            />
                          </div>
                          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                            <div className="flex flex-wrap items-center gap-2">
                              {c.primary_bottleneck ? (
                                <span className="px-2.5 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-900 font-bold text-[11px]">
                                  Primary bottleneck: {formatFactor(c.primary_bottleneck)} (
                                  {c.primary_bottleneck_count} blocked)
                                </span>
                              ) : (
                                <span className="px-2.5 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 font-bold text-[11px]">
                                  No policy blocks in cohort
                                </span>
                              )}
                              {Object.entries(c.reason_distribution || {})
                                .slice(0, 4)
                                .map(([factor, count]) => (
                                  <span
                                    key={factor}
                                    className="px-2 py-0.5 rounded-lg bg-white border border-stone-200 text-[11px] text-stone-600 font-mono"
                                  >
                                    {factor.replaceAll("_", " ")}: {count}
                                  </span>
                                ))}
                            </div>
                          </div>
                        </div>
                      )}

                      {/* Active Cutoff Rules */}
                      {crit ? (
                        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 pt-2">
                          <div className="rounded-2xl bg-white border border-stone-200 p-3">
                            <p className="text-[10px] font-bold uppercase tracking-wider text-stone-400">
                              Min CGPA
                            </p>
                            <p className="text-base font-extrabold font-mono text-stone-900 mt-0.5">
                              {crit.min_cgpa}
                            </p>
                          </div>
                          <div className="rounded-2xl bg-white border border-stone-200 p-3">
                            <p className="text-[10px] font-bold uppercase tracking-wider text-stone-400">
                              10th Cutoff
                            </p>
                            <p className="text-base font-extrabold font-mono text-stone-900 mt-0.5">
                              {crit.min_10th}%
                            </p>
                          </div>
                          <div className="rounded-2xl bg-white border border-stone-200 p-3">
                            <p className="text-[10px] font-bold uppercase tracking-wider text-stone-400">
                              12th Cutoff
                            </p>
                            <p className="text-base font-extrabold font-mono text-stone-900 mt-0.5">
                              {crit.min_12th}%
                            </p>
                          </div>
                          <div className="rounded-2xl bg-white border border-stone-200 p-3">
                            <p className="text-[10px] font-bold uppercase tracking-wider text-stone-400">
                              Active Backlogs
                            </p>
                            <p className="text-base font-extrabold font-mono text-stone-900 mt-0.5">
                              ≤ {crit.max_active_backlogs}
                            </p>
                          </div>
                          <div className="rounded-2xl bg-white border border-stone-200 p-3">
                            <p className="text-[10px] font-bold uppercase tracking-wider text-stone-400">
                              Dead Backlogs
                            </p>
                            <p className="text-sm font-bold font-mono text-stone-700 mt-1">
                              {deadBacklogs != null ? `≤ ${deadBacklogs}` : "Not specified"}
                            </p>
                          </div>
                          <div className="rounded-2xl bg-white border border-stone-200 p-3">
                            <p className="text-[10px] font-bold uppercase tracking-wider text-stone-400">
                              Branches / Batches
                            </p>
                            <p className="text-xs font-bold text-stone-800 mt-1 truncate">
                              {crit.branches?.length ? crit.branches.join(", ") : "All branches"}
                            </p>
                            <p className="text-[11px] text-stone-500 truncate">
                              {crit.batches?.length ? crit.batches.join(", ") : "All batches"}
                            </p>
                          </div>
                        </div>
                      ) : (
                        <p className="text-xs text-stone-500 italic">
                          No active cutoff rules configured yet.
                        </p>
                      )}

                      {extraPairs.length > 0 && (
                        <div className="flex flex-wrap gap-2 text-[11px]">
                          {extraPairs.map(([k, v]) => (
                            <span
                              key={k}
                              className="px-2.5 py-1 rounded-full bg-white border border-stone-200 text-stone-600"
                            >
                              <strong className="text-stone-800">{k.replaceAll("_", " ")}:</strong>{" "}
                              {typeof v === "object" ? JSON.stringify(v) : String(v)}
                            </span>
                          ))}
                        </div>
                      )}

                      {/* Historical Visit Criteria Snapshots Toggle */}
                      <div className="pt-2 border-t border-stone-200/80 flex items-center justify-between">
                        <button
                          type="button"
                          onClick={() => setExpandedId(isExpanded ? null : c.id)}
                          className="text-xs font-bold text-emerald-700 hover:text-emerald-900 transition-colors"
                        >
                          {isExpanded
                            ? "Hide historical visit snapshots ↑"
                            : `View historical visit snapshots (${c.visits?.length || 0}) ↓`}
                        </button>
                        {c.visits?.length > 0 && (
                          <span className="text-[11px] text-stone-400 font-mono">
                            Latest visit: {c.visits[0].visit_date} ({c.visits[0].academic_year})
                          </span>
                        )}
                      </div>

                      <AnimatePresence>
                        {isExpanded && (
                          <motion.div
                            initial={{ opacity: 0, height: 0 }}
                            animate={{ opacity: 1, height: "auto" }}
                            exit={{ opacity: 0, height: 0 }}
                            className="overflow-hidden"
                          >
                            <div className="pt-3 space-y-3">
                              {!c.visits?.length ? (
                                <p className="text-xs text-stone-500 bg-white rounded-2xl border border-stone-200 p-4">
                                  No historical campus visits recorded for this role yet. Visit snapshots are frozen automatically when company visits are imported.
                                </p>
                              ) : (
                                c.visits.map((v) => {
                                  const snap = v.criteria_snapshot || {};
                                  const snapDead =
                                    snap.additional_criteria?.max_dead_backlogs ??
                                    snap.additional_criteria?.dead_backlogs ??
                                    null;
                                  return (
                                    <div
                                      key={v.id}
                                      className="rounded-2xl bg-white border border-stone-200 p-4 space-y-2"
                                    >
                                      <div className="flex flex-wrap items-center justify-between gap-2">
                                        <p className="text-xs font-extrabold text-stone-900 font-mono">
                                          Visit {v.visit_date} • AY {v.academic_year}
                                        </p>
                                        <SnapshotDiffBadge current={crit} snapshot={snap} />
                                      </div>
                                      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2 text-xs text-stone-600">
                                        <span>
                                          CGPA: <strong className="text-stone-900">{snap.min_cgpa ?? "—"}</strong>
                                        </span>
                                        <span>
                                          10th: <strong className="text-stone-900">{snap.min_10th != null ? `${snap.min_10th}%` : "—"}</strong>
                                        </span>
                                        <span>
                                          12th: <strong className="text-stone-900">{snap.min_12th != null ? `${snap.min_12th}%` : "—"}</strong>
                                        </span>
                                        <span>
                                          Active backlogs: <strong className="text-stone-900">≤ {snap.max_active_backlogs ?? "—"}</strong>
                                        </span>
                                        <span>
                                          Dead backlogs: <strong className="text-stone-900">{snapDead != null ? `≤ ${snapDead}` : "Not specified"}</strong>
                                        </span>
                                        <span>
                                          Branches:{" "}
                                          <strong className="text-stone-900">
                                            {snap.branches?.length ? snap.branches.join(", ") : "All"}
                                          </strong>
                                        </span>
                                      </div>
                                    </div>
                                  );
                                })
                              )}
                            </div>
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </SpringHoverCard>
                  );
                })}
              </div>
            )}
          </Card>
        </>
      )}
    </div>
  );
}

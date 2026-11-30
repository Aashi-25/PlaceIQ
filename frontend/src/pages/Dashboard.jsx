import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Card,
  PageTitle,
  Metric,
  State,
  useResource,
  inputClass,
} from "../components/Placement";
import { Badge, Button, EmptyState } from "../components/ui";
import { TabSelector } from "../components/motion";

export default function Dashboard() {
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [batch, setBatch] = useState("");
  const { data, loading, error } = useResource(
    `/api/tpc/dashboard${batch ? `?batch=${batch}` : ""}`,
  );

  const students =
    data?.students.filter(
      (s) =>
        `${s.name} ${s.branch} ${s.batch}`
          .toLowerCase()
          .includes(search.toLowerCase()) &&
        (filter === "all" ||
          (filter === "eligible"
            ? s.eligible_companies > 0
            : s.blocked_companies > 0)),
    ) || [];

  return (
    <div className="space-y-6 sm:space-y-8">
      <PageTitle
        title="Placement Command Center"
        eyebrow="TPC Cohort Intelligence"
        subtitle="Understand policy restrictions, track recruitment stages, and focus targeted student support."
        action={
          <div className="w-44">
            <label className="block text-[10px] font-semibold uppercase tracking-wider text-stone-500 mb-1">
              Batch Filter
            </label>
            <input
              aria-label="Batch filter"
              type="number"
              min="1900"
              max="2200"
              value={batch}
              onChange={(e) => setBatch(e.target.value)}
              placeholder="All batches"
              className={`${inputClass} font-mono tabular-nums py-2`}
            />
          </div>
        }
      />

      <State loading={loading} error={error} />

      {data && (
        <>
          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <Metric label="Total students" value={data.total_students} />
            <Metric
              label="Campus eligible"
              value={data.eligible_students}
              detail="Eligible for at least one company-role opportunity"
              badge={<Badge variant="eligible" size="sm">Cleared &ge;1</Badge>}
            />
            <Metric
              label="Eligibility restricted"
              value={data.eligibility_locked}
              detail="Blocked from at least one opportunity; may qualify elsewhere"
              badge={<Badge variant="warning" size="sm">Partial Lock</Badge>}
            />
            <Metric
              label="Needs verification"
              value={data.unknown_students}
              detail="Missing academic fields or manual criteria check"
              badge={<Badge variant="neutral" size="sm">Pending</Badge>}
            />
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <Card title="Recorded recruitment funnel" subtitle={data.funnel_note}>
              {!data.funnel.length ? (
                <EmptyState
                  title="No historical rounds imported yet"
                  description="Upload OA and recruitment-round CSV sheets to populate cohort conversion rates."
                />
              ) : (
                <div className="divide-y divide-[#EFE7DA]">
                  {data.funnel.map((stage) => {
                    const pct = stage.appeared
                      ? Math.round((stage.cleared / stage.appeared) * 100)
                      : 0;
                    return (
                      <div
                        key={`${stage.round_order}-${stage.round_name}`}
                        className="py-3.5 first:pt-0 last:pb-0"
                      >
                        <div className="flex items-center justify-between gap-3 text-sm">
                          <span className="font-semibold text-stone-900">
                            {stage.round_name}
                          </span>
                          <span className="font-mono tabular-nums text-xs font-semibold text-[#1B4332]">
                            {stage.cleared} cleared / {stage.appeared} appeared ({pct}%)
                          </span>
                        </div>
                        <div className="h-2 bg-[#EFE7DA] rounded-full mt-2 overflow-hidden">
                          <div
                            className="h-full bg-[#1B4332] rounded-full transition-all duration-500"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <p className="text-[11px] font-mono tabular-nums text-stone-500 mt-1.5">
                          {stage.not_cleared} not cleared · {stage.absent} absent
                        </p>
                      </div>
                    );
                  })}
                </div>
              )}
            </Card>

            <Card
              title="Batch eligibility bottlenecks"
              subtitle="Student-opportunity lockouts grouped by restricting policy rule."
            >
              {Object.entries(data.bottlenecks).length ? (
                <div className="divide-y divide-[#EFE7DA]">
                  {Object.entries(data.bottlenecks)
                    .sort((a, b) => b[1] - a[1])
                    .map(([factor, count]) => (
                      <div
                        key={factor}
                        className="flex items-center justify-between py-3.5 first:pt-0 last:pb-0 text-sm"
                      >
                        <span className="capitalize font-medium text-stone-800">
                          {factor.replaceAll("_", " ")}
                        </span>
                        <Badge
                          variant="warning"
                          size="md"
                          className="font-mono tabular-nums"
                        >
                          {count} locks
                        </Badge>
                      </div>
                    ))}
                </div>
              ) : (
                <EmptyState
                  title="No recorded policy blocks"
                  description="All evaluated students currently clear active company cutoffs."
                />
              )}
            </Card>
          </div>

          <Card variant="tinted" title="OA, technical and track readiness">
            <p className="text-xs sm:text-sm text-stone-600 leading-relaxed">
              {data.readiness.message} Service/product track scores and stage bottleneck diagnostics
              are visible on individual candidate profiles when supported by verified evidence.
            </p>
          </Card>

          <Card
            title="Student placement directory"
            action={
              <Badge variant="neutral" size="sm" className="font-mono tabular-nums">
                {students.length} students
              </Badge>
            }
          >
            <div className="flex flex-wrap items-center justify-between gap-4 mb-5">
              <input
                aria-label="Search students"
                className={`${inputClass} sm:max-w-xs`}
                placeholder="Search name, branch or batch..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <TabSelector
                tabs={[
                  { id: "all", label: "All" },
                  { id: "eligible", label: "Eligible" },
                  { id: "blocked", label: "Restricted" },
                ]}
                activeTab={filter}
                onChange={setFilter}
                layoutId="placementFilter"
                activeColor="bg-[#1B4332] text-[#FAF6F0]"
              />
            </div>

            {students.length ? (
              <div className="overflow-x-auto max-h-[540px] rounded-xl border border-[#E7DFD3]">
                <table className="w-full text-sm text-left border-collapse">
                  <thead className="sticky top-0 z-10 bg-[#F3ECE1] border-b border-[#E3D8C8]">
                    <tr className="text-[11px] uppercase tracking-wider font-semibold text-stone-600">
                      <th className="py-3 px-4">Student</th>
                      <th className="py-3 px-4">Branch / Batch</th>
                      <th className="py-3 px-4">Eligible</th>
                      <th className="py-3 px-4">Blocked</th>
                      <th className="py-3 px-4">Lockout</th>
                      <th className="py-3 px-4 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EFE7DA] bg-[#FFFDF9]">
                    {students.map((s) => (
                      <tr
                        key={s.id}
                        className="hover:bg-[#FAF6F0]/85 transition-colors"
                      >
                        <td className="py-3.5 px-4 font-semibold text-stone-900">
                          {s.name}
                        </td>
                        <td className="py-3.5 px-4 text-xs text-stone-600 font-mono tabular-nums">
                          {s.branch || "Unknown"} · {s.batch || "—"}
                        </td>
                        <td className="py-3.5 px-4 font-mono tabular-nums font-semibold text-[#1B4332]">
                          {s.eligible_companies}
                        </td>
                        <td className="py-3.5 px-4 font-mono tabular-nums font-semibold text-rose-700">
                          {s.blocked_companies}
                        </td>
                        <td className="py-3.5 px-4">
                          {s.lockout_index == null ? (
                            <Badge variant="neutral" size="sm">
                              No criteria
                            </Badge>
                          ) : (
                            <Badge
                              variant={
                                s.lockout_index <= 25
                                  ? "eligible"
                                  : s.lockout_index <= 60
                                    ? "warning"
                                    : "blocked"
                              }
                              size="sm"
                              className="font-mono tabular-nums"
                            >
                              {s.lockout_index}%{s.is_complete ? "" : " partial"}
                            </Badge>
                          )}
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          <Link to={`/students/${s.id}`}>
                            <Button variant="ghost" size="sm" className="text-[#1B4332]">
                              Diagnosis →
                            </Button>
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <EmptyState
                title="No students match."
                description="Import student master data or clear your search/status filter."
              />
            )}
          </Card>
        </>
      )}
    </div>
  );
}

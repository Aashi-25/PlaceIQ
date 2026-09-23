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
import { TabSelector } from "../components/motion";
export default function Dashboard() {
  const [search, setSearch] = useState(""),
    [filter, setFilter] = useState("all"),
    [batch, setBatch] = useState("");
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
    <div className="space-y-8">
      <PageTitle
        title="Placement Command Center"
        subtitle="Understand policy restrictions, track recruitment stages and focus student support."
      />
      <label className="block max-w-xs text-sm">
        Batch filter
        <input
          aria-label="Batch filter"
          type="number"
          min="1900"
          max="2200"
          value={batch}
          onChange={(e) => setBatch(e.target.value)}
          placeholder="All batches"
          className={`${inputClass} mt-2`}
        />
      </label>
      <State loading={loading} error={error} />
      {data && (
        <>
          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-5">
            <Metric label="Total students" value={data.total_students} />
            <Metric
              label="Campus eligible"
              value={data.eligible_students}
              detail="Eligible for at least one company-role opportunity"
            />
            <Metric
              label="Eligibility restricted"
              value={data.eligibility_locked}
              detail="Blocked from at least one opportunity; may still be eligible elsewhere"
            />
            <Metric
              label="Needs verification"
              value={data.unknown_students}
              detail="Missing data or additional criteria"
            />
          </div>
          <div className="grid lg:grid-cols-2 gap-6">
            <Card title="Recorded recruitment funnel">
              <p className="text-sm text-stone-500 mb-5">{data.funnel_note}</p>
              {!data.funnel.length ? (
                <p>No historical rounds imported yet.</p>
              ) : (
                data.funnel.map((stage) => (
                  <div
                    key={`${stage.round_order}-${stage.round_name}`}
                    className="py-4 border-b border-stone-100"
                  >
                    <div className="flex justify-between font-bold">
                      <span>{stage.round_name}</span>
                      <span>
                        {stage.cleared} cleared / {stage.appeared} appeared
                      </span>
                    </div>
                    <div className="h-2 bg-stone-100 rounded-full mt-3">
                      <div
                        className="h-2 bg-emerald-500 rounded-full"
                        style={{
                          width: `${stage.appeared ? (stage.cleared / stage.appeared) * 100 : 0}%`,
                        }}
                      />
                    </div>
                    <p className="text-xs text-stone-500 mt-2">
                      {stage.not_cleared} not cleared / {stage.absent} absent
                    </p>
                  </div>
                ))
              )}
            </Card>
            <Card title="Batch eligibility bottlenecks">
              {Object.entries(data.bottlenecks).length ? (
                Object.entries(data.bottlenecks)
                  .sort((a, b) => b[1] - a[1])
                  .map(([factor, count]) => (
                    <div
                      key={factor}
                      className="flex justify-between py-4 border-b border-stone-100"
                    >
                      <span>{factor.replaceAll("_", " ")}</span>
                      <strong>{count}</strong>
                    </div>
                  ))
              ) : (
                <p>No recorded policy blocks.</p>
              )}
              <p className="text-xs text-stone-500 mt-4">
                Counts are student-opportunity restrictions. One opportunity can
                have multiple causes.
              </p>
            </Card>
          </div>
          <Card title="OA, technical and track readiness">
            <p className="text-stone-500">
              {data.readiness.message} Service/product scores and stage
              bottleneck predictions will appear when supported by validated
              models.
            </p>
          </Card>
          <Card title="Student placement directory">
            <div className="flex flex-wrap gap-4 mb-6">
              <input
                aria-label="Search students"
                className={`${inputClass} sm:max-w-xs`}
                placeholder="Search name, branch or batch"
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
              />
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead>
                  <tr className="text-xs uppercase text-stone-500 border-b">
                    {[
                      "Student",
                      "Branch / batch",
                      "Eligible",
                      "Blocked",
                      "Lockout",
                      "",
                    ].map((h, i) => (
                      <th className="p-3" key={i}>
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {students.map((s) => (
                    <tr
                      key={s.id}
                      className="border-b border-stone-100 hover:bg-stone-50"
                    >
                      <td className="p-3 font-bold">{s.name}</td>
                      <td className="p-3">
                        {s.branch || "Unknown"} / {s.batch || "Unknown"}
                      </td>
                      <td className="p-3">{s.eligible_companies}</td>
                      <td className="p-3">{s.blocked_companies}</td>
                      <td className="p-3">
                        {s.lockout_index == null
                          ? "No criteria"
                          : `${s.lockout_index}%${s.is_complete ? "" : " (partial)"}`}
                      </td>
                      <td className="p-3">
                        <Link
                          className="font-bold text-emerald-700"
                          to={`/students/${s.id}`}
                        >
                          Diagnosis
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!students.length && (
                <p className="py-8 text-center text-stone-500">
                  No students match. Import student master data to begin.
                </p>
              )}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}

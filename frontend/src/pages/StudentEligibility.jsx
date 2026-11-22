import { useState } from "react";
import { Link } from "react-router-dom";
import { Card, PageTitle, EligibilityTable, State, useResource, inputClass } from "../components/Placement";

export default function StudentEligibility() {
  const { data, loading, error } = useResource("/api/student/eligibility");
  const [filter, setFilter] = useState("All");

  const companies =
    data?.companies.filter(
      (c) =>
        filter === "All" ||
        (filter === "Eligible"
          ? c.status === "ELIGIBLE"
          : filter === "Restricted"
          ? c.status === "BLOCKED"
          : c.company_track === filter.toUpperCase())
    ) || [];

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageTitle
          title="My Placement Eligibility & Policy Clearance"
          subtitle="Official Gate 1 academic & branch policy comparisons for your BPIT student record."
        />
        <Link
          to="/student/companies"
          className="px-4 py-2.5 rounded-2xl bg-stone-900 text-white hover:bg-emerald-800 text-xs font-bold shadow-md transition-all"
        >
          View BPIT POD Drives Catalog →
        </Link>
      </div>

      <State loading={loading} error={error} />

      {data && (
        <Card title="Company Eligibility Matrix">
          <div className="flex flex-wrap items-center justify-between gap-4 my-4">
            <label className="text-xs font-bold text-stone-600 flex items-center gap-2">
              <span>Filter opportunities:</span>
              <select
                className={`${inputClass} !my-0 !w-auto text-xs`}
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              >
                {["All", "Eligible", "Restricted", "Service", "Product"].map((x) => (
                  <option key={x} value={x}>
                    {x}
                  </option>
                ))}
              </select>
            </label>

            <span className="text-xs font-semibold text-stone-500">
              Showing {companies.length} of {data.companies.length} companies
            </span>
          </div>

          <EligibilityTable companies={companies} />
        </Card>
      )}
    </div>
  );
}

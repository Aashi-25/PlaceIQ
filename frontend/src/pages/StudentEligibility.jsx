import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Card,
  EligibilityTable,
  PageTitle,
  State,
  inputClass,
  useResource,
} from "../components/Placement";
import { Badge, Button, EmptyState } from "../components/ui";

export default function StudentEligibility() {
  const { data, loading, error } = useResource("/api/student/eligibility");
  const [status, setStatus] = useState("ALL");
  const [track, setTrack] = useState("ALL");
  const [search, setSearch] = useState("");

  const companies = data?.companies || [];
  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return companies.filter((c) => {
      if (status !== "ALL" && c.status !== status) return false;
      if (track !== "ALL" && c.company_track !== track) return false;
      if (
        q &&
        !c.company_name.toLowerCase().includes(q) &&
        !c.role_name.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [companies, status, track, search]);

  const counts = useMemo(() => {
    const eligible = companies.filter((c) => c.status === "ELIGIBLE").length;
    const blocked = companies.filter((c) => c.status === "BLOCKED").length;
    const unknown = companies.length - eligible - blocked;
    return { total: companies.length, eligible, blocked, unknown };
  }, [companies]);

  return (
    <div className="space-y-6 sm:space-y-8">
      <PageTitle
        title="My Company Eligibility"
        eyebrow="Gate 1 · Deterministic Rules"
        subtitle="Transparent comparison of your academic record against every campus recruiter policy."
        action={
          <Link to="/student/companies">
            <Button variant="secondary" size="sm">
              Browse Campus Drives (POD) →
            </Button>
          </Link>
        }
      />

      <State loading={loading} error={error} />

      {data && (
        <>
          <div className="grid sm:grid-cols-3 gap-4">
            <Card className="p-4 sm:p-5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                Eligible Drives
              </span>
              <p className="text-3xl font-bold font-mono tabular-nums text-[#1B4332] mt-2">
                {counts.eligible}{" "}
                <span className="text-sm font-normal text-stone-400">/ {counts.total}</span>
              </p>
            </Card>
            <Card className="p-4 sm:p-5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                Blocked by Policy
              </span>
              <p className="text-3xl font-bold font-mono tabular-nums text-rose-700 mt-2">
                {counts.blocked}
              </p>
            </Card>
            <Card className="p-4 sm:p-5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                Verification Needed
              </span>
              <p className="text-3xl font-bold font-mono tabular-nums text-amber-700 mt-2">
                {counts.unknown}
              </p>
            </Card>
          </div>

          <Card
            title="Rule-by-Rule Policy Matrix"
            action={
              <Badge variant="neutral" size="sm" className="font-mono tabular-nums">
                Showing {filtered.length} of {counts.total}
              </Badge>
            }
          >
            <div className="grid md:grid-cols-3 gap-3 mb-5">
              <input
                type="text"
                aria-label="Search eligible companies"
                placeholder="Search company or role..."
                className={inputClass}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <select
                aria-label="Filter by eligibility status"
                className={inputClass}
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                <option value="ALL">All eligibility statuses</option>
                <option value="ELIGIBLE">Eligible only</option>
                <option value="BLOCKED">Blocked only</option>
              </select>
              <select
                aria-label="Filter by hiring track"
                className={inputClass}
                value={track}
                onChange={(e) => setTrack(e.target.value)}
              >
                <option value="ALL">All tracks</option>
                <option value="PRODUCT">Product track</option>
                <option value="SERVICE">Service track</option>
                <option value="TECHNICAL">Technical track</option>
              </select>
            </div>

            {filtered.length > 0 ? (
              <EligibilityTable companies={filtered} />
            ) : (
              <EmptyState
                title="No drives match your filters"
                description="Reset the search or track filter to view all evaluated campus policies."
                actionLabel="Reset filters"
                onAction={() => {
                  setStatus("ALL");
                  setTrack("ALL");
                  setSearch("");
                }}
              />
            )}
          </Card>
        </>
      )}
    </div>
  );
}

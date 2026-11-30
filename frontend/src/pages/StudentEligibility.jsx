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
import { RollingNumber, TabSelector } from "../components/motion";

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
        title="Companies You Can Apply To"
        eyebrow="1. Eligibility Check"
        subtitle="See exactly how your CGPA, 10th/12th marks, branch, and backlogs match each company's rules."
        action={
          <Link to="/student/companies">
            <Button variant="secondary" size="sm">
              Browse Campus Drives →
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
                You Qualify For
              </span>
              <p className="text-3xl font-bold font-mono tabular-nums text-[#1B4332] mt-2">
                <RollingNumber value={counts.eligible} />{" "}
                <span className="text-sm font-normal text-stone-400">/ {counts.total}</span>
              </p>
            </Card>
            <Card className="p-4 sm:p-5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                Blocked by Cutoffs
              </span>
              <p className="text-3xl font-bold font-mono tabular-nums text-rose-700 mt-2">
                <RollingNumber value={counts.blocked} />
              </p>
            </Card>
            <Card className="p-4 sm:p-5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                Needs Review
              </span>
              <p className="text-3xl font-bold font-mono tabular-nums text-amber-700 mt-2">
                <RollingNumber value={counts.unknown} />
              </p>
            </Card>
          </div>

          <Card
            title="Company Rules Breakdown"
            action={
              <TabSelector
                tabs={[
                  { id: "ALL", label: "All", count: counts.total },
                  { id: "ELIGIBLE", label: "Eligible", count: counts.eligible },
                  { id: "BLOCKED", label: "Blocked", count: counts.blocked },
                ]}
                activeTab={status}
                onChange={setStatus}
                layoutId="studentEligibilityStatusTab"
                activeColor="bg-[#1B4332] text-[#FAF6F0]"
              />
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

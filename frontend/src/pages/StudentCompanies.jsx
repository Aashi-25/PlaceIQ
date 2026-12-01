import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import { useResource, PageTitle, State } from "../components/Placement";
import { Badge, Button, Card, EmptyState } from "../components/ui";
import { TabSelector } from "../components/motion";

export default function StudentCompanies() {
  const { data: eligibilityData, loading, error } = useResource("/api/student/eligibility");
  const [filterEligibility, setFilterEligibility] = useState("ALL");
  const [searchTerm, setSearchTerm] = useState("");
  const [expandedId, setExpandedId] = useState(null);

  const companies = eligibilityData?.companies || [];

  const isCompanyEligible = (c) => c.status === "ELIGIBLE";
  const isCompanyBlocked = (c) => c.status === "BLOCKED";
  const isCompanyNeedsVerification = (c) => c.status !== "ELIGIBLE" && c.status !== "BLOCKED";

  const filteredRoles = useMemo(() => {
    const q = searchTerm.toLowerCase();
    return companies.filter((c) => {
      const matchesElig =
        filterEligibility === "ALL" ||
        (filterEligibility === "ELIGIBLE" && isCompanyEligible(c)) ||
        (filterEligibility === "BLOCKED" && isCompanyBlocked(c)) ||
        (filterEligibility === "UNKNOWN" && isCompanyNeedsVerification(c));
      const matchesSearch =
        !q ||
        c.company_name.toLowerCase().includes(q) ||
        c.role_name.toLowerCase().includes(q);
      return matchesElig && matchesSearch;
    });
  }, [companies, filterEligibility, searchTerm]);

  const groupedCompanies = useMemo(() => {
    const groups = new Map();
    for (const role of filteredRoles) {
      const key = (role.company_name || "Unknown Company").trim();
      if (!groups.has(key)) {
        groups.set(key, { company_name: key, roles: [] });
      }
      groups.get(key).roles.push(role);
    }
    return Array.from(groups.values());
  }, [filteredRoles]);

  const counts = useMemo(() => {
    const uniqueCompanies = new Set(companies.map((c) => (c.company_name || "").trim())).size;
    const totalRoles = companies.length;
    const eligibleRoles = companies.filter((c) => isCompanyEligible(c)).length;
    return { uniqueCompanies, totalRoles, eligibleRoles };
  }, [companies]);

  return (
    <div className="space-y-6">
      <PageTitle
        title="Companies & Roles"
        eyebrow="Visiting Companies"
        subtitle="Explore each visiting company and the specific roles you qualify for based on academic & branch rules."
        action={
          <div className="flex items-center gap-3 bg-[#FFFDF9] px-3.5 py-2 rounded-xl border border-[#E7DFD3] font-mono tabular-nums text-xs">
            <span className="text-stone-500 uppercase tracking-wider font-sans text-[10px] font-semibold">
              {counts.uniqueCompanies} Companies
            </span>
            <span className="text-stone-300">·</span>
            <span className="font-bold text-[#1B4332]">
              {counts.eligibleRoles} / {counts.totalRoles} Eligible Roles
            </span>
          </div>
        }
      />

      <State loading={loading} error={error} />

      {!loading && !error && (
        <>
          {/* Sticky Search & Filter Bar */}
          <Card className="sticky top-16 z-10 p-4 sm:p-4 backdrop-blur-md bg-[#FFFDF9]/95">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2.5">
                <TabSelector
                  tabs={[
                    { id: "ALL", label: "All Companies & Roles" },
                    { id: "ELIGIBLE", label: "Eligible Roles" },
                    { id: "UNKNOWN", label: "Needs Verification" },
                    { id: "BLOCKED", label: "Blocked" },
                  ]}
                  activeTab={filterEligibility}
                  onChange={setFilterEligibility}
                  layoutId="studentCompaniesEligTab"
                  activeColor="bg-stone-900 text-white"
                />
              </div>

              <div className="w-full lg:w-72">
                <input
                  type="text"
                  placeholder="Search company or role..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full text-xs px-3.5 py-2.5 rounded-xl border border-[#DDD3C4] bg-[#FAF6F0] placeholder-stone-400 focus:outline-none focus:border-emerald-600 transition-colors"
                />
              </div>
            </div>
          </Card>

          {groupedCompanies.length === 0 ? (
            <EmptyState
              title="No matching companies or roles"
              description="Adjust your eligibility filter or search term to view other visiting companies."
              actionLabel="Show all companies & roles"
              onAction={() => {
                setFilterEligibility("ALL");
                setSearchTerm("");
              }}
            />
          ) : (
            <div className="grid md:grid-cols-2 gap-5">
              {groupedCompanies.map((group) => {
                const eligibleInCompany = group.roles.filter((r) => isCompanyEligible(r)).length;

                return (
                  <motion.div
                    key={group.company_name}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="h-full"
                  >
                    <Card
                      variant="interactive"
                      className={`flex flex-col gap-4 h-full ${
                        eligibleInCompany > 0 ? "border-[#BBD4C3]" : ""
                      }`}
                    >
                      {/* Company Header */}
                      <div className="flex items-start justify-between gap-3 pb-3 border-b border-[#EFE7DA]">
                        <div>
                          <span className="text-[10px] uppercase font-semibold text-stone-400 tracking-wider block">
                            Company
                          </span>
                          <h3 className="text-base sm:text-lg font-bold text-stone-900 leading-snug">
                            {group.company_name}
                          </h3>
                        </div>
                        <div className="flex flex-wrap items-center justify-end gap-1.5 shrink-0">
                          <Badge variant="neutral" size="sm">
                            {group.roles.length} {group.roles.length === 1 ? "Role" : "Roles"}
                          </Badge>
                          {eligibleInCompany > 0 && (
                            <Badge variant="eligible" dot size="sm">
                              {eligibleInCompany} Eligible
                            </Badge>
                          )}
                        </div>
                      </div>

                      {/* Roles under this Company */}
                      <div className="space-y-3.5">
                        {group.roles.map((c) => {
                          const crit = c.criteria || {};
                          const addl = crit.additional_criteria || {};
                          const isEligible = isCompanyEligible(c);
                          const isBlocked = isCompanyBlocked(c);
                          const missing = c.missing || [];
                          const packageLpa = addl.package_lpa;
                          const stipend = addl.stipend;
                          const location = addl.location;
                          const rounds = addl.rounds || [];
                          const branches = crit.branches || [];
                          const reasons = c.reasons || [];
                          const isExpanded = expandedId === c.id;

                          return (
                            <div
                              key={c.id}
                              className={`p-4 rounded-2xl border space-y-3 ${
                                isEligible
                                  ? "bg-[#E7F0EA]/35 border-[#BBD4C3]"
                                  : "bg-[#FAF6F0]/80 border-[#E7DFD3]"
                              }`}
                            >
                              <div className="flex items-start justify-between gap-2">
                                <div>
                                  <span className="text-[10px] uppercase font-semibold text-stone-400 tracking-wider block">
                                    Role
                                  </span>
                                  <p className="text-sm font-bold text-stone-900">
                                    {c.role_name}
                                  </p>
                                </div>
                                <Badge
                                  variant={isEligible ? "eligible" : isBlocked ? "blocked" : "warning"}
                                  dot
                                  size="sm"
                                >
                                  {isEligible ? "Eligible" : isBlocked ? "Blocked" : "Needs Verification"}
                                </Badge>
                              </div>

                              <div className="p-3 rounded-xl bg-[#FFFDF9] border border-[#E7DFD3] flex items-center justify-between gap-2">
                                <div>
                                  <span className="text-[10px] uppercase font-semibold text-stone-400 tracking-wider block">
                                    Compensation
                                  </span>
                                  <span className="text-sm font-bold font-mono tabular-nums text-stone-900">
                                    {packageLpa ? `${packageLpa} LPA` : "As per Industry"}
                                  </span>
                                </div>
                                {stipend && (
                                  <div className="text-right">
                                    <span className="text-[10px] uppercase font-semibold text-stone-400 tracking-wider block">
                                      Stipend
                                    </span>
                                    <span className="text-xs font-bold font-mono tabular-nums text-[#1B4332]">
                                      ₹{Number(stipend).toLocaleString()}/mo
                                    </span>
                                  </div>
                                )}
                              </div>

                              <div className="space-y-2 text-xs text-stone-600">
                                {location && (
                                  <div className="flex items-center justify-between">
                                    <span className="text-stone-400">Location</span>
                                    <span className="font-medium text-stone-800">{location}</span>
                                  </div>
                                )}

                                <div className="flex items-center justify-between">
                                  <span className="text-stone-400">Min CGPA / 10th / 12th</span>
                                  <span className="font-mono tabular-nums font-semibold text-stone-800">
                                    {crit.min_cgpa ?? "—"} · {crit.min_10th ?? "—"}% · {crit.min_12th ?? "—"}%
                                  </span>
                                </div>

                                <div className="flex items-start justify-between gap-2">
                                  <span className="text-stone-400 shrink-0">Branches</span>
                                  <div className="flex flex-wrap justify-end gap-1">
                                    {branches.map((b) => (
                                      <Badge key={b} variant="neutral" size="sm">
                                        {b}
                                      </Badge>
                                    ))}
                                  </div>
                                </div>

                                {addl.notes && (
                                  <div className="p-2.5 rounded-xl bg-amber-50/80 border border-amber-200/80 text-[11px] text-amber-900">
                                    {addl.notes}
                                  </div>
                                )}

                                {rounds.length > 0 && (
                                  <div className="pt-1">
                                    <span className="text-[10px] uppercase font-semibold text-stone-400 tracking-wider block mb-1.5">
                                      Selection Rounds
                                    </span>
                                    <div className="flex flex-wrap gap-1.5">
                                      {rounds.map((r, idx) => (
                                        <span
                                          key={idx}
                                          className="px-2 py-0.5 rounded-lg bg-[#FFFDF9] text-stone-700 text-[10px] font-mono border border-[#E7DFD3]"
                                        >
                                          {idx + 1}. {r}
                                        </span>
                                      ))}
                                    </div>
                                  </div>
                                )}
                              </div>

                              <div className="pt-2.5 border-t border-[#EFE7DA]">
                                {isEligible ? (
                                  <p className="text-xs font-semibold text-[#1B4332]">
                                    ✓ Meets all institutional eligibility rules for this role.
                                  </p>
                                ) : !isBlocked ? (
                                  <p className="text-xs font-medium text-amber-800">
                                    ⏳ Pending verification:{" "}
                                    {missing.length > 0
                                      ? missing.join(", ")
                                      : "manual or additional criteria check required."}
                                  </p>
                                ) : (
                                  <div className="space-y-2">
                                    <div className="flex items-center justify-between gap-2">
                                      <div className="flex flex-wrap gap-1">
                                        {reasons.map((r, idx) => (
                                          <Badge key={idx} variant="blocked" size="sm">
                                            {typeof r === "object" && r?.factor
                                              ? r.factor.replaceAll("_", " ")
                                              : "Policy Rule"}
                                          </Badge>
                                        ))}
                                      </div>
                                      {reasons.length > 0 && (
                                        <Button
                                          variant="ghost"
                                          size="sm"
                                          onClick={() => setExpandedId(isExpanded ? null : c.id)}
                                          className="px-2 text-[11px]"
                                        >
                                          {isExpanded ? "Hide" : "Details"}
                                        </Button>
                                      )}
                                    </div>

                                    {isExpanded && reasons.length > 0 && (
                                      <ul className="space-y-1 rounded-xl bg-rose-50/70 border border-rose-200/80 p-2.5 text-[11px] font-mono tabular-nums text-rose-800">
                                        {reasons.map((reason, rIdx) => {
                                          if (typeof reason === "object" && reason !== null) {
                                            const factorName = reason.factor?.replaceAll("_", " ");
                                            const reqVal = Array.isArray(reason.required)
                                              ? reason.required.join(", ")
                                              : reason.required;
                                            return (
                                              <li key={rIdx}>
                                                <span className="capitalize font-sans font-semibold">
                                                  {factorName}:
                                                </span>{" "}
                                                req {reason.operator} {reqVal} (yours: {reason.actual ?? "N/A"})
                                              </li>
                                            );
                                          }
                                          return <li key={rIdx}>{String(reason)}</li>;
                                        })}
                                      </ul>
                                    )}
                                  </div>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </Card>
                  </motion.div>
                );
              })}
            </div>
          )}
        </>
      )}
    </div>
  );
}

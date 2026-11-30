import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import { useResource, PageTitle, State } from "../components/Placement";
import { Badge, Button, Card, EmptyState } from "../components/ui";
import { TabSelector } from "../components/motion";

export default function StudentCompanies() {
  const { data: eligibilityData, loading, error } = useResource("/api/student/eligibility");
  const [filterTrack, setFilterTrack] = useState("ALL");
  const [filterEligibility, setFilterEligibility] = useState("ALL");
  const [searchTerm, setSearchTerm] = useState("");
  const [expandedId, setExpandedId] = useState(null);

  const companies = eligibilityData?.companies || [];

  const isCompanyEligible = (c) => c.status === "ELIGIBLE";

  const filteredCompanies = useMemo(() => {
    const q = searchTerm.toLowerCase();
    return companies.filter((c) => {
      const matchesTrack = filterTrack === "ALL" || c.company_track === filterTrack;
      const matchesElig =
        filterEligibility === "ALL" ||
        (filterEligibility === "ELIGIBLE" && isCompanyEligible(c)) ||
        (filterEligibility === "LOCKED" && !isCompanyEligible(c));
      const matchesSearch =
        !q ||
        c.company_name.toLowerCase().includes(q) ||
        c.role_name.toLowerCase().includes(q);
      return matchesTrack && matchesElig && matchesSearch;
    });
  }, [companies, filterTrack, filterEligibility, searchTerm]);

  const counts = useMemo(() => {
    const total = companies.length;
    const eligibleCount = companies.filter((c) => isCompanyEligible(c)).length;
    return { total, eligibleCount, lockedCount: total - eligibleCount };
  }, [companies]);

  return (
    <div className="space-y-6">
      <PageTitle
        title="Campus Drives & Opportunity Feed"
        eyebrow="BPIT Training & Placement"
        subtitle="Explore visiting companies, CTC highlights, academic cutoffs, and live rule-based eligibility."
        action={
          <div className="flex items-center gap-2 bg-[#FFFDF9] px-3.5 py-2 rounded-xl border border-[#E7DFD3] font-mono tabular-nums text-xs">
            <span className="text-stone-500 uppercase tracking-wider font-sans text-[10px] font-semibold">
              Eligible
            </span>
            <span className="font-bold text-[#1B4332]">
              {counts.eligibleCount} / {counts.total}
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
                  tabs={["ALL", "PRODUCT", "SERVICE", "TECHNICAL"]}
                  activeTab={filterTrack}
                  onChange={setFilterTrack}
                  layoutId="studentCompaniesTrackTab"
                  activeColor="bg-[#1B4332] text-[#FAF6F0]"
                />
                <div className="flex items-center gap-1.5 bg-[#FAF6F0] p-1 rounded-xl border border-[#E7DFD3]">
                  {[
                    { id: "ALL", label: "All" },
                    { id: "ELIGIBLE", label: `Eligible (${counts.eligibleCount})` },
                    { id: "LOCKED", label: `Blocked (${counts.lockedCount})` },
                  ].map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setFilterEligibility(item.id)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer font-mono tabular-nums ${
                        filterEligibility === item.id
                          ? "bg-[#1B4332] text-[#FAF6F0]"
                          : "text-stone-600 hover:text-stone-900"
                      }`}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>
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

          {filteredCompanies.length === 0 ? (
            <EmptyState
              title="No matching campus drives"
              description="Adjust your track or eligibility filter to view other visiting companies."
              actionLabel="Show all drives"
              onAction={() => {
                setFilterTrack("ALL");
                setFilterEligibility("ALL");
                setSearchTerm("");
              }}
            />
          ) : (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
              {filteredCompanies.map((c) => {
                const crit = c.criteria || {};
                const addl = crit.additional_criteria || {};
                const isEligible = isCompanyEligible(c);
                const packageLpa = addl.package_lpa;
                const stipend = addl.stipend;
                const location = addl.location;
                const rounds = addl.rounds || [];
                const branches = crit.branches || [];
                const reasons = c.reasons || [];
                const isExpanded = expandedId === c.id;

                return (
                  <motion.div
                    key={c.id}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="h-full"
                  >
                    <Card
                      variant="interactive"
                      className={`flex flex-col justify-between h-full ${
                        isEligible ? "border-[#BBD4C3]" : ""
                      }`}
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2 mb-3">
                          <Badge
                            variant={c.company_track === "PRODUCT" ? "verified" : "neutral"}
                            size="sm"
                          >
                            {c.company_track} Track
                          </Badge>
                          <Badge variant={isEligible ? "eligible" : "blocked"} dot size="sm">
                            {isEligible ? "Eligible" : "Locked Out"}
                          </Badge>
                        </div>

                        <h3 className="text-base sm:text-lg font-bold text-stone-900 leading-snug">
                          {c.company_name}
                        </h3>
                        <p className="text-xs font-medium text-stone-500 mt-0.5">{c.role_name}</p>

                        <div className="mt-4 p-3 rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] flex items-center justify-between gap-2">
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

                        <div className="mt-4 space-y-2 text-xs text-stone-600">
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
                            <div className="pt-1.5">
                              <span className="text-[10px] uppercase font-semibold text-stone-400 tracking-wider block mb-1.5">
                                Selection Rounds
                              </span>
                              <div className="flex flex-wrap gap-1.5">
                                {rounds.map((r, idx) => (
                                  <span
                                    key={idx}
                                    className="px-2 py-0.5 rounded-lg bg-[#FAF6F0] text-stone-700 text-[10px] font-mono border border-[#E7DFD3]"
                                  >
                                    {idx + 1}. {r}
                                  </span>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      </div>

                      <div className="mt-4 pt-3.5 border-t border-[#EFE7DA]">
                        {isEligible ? (
                          <p className="text-xs font-semibold text-[#1B4332]">
                            ✓ Meets all institutional eligibility rules.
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

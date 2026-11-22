import { useState } from "react";
import { Link } from "react-router-dom";
import { PageTitle, State, useResource } from "../components/Placement";
import { motion } from "framer-motion";

export default function StudentCompanies() {
  const { data, loading, error } = useResource("/api/student/eligibility");
  const [filter, setFilter] = useState("all");
  const [searchTerm, setSearchTerm] = useState("");

  if (loading || error || !data) {
    return (
      <div className="space-y-8">
        <State loading={loading} error={error} />
      </div>
    );
  }

  const { companies = [], student, eligibility } = data;

  const isCompanyEligible = (c) => c.status === "ELIGIBLE" || (c.status !== "BLOCKED" && (!c.reasons || c.reasons.length === 0));

  const filteredCompanies = companies.filter((c) => {
    const matchesSearch =
      c.company_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.role_name?.toLowerCase().includes(searchTerm.toLowerCase());

    if (!matchesSearch) return false;

    if (filter === "eligible") return isCompanyEligible(c);
    if (filter === "restricted") return c.status === "BLOCKED";
    if (filter === "product") return c.company_track === "PRODUCT";
    if (filter === "service") return c.company_track === "SERVICE";
    return true;
  });

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageTitle
          title="BPIT Campus Placement Drives"
          subtitle="Official visiting companies and recruitment listings from BPIT's POD platform."
        />
        <div className="flex items-center gap-3">
          <Link
            to="/student/eligibility"
            className="px-4 py-2 rounded-2xl border border-stone-300 text-stone-700 hover:border-stone-900 text-xs font-bold transition-all"
          >
            Check Eligibility Policy →
          </Link>
          <Link
            to="/student/dashboard"
            className="px-4 py-2 rounded-2xl bg-stone-900 text-white hover:bg-stone-800 text-xs font-bold transition-all"
          >
            ← My Dashboard
          </Link>
        </div>
      </div>

      {/* Summary Banner */}
      <div className="bg-white rounded-3xl p-6 border border-stone-200 shadow-xs flex flex-wrap items-center justify-between gap-6">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-emerald-100 text-emerald-800 flex items-center justify-center text-xl font-bold">
            🏢
          </div>
          <div>
            <h3 className="font-extrabold text-stone-900 text-base">
              Bhagwan Parshuram Institute of Technology · Campus Drive Catalog
            </h3>
            <p className="text-xs text-stone-500 mt-0.5">
              Logged in as <span className="font-bold text-stone-800">{student?.name}</span> ({student?.branch || "CSE"}, CGPA {student?.cgpa || "N/A"})
            </p>
          </div>
        </div>

        <div className="flex items-center gap-6 text-sm">
          <div>
            <span className="text-[10px] uppercase font-bold text-stone-400 block tracking-wider">Total Drives</span>
            <span className="text-xl font-extrabold font-mono text-stone-900">{companies.length}</span>
          </div>
          <div className="h-8 w-px bg-stone-200" />
          <div>
            <span className="text-[10px] uppercase font-bold text-stone-400 block tracking-wider">Eligible for You</span>
            <span className="text-xl font-extrabold font-mono text-emerald-600">{eligibility?.eligible_companies || 0}</span>
          </div>
          <div className="h-8 w-px bg-stone-200" />
          <div>
            <span className="text-[10px] uppercase font-bold text-stone-400 block tracking-wider">Locked Out</span>
            <span className="text-xl font-extrabold font-mono text-rose-600">{eligibility?.blocked_companies || 0}</span>
          </div>
        </div>
      </div>

      {/* Filter and Search Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: "all", label: `All Companies (${companies.length})` },
            { id: "eligible", label: `Eligible For Me (${eligibility?.eligible_companies || 0})` },
            { id: "restricted", label: `Locked Out (${eligibility?.blocked_companies || 0})` },
            { id: "product", label: "Product Track" },
            { id: "service", label: "Service Track" },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setFilter(tab.id)}
              className={`px-4 py-2 rounded-full text-xs font-bold transition-all cursor-pointer ${
                filter === tab.id
                  ? "bg-stone-900 text-white shadow-xs"
                  : "bg-white text-stone-600 border border-stone-200 hover:border-stone-300"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="w-full sm:w-64">
          <input
            type="text"
            placeholder="Search company or role..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full text-xs px-4 py-2.5 rounded-full border border-stone-200 bg-white placeholder-stone-400 focus:outline-none focus:border-stone-800 transition-colors shadow-2xs"
          />
        </div>
      </div>

      {/* Companies Grid */}
      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredCompanies.map((c) => {
          const crit = c.criteria || {};
          const addl = crit.additional_criteria || {};
          const isEligible = isCompanyEligible(c);
          const packageLpa = addl.package_lpa;
          const stipend = addl.stipend;
          const location = addl.location;
          const rounds = addl.rounds || [];
          const branches = crit.branches || [];

          return (
            <motion.div
              key={c.id}
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              className={`bg-white rounded-3xl p-6 border shadow-xs flex flex-col justify-between transition-all hover:shadow-md ${
                isEligible ? "border-emerald-200/80 hover:border-emerald-400" : "border-stone-200/80 hover:border-stone-300"
              }`}
            >
              <div>
                {/* Top badges */}
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider ${
                      c.company_track === "PRODUCT"
                        ? "bg-indigo-50 text-indigo-700 border border-indigo-200"
                        : "bg-amber-50 text-amber-800 border border-amber-200"
                    }`}
                  >
                    {c.company_track} Track
                  </span>

                  <span
                    className={`px-3 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                      isEligible
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-rose-100 text-rose-800"
                    }`}
                  >
                    {isEligible ? "✓ Eligible" : "✗ Locked Out"}
                  </span>
                </div>

                {/* Company Name & Role */}
                <h3 className="text-lg font-extrabold text-stone-900 leading-snug">
                  {c.company_name}
                </h3>
                <p className="text-xs font-semibold text-stone-600 mt-0.5">
                  {c.role_name}
                </p>

                {/* Package & Stipend Highlights */}
                <div className="mt-4 p-3.5 rounded-2xl bg-[#FAF6F0] border border-stone-200/60 flex items-center justify-between">
                  <div>
                    <span className="text-[9px] uppercase font-bold text-stone-400 tracking-wider block">Compensation</span>
                    <span className="text-base font-black text-stone-900">
                      {packageLpa ? `${packageLpa} LPA` : "As per Industry"}
                    </span>
                  </div>
                  {stipend && (
                    <div className="text-right">
                      <span className="text-[9px] uppercase font-bold text-stone-400 tracking-wider block">Stipend</span>
                      <span className="text-xs font-extrabold text-emerald-700">
                        ₹{Number(stipend).toLocaleString()}/mo
                      </span>
                    </div>
                  )}
                </div>

                {/* Drive Attributes */}
                <div className="mt-4 space-y-2 text-xs">
                  {location && (
                    <div className="flex items-center gap-2 text-stone-600">
                      <span className="text-stone-400">📍 Location:</span>
                      <span className="font-semibold text-stone-800">{location}</span>
                    </div>
                  )}

                  <div className="flex items-center gap-2 text-stone-600">
                    <span className="text-stone-400">🎓 Min CGPA:</span>
                    <span className="font-semibold text-stone-800">{crit.min_cgpa ?? "No Cutoff"}</span>
                    <span className="text-stone-300">•</span>
                    <span className="text-stone-400">10th/12th:</span>
                    <span className="font-semibold text-stone-800">{crit.min_10th}% / {crit.min_12th}%</span>
                  </div>

                  <div className="flex items-start gap-2 text-stone-600">
                    <span className="text-stone-400 shrink-0">🏛️ Branches:</span>
                    <div className="flex flex-wrap gap-1">
                      {branches.map((b) => (
                        <span key={b} className="px-1.5 py-0.2 rounded bg-stone-100 text-stone-700 text-[10px] font-bold">
                          {b}
                        </span>
                      ))}
                    </div>
                  </div>

                  {addl.notes && (
                    <div className="p-2 rounded-xl bg-amber-50/80 border border-amber-200/60 text-[11px] text-amber-900 font-medium">
                      ⚠️ {addl.notes}
                    </div>
                  )}

                  {/* Selection Process */}
                  {rounds.length > 0 && (
                    <div className="pt-2">
                      <span className="text-[10px] uppercase font-bold text-stone-400 tracking-wider block mb-1.5">
                        Selection Rounds
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {rounds.map((r, idx) => (
                          <span
                            key={idx}
                            className="px-2 py-0.5 rounded-lg bg-stone-100 text-stone-700 text-[10px] font-medium border border-stone-200/50"
                          >
                            {idx + 1}. {r}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Bottom Eligibility Note */}
              <div className="mt-5 pt-4 border-t border-stone-100">
                {isEligible ? (
                  <div className="text-xs font-bold text-emerald-700 flex items-center gap-1.5">
                    <span>✓</span> You meet all institutional criteria for this drive.
                  </div>
                ) : (
                  <div className="text-xs text-rose-700 font-medium space-y-1">
                    <span className="font-bold flex items-center gap-1">
                      <span>✗</span> Lockout Reasons:
                    </span>
                    <ul className="list-disc list-inside text-[11px] text-rose-600 pl-1 space-y-0.5">
                      {c.reasons?.map((reason, rIdx) => {
                        if (typeof reason === "object" && reason !== null) {
                          const factorName = reason.factor?.replaceAll("_", " ");
                          const reqVal = Array.isArray(reason.required) ? reason.required.join(", ") : reason.required;
                          return (
                            <li key={rIdx}>
                              <span className="capitalize">{factorName}</span>: Required {reason.operator === "in" ? "one of [" + reqVal + "]" : `${reason.operator} ${reqVal}`} (Yours: {reason.actual ?? "N/A"})
                            </li>
                          );
                        }
                        return <li key={rIdx}>{String(reason)}</li>;
                      })}
                    </ul>
                  </div>
                )}
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}

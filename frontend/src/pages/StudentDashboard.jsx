import { useState } from "react";
import { Link } from "react-router-dom";
import { Card, PageTitle, Metric, State, useResource } from "../components/Placement";
import ReadinessCard from "../components/ReadinessCard";
import ScoreBreakdown from "../components/ScoreBreakdown";
import OAModelExplanation from "../components/OAModelExplanation";
import ProfileCompletion from "../components/ProfileCompletion";
import RadarSkillChart from "../components/RadarSkillChart";

export default function StudentDashboard() {
  const { data, loading, error } = useResource("/api/student/dashboard");
  const [breakdownView, setBreakdownView] = useState(null); // "service" | "product" | "technical" | null

  if (loading || error || !data) {
    return <div className="space-y-8"><State loading={loading} error={error} /></div>;
  }

  const { student, eligibility, tracks, technical_readiness, bottlenecks,
          strengths, recommendations, funnel, competitive_coding,
          github_evidence, profile_completion, message } = data;

  const eligPct = eligibility.total_companies
    ? Math.round(100 * eligibility.eligible_companies / eligibility.total_companies)
    : null;

  return (
    <div className="space-y-8">
      {/* SECTION 1 — Header */}
      <PageTitle
        title={`Hi, ${student.name}`}
        subtitle={`${student.branch || "Branch unavailable"} • Batch ${student.batch || "unavailable"}\nHere is your current placement readiness snapshot.`}
      />

      {/* SECTION 2 — Main readiness cards */}
      <div className="grid sm:grid-cols-2 xl:grid-cols-5 gap-5 items-stretch">
        <Metric
          label="Campus Eligibility"
          value={eligPct != null ? `${eligPct}%` : null}
          detail="Share of configured opportunities confirmed eligible"
        />
        <ReadinessCard
          label={data.oa_readiness?.status === "DEMO_MODEL" ? "Demo OA Readiness" : "OA Readiness"}
          score={data.oa_readiness?.score}
          confidence={data.oa_readiness?.confidence}
          status={data.oa_readiness?.status || (funnel?.oa_readiness?.status === "HEURISTIC" ? "HEURISTIC" : null)}
          detail={
            data.oa_readiness?.status === "DEMO_MODEL"
              ? `${data.oa_readiness?.model_name || "LogisticRegression"} (${data.oa_readiness?.status}) • Synthetic demo data, not institutionally validated`
              : data.oa_readiness?.model_name
                ? `${data.oa_readiness.model_name} • ${data.oa_readiness?.message || ""}`
                : data.oa_readiness?.message || funnel?.oa_readiness?.message
          }
          actionText={data.oa_readiness?.status === "MODEL" || data.oa_readiness?.status === "DEMO_MODEL" ? "Why this estimate? →" : undefined}
          onViewBreakdown={data.oa_readiness?.status === "MODEL" || data.oa_readiness?.status === "DEMO_MODEL" ? () => setBreakdownView("oa") : undefined}
        />
        <ReadinessCard
          label="Technical Readiness"
          score={technical_readiness?.score}
          confidence={technical_readiness?.confidence}
          status={technical_readiness?.status}
          evidenceCoverage={technical_readiness?.evidence_coverage}
          detail={technical_readiness?.score == null ? "Not enough evidence yet" : undefined}
          onViewBreakdown={technical_readiness?.score != null ? () => setBreakdownView("technical") : undefined}
        />
        <ReadinessCard
          label="Service Track"
          score={tracks?.service?.score}
          confidence={tracks?.service?.confidence}
          status={tracks?.service?.status}
          evidenceCoverage={tracks?.service?.evidence_coverage}
          detail={tracks?.service?.score == null ? "Not enough evidence yet" : undefined}
          onViewBreakdown={tracks?.service?.score != null ? () => setBreakdownView("service") : undefined}
        />
        <ReadinessCard
          label="Product Track"
          score={tracks?.product?.score}
          confidence={tracks?.product?.confidence}
          status={tracks?.product?.status}
          evidenceCoverage={tracks?.product?.evidence_coverage}
          detail={tracks?.product?.score == null ? "Not enough evidence yet" : undefined}
          onViewBreakdown={tracks?.product?.score != null ? () => setBreakdownView("product") : undefined}
        />
      </div>

      {/* Readiness breakdown overlay */}
      {breakdownView && (
        <div className="space-y-4">
          <button
            onClick={() => setBreakdownView(null)}
            className="text-xs font-bold text-stone-500 hover:text-stone-700"
          >
            ← Back to snapshot
          </button>
          {breakdownView === "oa" && data.oa_readiness && (
            <OAModelExplanation
              oaReadiness={data.oa_readiness}
              onClose={() => setBreakdownView(null)}
            />
          )}
          {breakdownView === "service" && tracks?.service && (
            <ScoreBreakdown
              title="Service Readiness"
              score={tracks.service.score}
              confidence={tracks.service.confidence}
              evidenceCoverage={tracks.service.evidence_coverage}
              components={tracks.service.components}
              label={tracks.service.label}
            />
          )}
          {breakdownView === "product" && tracks?.product && (
            <ScoreBreakdown
              title="Product Readiness"
              score={tracks.product.score}
              confidence={tracks.product.confidence}
              evidenceCoverage={tracks.product.evidence_coverage}
              components={tracks.product.components}
              label={tracks.product.label}
            />
          )}
          {breakdownView === "technical" && technical_readiness && (
            <ScoreBreakdown
              title="Technical Readiness"
              score={technical_readiness.score}
              confidence={technical_readiness.confidence}
              evidenceCoverage={technical_readiness.evidence_coverage}
              components={technical_readiness.components}
              label={technical_readiness.label}
            />
          )}
        </div>
      )}

      {/* SECTION 3 — Multidimensional Spider Web Skill Radar */}
      <RadarSkillChart
        skills={data.radar_skills || []}
        title="Placement Readiness Radar"
        subtitle="Spider web polygon mapping competitive coding, core CS, project depth, engineering practice, OA, and academics."
      />

      {/* SECTION 4 — Opportunity Lockout */}
      <Card title="Opportunity Lockout">
        <div className="grid sm:grid-cols-3 gap-6">
          <div>
            <p className="text-xs uppercase tracking-wider font-bold text-stone-500">Eligible opportunities</p>
            <p className="text-3xl font-extrabold text-emerald-600 mt-2 font-mono">
              {eligibility.eligible_companies} / {eligibility.total_companies}
            </p>
          </div>
          <div>
            <p className="text-xs uppercase tracking-wider font-bold text-stone-500">Blocked</p>
            <p className="text-3xl font-extrabold text-amber-600 mt-2 font-mono">
              {eligibility.blocked_companies}
            </p>
          </div>
          <div>
            <p className="text-xs uppercase tracking-wider font-bold text-stone-500">Opportunity Lockout</p>
            <p className="text-3xl font-extrabold mt-2 font-mono">
              {eligibility.lockout_index == null
                ? "Not available yet"
                : `${eligibility.lockout_index}%`}
              {!eligibility.is_complete && eligibility.lockout_index != null && (
                <span className="text-sm font-bold text-stone-400 ml-1">(partial)</span>
              )}
            </p>
          </div>
        </div>
        <Link className="inline-block mt-5 text-emerald-700 font-bold text-sm hover:text-emerald-900 transition-colors" to="/student/eligibility">
          View Eligible Companies →
        </Link>
      </Card>

      {message && (
        <p className="rounded-2xl bg-amber-50 border border-amber-200 p-5 text-amber-900 text-sm">{message}</p>
      )}

      {/* SECTION 4 — Main bottlenecks */}
      <Card title="Main bottlenecks">
        {Object.keys(bottlenecks).length > 0 ? (
          <div className="space-y-2">
            {Object.entries(bottlenecks)
              .sort(([, a], [, b]) => b - a)
              .map(([name, count]) => (
                <div key={name} className="flex justify-between py-3 border-b border-stone-100">
                  <span className="text-sm font-bold">{name.replaceAll("_", " ")}</span>
                  <span className="text-sm text-stone-500">{count} opportunity restrictions</span>
                </div>
              ))}
          </div>
        ) : (
          <p className="text-stone-500">No policy restrictions recorded.</p>
        )}
      </Card>

      {/* SECTION 5 — Strengths */}
      <Card title="Strengths">
        {strengths && strengths.length > 0 ? (
          <div className="space-y-2">
            {strengths.map((s, i) => (
              <div key={i} className="flex items-center gap-3 py-2">
                <span className="w-6 h-6 rounded-full bg-emerald-100 text-emerald-700 flex items-center justify-center text-xs font-bold">✓</span>
                <span className="text-sm font-bold">{s.label}</span>
                {s.score != null && (
                  <span className="text-xs font-mono text-stone-400 ml-auto">{Math.round(s.score)}/100</span>
                )}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-stone-500">Technical evidence has not yet been assessed.</p>
        )}
      </Card>

      {/* Profile completion */}
      {profile_completion && <ProfileCompletion completion={profile_completion} />}

      {/* SECTION 6 — Recommended actions */}
      <Card title="Recommended actions">
        {recommendations && recommendations.length > 0 ? (
          <div className="space-y-3">
            {recommendations.map((a, i) => (
              <div key={a.factor || i} className="border-b border-stone-100 py-3">
                <span className={`text-[10px] uppercase font-bold tracking-wider ${
                  a.priority === "HIGH" ? "text-rose-600" :
                  a.priority === "MEDIUM" ? "text-amber-600" : "text-stone-500"
                }`}>
                  {a.priority} priority
                </span>
                <p className="text-sm mt-1">{a.message}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-stone-500">No evidence-specific actions available yet.</p>
        )}
        <Link className="inline-block mt-4 text-emerald-700 font-bold text-sm hover:text-emerald-900 transition-colors" to="/student/actions">
          View full action plan →
        </Link>
      </Card>

      {/* OA / Recruitment history */}
      <Card title="OA / Recruitment history">
        {funnel.history.length > 0 ? (
          <div className="space-y-3">
            {funnel.history.map(r => (
              <div key={r.id} className="flex flex-wrap gap-3 justify-between border-b border-stone-100 py-3">
                <div>
                  <strong className="text-sm">{r.company_name} / {r.round_name}</strong>
                  <p className="text-xs text-stone-500">{r.visit_date}</p>
                </div>
                <span className={`text-xs font-bold px-3 py-1 rounded-full ${
                  r.status === "CLEARED" ? "bg-emerald-100 text-emerald-800" :
                  r.status === "ABSENT" ? "bg-stone-100 text-stone-500" :
                  "bg-amber-100 text-amber-800"
                }`}>
                  {r.status.replaceAll("_", " ")}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-stone-500">No recruitment history imported yet.</p>
        )}
      </Card>
    </div>
  );
}

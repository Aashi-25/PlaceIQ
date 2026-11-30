import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/axios";
import { useResource } from "../components/Placement";
import ReadinessCard from "../components/ReadinessCard";
import ScoreBreakdown from "../components/ScoreBreakdown";
import OAModelExplanation from "../components/OAModelExplanation";
import RadarSkillChart from "../components/RadarSkillChart";
import InterviewReadinessModal from "../components/InterviewReadinessModal";
import { Badge, Button, Card, CardSkeleton, EmptyState, MetricSkeleton } from "../components/ui";

export default function StudentDashboard() {
  const { data, loading, error } = useResource("/api/student/dashboard");
  const { data: interviewData } = useResource("/api/student/interview-readiness");
  const [breakdownView, setBreakdownView] = useState(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadErr, setDownloadErr] = useState(null);
  const oaSectionRef = useRef(null);

  const handleDownloadDossier = async () => {
    setDownloading(true);
    setDownloadErr(null);
    try {
      const res = await api.get("/api/student/export-pdf", { responseType: "blob" });
      const blob = new Blob([res.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      const studentName = data?.student?.name
        ? data.student.name.replace(/\s+/g, "_")
        : "Candidate";
      link.setAttribute("download", `BPIT_PlaceIQ_Dossier_${studentName}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      let errMsg = "Failed to export dossier PDF. Please try again.";
      if (err.response?.data instanceof Blob) {
        try {
          const text = await err.response.data.text();
          const parsed = JSON.parse(text);
          if (parsed.detail) errMsg = `Failed to export PDF: ${parsed.detail}`;
        } catch {
          // keep fallback error string
        }
      }
      setDownloadErr(errMsg);
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6" aria-label="Loading">
        <CardSkeleton rows={2} />
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <MetricSkeleton />
          <MetricSkeleton />
          <MetricSkeleton />
          <MetricSkeleton />
        </div>
        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5">
            <CardSkeleton rows={5} />
          </div>
          <div className="lg:col-span-7">
            <CardSkeleton rows={6} />
          </div>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <Card>
        <p role="alert" className="text-sm font-medium text-rose-700">
          {typeof error === "string" ? error : "Unable to load student readiness dashboard."}
        </p>
      </Card>
    );
  }

  const {
    student,
    eligibility,
    tracks,
    technical_readiness,
    bottlenecks,
    strengths,
    recommendations,
    oa_readiness,
  } = data;

  const eligPct = eligibility.total_companies
    ? Math.round((100 * eligibility.eligible_companies) / eligibility.total_companies)
    : 0;

  const oaScore = oa_readiness?.score;
  const isOaReady = oaScore != null && oaScore >= 70;
  const isOaModerate = oaScore != null && oaScore >= 45 && oaScore < 70;
  const oaStatus = oa_readiness?.status;

  const interviewScore =
    interviewData?.score != null ? Math.round(interviewData.score) : null;

  const positiveDrivers = oa_readiness?.explanation?.positive_contributors || [];
  const negativeDrivers = oa_readiness?.explanation?.negative_contributors || [];

  return (
    <div className="space-y-6 sm:space-y-8">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-2">
            <Badge variant="verified" dot size="sm">
              BPIT · Student Portal
            </Badge>
            <Badge variant="neutral" size="sm" className="font-mono tabular-nums">
              {student.branch || "CSE"} · Batch {student.batch || "2026"}
            </Badge>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-stone-900 tracking-tight">
            Hi, {student.name}
          </h1>
          <p className="text-xs sm:text-sm text-stone-500 mt-1">
            Stage-gated readiness diagnostics across deterministic eligibility, ML OA clearance, and interview depth.
          </p>
        </div>

        <Button
          variant="primary"
          size="md"
          loading={downloading}
          onClick={handleDownloadDossier}
          leftIcon={
            <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
            </svg>
          }
        >
          {downloading ? "Generating PDF..." : "Download PDF Dossier"}
        </Button>
      </div>

      {downloadErr && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-800">
          {downloadErr}
        </div>
      )}

      {/* Top KPI Bento Strip (4 cards) */}
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {/* KPI 1: Opportunity Lockout Index */}
        <Card className="flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between gap-2 mb-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                Opportunity Access
              </span>
              <Badge
                variant={
                  (eligibility.lockout_index ?? 100) <= 25
                    ? "eligible"
                    : (eligibility.lockout_index ?? 100) <= 60
                      ? "warning"
                      : "blocked"
                }
                size="sm"
                className="font-mono tabular-nums"
              >
                {eligibility.lockout_index ?? 0}% Locked
              </Badge>
            </div>
            <p className="text-3xl font-bold tracking-tight font-mono tabular-nums text-[#1B4332]">
              {eligibility.eligible_companies}{" "}
              <span className="text-base font-normal text-stone-400">
                / {eligibility.total_companies}
              </span>
            </p>
            <p className="text-xs text-stone-500 mt-1">
              Eligible across configured drives
            </p>
          </div>
          <div className="mt-4 pt-3 border-t border-[#EFE7DA]">
            <div className="flex justify-between text-[11px] mb-1.5">
              <span className="text-stone-500">Eligible share</span>
              <span className="font-mono tabular-nums font-semibold text-stone-800">{eligPct}%</span>
            </div>
            <div className="w-full h-1.5 rounded-full bg-[#EFE7DA] overflow-hidden">
              <div
                className="h-full rounded-full bg-[#1B4332] transition-all duration-500"
                style={{ width: `${eligPct}%` }}
              />
            </div>
          </div>
        </Card>

        {/* KPI 2: Gate 1 Policy Status */}
        <Card className="flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between gap-2 mb-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                Gate 1 · Policy Rules
              </span>
              <Badge
                variant={eligibility.blocked_companies === 0 ? "eligible" : "warning"}
                dot
                size="sm"
              >
                {eligibility.blocked_companies === 0 ? "Clear" : "Restricted"}
              </Badge>
            </div>
            <p className="text-3xl font-bold tracking-tight font-mono tabular-nums text-stone-900">
              {eligibility.blocked_companies}
              <span className="text-sm font-sans font-medium text-stone-500 ml-1.5">blocked</span>
            </p>
            <p className="text-xs text-stone-500 mt-1 font-mono tabular-nums">
              CGPA {student.cgpa ?? "—"} · Backlogs {student.active_backlogs ?? 0}
            </p>
          </div>
          <div className="mt-4 pt-3 border-t border-[#EFE7DA]">
            <Link to="/student/eligibility">
              <Button variant="ghost" size="sm" className="w-full justify-between px-2 text-[#1B4332]" rightIcon={<span>→</span>}>
                Inspect criteria
              </Button>
            </Link>
          </div>
        </Card>

        {/* KPI 3: Gate 2 OA ML Probability */}
        <Card className="flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between gap-2 mb-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                Gate 2 · OA Clearance
              </span>
              <Badge
                variant={
                  oaStatus === "MODEL"
                    ? "verified"
                    : oaStatus === "DEMO_MODEL"
                      ? "demo"
                      : "neutral"
                }
                dot
                size="sm"
              >
                {oaStatus || "Awaiting"}
              </Badge>
            </div>
            <div className="flex items-baseline gap-1.5">
              <p
                className={`text-3xl font-bold tracking-tight font-mono tabular-nums ${
                  isOaReady
                    ? "text-[#1B4332]"
                    : isOaModerate
                      ? "text-amber-700"
                      : "text-rose-700"
                }`}
              >
                {oaScore != null ? `${oaScore}%` : "—"}
              </p>
            </div>
            <p className="text-[11px] font-mono tabular-nums text-stone-500 mt-1 truncate">
              {oa_readiness?.model_name || "SHAP Classifier"}
              {oa_readiness?.confidence ? ` · ${oa_readiness.confidence}` : ""}
            </p>
          </div>
          <div className="mt-4 pt-3 border-t border-[#EFE7DA]">
            <Button
              variant="ghost"
              size="sm"
              className="w-full justify-between px-2 text-[#1B4332]"
              rightIcon={<span>↓</span>}
              onClick={() => oaSectionRef.current?.scrollIntoView({ behavior: "smooth" })}
            >
              Inspect SHAP drivers
            </Button>
          </div>
        </Card>

        {/* KPI 4: Gate 3 Interview Readiness */}
        <Card className="flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between gap-2 mb-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                Gate 3 · Interview Prep
              </span>
              {interviewData?.band && (
                <Badge
                  variant={
                    interviewData.band === "STRONG" || interviewData.band === "HIGH"
                      ? "eligible"
                      : interviewData.band === "MODERATE"
                        ? "warning"
                        : "blocked"
                  }
                  size="sm"
                >
                  {interviewData.band}
                </Badge>
              )}
            </div>
            <p className="text-3xl font-bold tracking-tight font-mono tabular-nums text-[#1B4332]">
              {interviewScore != null ? interviewScore : "—"}
              {interviewScore != null && (
                <span className="text-sm font-normal text-stone-400"> / 100</span>
              )}
            </p>
            <p className="text-xs text-stone-500 mt-1 font-mono tabular-nums">
              Evidence coverage: {interviewData?.coverage_pct ?? 0}%
            </p>
          </div>
          <div className="mt-4 pt-3 border-t border-[#EFE7DA]">
            <Button
              variant="ghost"
              size="sm"
              disabled={!interviewData}
              className="w-full justify-between px-2 text-[#1B4332]"
              rightIcon={<span>→</span>}
              onClick={() => setBreakdownView(breakdownView === "interview" ? null : "interview")}
            >
              Open rubric breakdown
            </Button>
          </div>
        </Card>
      </div>

      {/* Main Asymmetric 2-Column Grid */}
      <div className="grid lg:grid-cols-12 gap-6 items-start">
        {/* Left Column (5 cols): Verdict & Track Readiness Cards */}
        <div className="lg:col-span-5 space-y-5">
          <Card
            title="Diagnostic Verdict & Key Drivers"
            action={
              <Badge
                variant={isOaReady ? "eligible" : isOaModerate ? "warning" : "blocked"}
                dot
                size="md"
              >
                {isOaReady ? "OA Ready" : isOaModerate ? "Moderate" : "At-Risk"}
              </Badge>
            }
          >
            <div className="space-y-4">
              {/* Strengths */}
              <div className="p-3.5 rounded-xl bg-[#E7F0EA]/65 border border-[#BBD4C3]/80 space-y-2">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-[#143325]">
                  Lifting Readiness
                </p>
                {positiveDrivers.length > 0 ? (
                  <ul className="space-y-1.5 text-xs">
                    {positiveDrivers.slice(0, 3).map((item, idx) => (
                      <li key={idx} className="flex items-center justify-between gap-2 text-stone-800">
                        <span className="font-medium truncate">{item.feature}</span>
                        {item.impact != null && (
                          <Badge variant="eligible" size="sm" className="font-mono tabular-nums">
                            +{Math.abs(Number(item.impact)).toFixed(2)}
                          </Badge>
                        )}
                      </li>
                    ))}
                  </ul>
                ) : strengths?.length > 0 ? (
                  <ul className="space-y-1.5 text-xs text-stone-800">
                    {strengths.slice(0, 3).map((s, idx) =>
                      typeof s === "string" ? (
                        <li key={idx} className="font-medium">
                          {s}
                        </li>
                      ) : (
                        <li key={idx} className="flex items-center justify-between gap-2">
                          <span className="font-medium truncate">
                            {s.label || s.source || "Strength"}
                          </span>
                          {s.score != null && (
                            <Badge variant="eligible" size="sm" className="font-mono tabular-nums">
                              {Math.round(s.score)}/100
                            </Badge>
                          )}
                        </li>
                      ),
                    )}
                  </ul>
                ) : (
                  <p className="text-xs text-stone-600">Complete mock assessments to populate verified strengths.</p>
                )}
              </div>

              {/* Gaps & Lockouts */}
              <div className="p-3.5 rounded-xl bg-rose-50/70 border border-rose-200/80 space-y-2">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-rose-900">
                  Drag &amp; Lockout Risks
                </p>
                {negativeDrivers.length > 0 ? (
                  <ul className="space-y-1.5 text-xs">
                    {negativeDrivers.slice(0, 3).map((item, idx) => (
                      <li key={idx} className="flex items-center justify-between gap-2 text-stone-800">
                        <span className="font-medium truncate">{item.feature}</span>
                        {item.impact != null && (
                          <Badge variant="blocked" size="sm" className="font-mono tabular-nums">
                            -{Math.abs(Number(item.impact)).toFixed(2)}
                          </Badge>
                        )}
                      </li>
                    ))}
                  </ul>
                ) : Object.keys(bottlenecks || {}).length > 0 ? (
                  <ul className="space-y-1.5 text-xs">
                    {Object.entries(bottlenecks)
                      .slice(0, 3)
                      .map(([key, count], idx) => (
                        <li key={idx} className="flex items-center justify-between text-stone-800">
                          <span className="capitalize font-medium">{key.replaceAll("_", " ")}</span>
                          <Badge variant="blocked" size="sm" className="font-mono tabular-nums">
                            Blocks {count} drives
                          </Badge>
                        </li>
                      ))}
                  </ul>
                ) : (
                  <p className="text-xs text-stone-600">
                    No critical blockers recorded across evaluated dimensions.
                  </p>
                )}
              </div>
            </div>
          </Card>

          {/* Service / Product / Technical Track Readiness */}
          <div className="grid sm:grid-cols-2 lg:grid-cols-1 gap-4">
            {tracks?.product && (
              <ReadinessCard
                label="Product Engineering Track"
                score={tracks.product.score}
                status={tracks.product.status}
                confidence={tracks.product.confidence}
                evidenceCoverage={tracks.product.evidence_coverage}
                detail={tracks.product.label}
                onViewBreakdown={() =>
                  setBreakdownView(breakdownView === "product" ? null : "product")
                }
              />
            )}
            {tracks?.service && (
              <ReadinessCard
                label="Service & Consulting Track"
                score={tracks.service.score}
                status={tracks.service.status}
                confidence={tracks.service.confidence}
                evidenceCoverage={tracks.service.evidence_coverage}
                detail={tracks.service.label}
                onViewBreakdown={() =>
                  setBreakdownView(breakdownView === "service" ? null : "service")
                }
              />
            )}
            {technical_readiness && (
              <ReadinessCard
                label="Technical Evidence Signal"
                score={technical_readiness.score}
                status={technical_readiness.status}
                confidence={technical_readiness.confidence}
                evidenceCoverage={technical_readiness.evidence_coverage}
                detail="Weighted verified coding, DSA & projects."
              />
            )}
          </div>
        </div>

        {/* Right Column (7 cols): Placement Skill Radar */}
        <div className="lg:col-span-7 space-y-5">
          <RadarSkillChart
            skills={data.radar_skills || []}
            title="BPIT Placement Readiness Radar"
            subtitle="Multi-dimensional spider polygon mapping competitive coding, core CS, project depth, engineering practice, OA, and academics."
          />

          {breakdownView && (
            <div className="space-y-3">
              {breakdownView === "interview" && interviewData && (
                <InterviewReadinessModal
                  readiness={interviewData}
                  onClose={() => setBreakdownView(null)}
                />
              )}
              {breakdownView === "service" && tracks?.service && (
                <ScoreBreakdown
                  title="Service & Consulting Readiness"
                  score={tracks.service.score}
                  confidence={tracks.service.confidence}
                  evidenceCoverage={tracks.service.evidence_coverage}
                  components={tracks.service.components}
                  label={tracks.service.label}
                />
              )}
              {breakdownView === "product" && tracks?.product && (
                <ScoreBreakdown
                  title="Product Engineering Readiness"
                  score={tracks.product.score}
                  confidence={tracks.product.confidence}
                  evidenceCoverage={tracks.product.evidence_coverage}
                  components={tracks.product.components}
                  label={tracks.product.label}
                />
              )}
            </div>
          )}
        </div>
      </div>

      {/* Bottom Diagnostics Section: OA SHAP & Counterfactual Simulator + Action Items */}
      <div ref={oaSectionRef} className="space-y-6">
        {oa_readiness && <OAModelExplanation oaReadiness={oa_readiness} />}

        <Card title="Targeted TnP Placement Action Items">
          {recommendations?.length > 0 ? (
            <div className="grid md:grid-cols-2 gap-3.5">
              {recommendations.map((rec, idx) => (
                <div
                  key={idx}
                  className="p-4 rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] flex items-start gap-3.5"
                >
                  <div className="w-7 h-7 rounded-lg bg-[#E7F0EA] border border-[#BBD4C3] text-[#1B4332] flex items-center justify-center text-xs font-mono tabular-nums font-bold shrink-0">
                    {idx + 1}
                  </div>
                  <div className="min-w-0">
                    <h4 className="text-xs font-semibold text-stone-900">{rec.title}</h4>
                    <p className="text-xs text-stone-600 mt-1 leading-relaxed">
                      {rec.description}
                    </p>
                    {rec.suggested_action && (
                      <p className="text-[11px] font-semibold text-[#1B4332] mt-2">
                        Recommended: {rec.suggested_action}
                      </p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              title="No urgent diagnostic actions flagged"
              description="Your evaluated baseline is aligned with upcoming drives. Check Campus Drives for role-specific requirements."
            />
          )}
        </Card>
      </div>
    </div>
  );
}

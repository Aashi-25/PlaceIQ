import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { motion, useReducedMotion } from "framer-motion";
import api from "../api/axios";
import { useResource } from "../components/Placement";
import ReadinessCard from "../components/ReadinessCard";
import ScoreBreakdown from "../components/ScoreBreakdown";
import OAModelExplanation from "../components/OAModelExplanation";
import RadarSkillChart from "../components/RadarSkillChart";
import InterviewReadinessModal from "../components/InterviewReadinessModal";
import { Badge, Button, Card, CardSkeleton, EmptyState, MetricSkeleton, useToast } from "../components/ui";
import { RollingNumber, staggerContainer, fadeUpItem, SMOOTH_SPRING, getMotionTransition } from "../components/motion";

export default function StudentDashboard() {
  const { data, loading, error } = useResource("/api/student/dashboard");
  const { data: interviewData } = useResource("/api/student/interview-readiness");
  const [breakdownView, setBreakdownView] = useState(null);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    if (!breakdownView) return;
    const onKeyDown = (e) => {
      if (e.key === "Escape") setBreakdownView(null);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [breakdownView]);
  const [downloadErr, setDownloadErr] = useState(null);
  const oaSectionRef = useRef(null);
  const toast = useToast();
  const prefersReducedMotion = useReducedMotion();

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
      toast.success("PDF report downloaded!");
    } catch (err) {
      let errMsg = "Failed to export report PDF. Please try again.";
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
      toast.error(errMsg);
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
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-1.5">
            <Badge variant="neutral" size="sm" className="font-mono tabular-nums">
              {student.branch || "CSE"} · Batch {student.batch || "2027"}
            </Badge>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-stone-900 tracking-tight">
            Hi, {student.name}
          </h1>
          <p className="text-xs sm:text-sm text-stone-500 mt-1">
            Your 3-step placement check: companies you qualify for, online test chance, and interview readiness.
          </p>
        </div>

        <Button
          variant="primary"
          size="md"
          loading={downloading}
          onClick={handleDownloadDossier}
          className="self-start sm:self-auto shrink-0"
          leftIcon={
            <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
            </svg>
          }
        >
          {downloading ? "Creating PDF..." : "Download Report (PDF)"}
        </Button>
      </div>

      {downloadErr && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-800">
          {downloadErr}
        </div>
      )}

      {/* Top KPI Bento Strip (4 cards) */}
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="show"
        className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4"
      >
        {/* KPI 1: Companies You Can Apply To */}
        <motion.div variants={fadeUpItem}>
          <Card className="flex flex-col justify-between h-full">
            <div>
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                  Companies You Can Apply To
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
                  {eligPct}% Open
                </Badge>
              </div>
              <p className="text-3xl font-bold tracking-tight font-mono tabular-nums text-[#1B4332]">
                <RollingNumber value={eligibility.eligible_companies} />{" "}
                <span className="text-base font-normal text-stone-400">
                  / {eligibility.total_companies}
                </span>
              </p>
              <p className="text-xs text-stone-500 mt-1">
                You qualify for {eligibility.eligible_companies} of {eligibility.total_companies} companies
              </p>
            </div>
            <div className="mt-4 pt-3 border-t border-[#EFE7DA]">
              <div className="flex justify-between text-[11px] mb-1.5">
                <span className="text-stone-500">Eligible share</span>
                <span className="font-mono tabular-nums font-semibold text-stone-800">{eligPct}%</span>
              </div>
              <div className="w-full h-1.5 rounded-full bg-[#EFE7DA] overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${eligPct}%` }}
                  transition={getMotionTransition(prefersReducedMotion, SMOOTH_SPRING)}
                  className="h-full rounded-full bg-[#1B4332]"
                />
              </div>
            </div>
          </Card>
        </motion.div>

        {/* KPI 2: Step 1 Eligibility */}
        <motion.div variants={fadeUpItem}>
          <Card className="flex flex-col justify-between h-full">
            <div>
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                  1. Eligibility Check
                </span>
                <Badge
                  variant={eligibility.blocked_companies === 0 ? "eligible" : "warning"}
                  dot
                  size="sm"
                >
                  {eligibility.blocked_companies === 0 ? "All Clear" : "Some Blocked"}
                </Badge>
              </div>
              <p className="text-3xl font-bold tracking-tight font-mono tabular-nums text-stone-900">
                <RollingNumber value={eligibility.blocked_companies} />
                <span className="text-sm font-sans font-medium text-stone-500 ml-1.5">blocked</span>
              </p>
              <p className="text-xs text-stone-500 mt-1 font-mono tabular-nums">
                CGPA {student.cgpa ?? "—"} · Backlogs {student.active_backlogs ?? 0}
              </p>
            </div>
            <div className="mt-4 pt-3 border-t border-[#EFE7DA]">
              <Link to="/student/eligibility">
                <Button variant="ghost" size="sm" className="w-full justify-between px-2 text-[#1B4332]" rightIcon={<span>→</span>}>
                  See blocked rules
                </Button>
              </Link>
            </div>
          </Card>
        </motion.div>

        {/* KPI 3: Step 2 Online Test Chance */}
        <motion.div variants={fadeUpItem}>
          <Card className="flex flex-col justify-between h-full">
            <div>
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                  2. Online Test Chance
                </span>
                <Badge
                  variant={
                    oaScore == null
                      ? "neutral"
                      : isOaReady
                        ? "eligible"
                        : isOaModerate
                          ? "warning"
                          : "blocked"
                  }
                  dot
                  size="sm"
                >
                  {oaScore == null ? "Needs Data" : isOaReady ? "Strong" : isOaModerate ? "Moderate" : "Needs Focus"}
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
                  {oaScore != null ? <RollingNumber value={oaScore} suffix="%" /> : "—"}
                </p>
              </div>
              <div className="w-full h-1.5 rounded-full bg-[#EFE7DA] overflow-hidden mt-2.5">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${Math.min(100, Math.max(0, oaScore ?? 0))}%` }}
                  transition={getMotionTransition(prefersReducedMotion, SMOOTH_SPRING)}
                  className={`h-full rounded-full ${
                    isOaReady ? "bg-[#1B4332]" : isOaModerate ? "bg-amber-500" : "bg-rose-500"
                  }`}
                />
              </div>
            </div>
            <div className="mt-4 pt-3 border-t border-[#EFE7DA]">
              <Button
                variant="ghost"
                size="sm"
                className="w-full justify-between px-2 text-[#1B4332]"
                rightIcon={<span>↓</span>}
                onClick={() => oaSectionRef.current?.scrollIntoView({ behavior: "smooth" })}
              >
                See what drives this
              </Button>
            </div>
          </Card>
        </motion.div>

        {/* KPI 4: Step 3 Interview Readiness */}
        <motion.div variants={fadeUpItem}>
          <Card className="flex flex-col justify-between h-full">
            <div>
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                  3. Interview Readiness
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
                {interviewScore != null ? <RollingNumber value={interviewScore} /> : "—"}
                {interviewScore != null && (
                  <span className="text-sm font-normal text-stone-400"> / 100</span>
                )}
              </p>
              <p className="text-xs text-stone-500 mt-1 font-mono tabular-nums">
                Profile data connected: {interviewData?.coverage_pct ?? 0}%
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
                See score details
              </Button>
            </div>
          </Card>
        </motion.div>
      </motion.div>

      {/* Main Asymmetric 2-Column Grid */}
      <div className="grid lg:grid-cols-12 gap-6 items-start">
        {/* Left Column (5 cols): Verdict & Track Readiness Cards */}
        <div className="lg:col-span-5 space-y-5">
          <Card
            title="What's Helping & Holding You Back"
            action={
              <Badge
                variant={isOaReady ? "eligible" : isOaModerate ? "warning" : "blocked"}
                dot
                size="md"
              >
                {isOaReady ? "Test Ready" : isOaModerate ? "Getting There" : "Needs Focus"}
              </Badge>
            }
          >
            <div className="space-y-4">
              {/* Strengths */}
              <div className="p-3.5 rounded-xl bg-[#E7F0EA]/65 border border-[#BBD4C3]/80 space-y-2">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-[#143325]">
                  What&apos;s Helping You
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
                  What&apos;s Holding You Back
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

          {/* Role-Focus Readiness Cards */}
          <div className="grid sm:grid-cols-2 lg:grid-cols-1 gap-4">
            {tracks?.product && (
              <ReadinessCard
                label="Coding & System-Intensive Roles"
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
                label="Aptitude & Core-CS Roles"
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
                label="Core Tech & Coding"
                score={technical_readiness.score}
                status={technical_readiness.status}
                confidence={technical_readiness.confidence}
                evidenceCoverage={technical_readiness.evidence_coverage}
                detail="Combined score from coding platforms, DSA, and projects."
              />
            )}
          </div>
        </div>

        {/* Right Column (7 cols): Placement Skill Radar */}
        <div className="lg:col-span-7 space-y-5">
          <RadarSkillChart
            skills={data.radar_skills || []}
            title="Your Skill Map"
            subtitle="See how your coding practice, core CS, projects, online tests, and academics stack up."
          />
        </div>
      </div>

      {/* Centered Modal Overlay for Score / Factor Breakdowns */}
      {breakdownView && (
        <div
          className="fixed inset-0 z-50 bg-stone-950/50 backdrop-blur-xs flex items-start justify-center p-4 sm:p-6 overflow-y-auto"
          onClick={() => setBreakdownView(null)}
        >
          <div
            className="w-full max-w-4xl my-6 space-y-3"
            onClick={(e) => e.stopPropagation()}
          >
            {breakdownView === "interview" && interviewData && (
              <InterviewReadinessModal
                readiness={interviewData}
                onClose={() => setBreakdownView(null)}
              />
            )}
            {(breakdownView === "service" || breakdownView === "product") && (
              <div className="bg-[#FFFDF9] rounded-3xl p-6 border border-[#E7DFD3] shadow-xl space-y-4">
                <div className="flex items-center justify-between border-b border-[#EFE7DA] pb-3">
                  <span className="text-xs font-bold uppercase tracking-wider text-stone-500">
                    Component Weights Breakdown
                  </span>
                  <button
                    onClick={() => setBreakdownView(null)}
                    className="w-8 h-8 rounded-full border border-[#DDD3C4] flex items-center justify-center text-stone-500 hover:text-stone-900 hover:bg-stone-100 cursor-pointer"
                    aria-label="Close breakdown"
                  >
                    ✕
                  </button>
                </div>
                {breakdownView === "service" && tracks?.service && (
                  <ScoreBreakdown
                    title="Aptitude & Core-CS Readiness"
                    score={tracks.service.score}
                    confidence={tracks.service.confidence}
                    evidenceCoverage={tracks.service.evidence_coverage}
                    components={tracks.service.components}
                    label={tracks.service.label}
                  />
                )}
                {breakdownView === "product" && tracks?.product && (
                  <ScoreBreakdown
                    title="Coding & System-Intensive Readiness"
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
      )}

      {/* Bottom Diagnostics Section: OA SHAP & Counterfactual Simulator + Action Items */}
      <div ref={oaSectionRef} className="space-y-6">
        {oa_readiness && <OAModelExplanation oaReadiness={oa_readiness} />}

        <Card title="Your Action Plan">
          {recommendations?.length > 0 ? (
            <div className="grid md:grid-cols-2 gap-3.5">
              {recommendations.map((rec, idx) => {
                const heading =
                  rec.title ||
                  (rec.factor ? rec.factor.replaceAll("_", " ") : `Action Step ${idx + 1}`);
                const body = rec.description || rec.message || rec.action || "";
                const priority = rec.priority ? String(rec.priority).toUpperCase() : null;

                return (
                  <div
                    key={idx}
                    className="p-4 rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] flex items-start gap-3.5"
                  >
                    <div className="w-7 h-7 rounded-lg bg-[#E7F0EA] border border-[#BBD4C3] text-[#1B4332] flex items-center justify-center text-xs font-mono tabular-nums font-bold shrink-0">
                      {idx + 1}
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-2">
                        <h4 className="text-xs font-semibold text-stone-900 capitalize truncate">
                          {heading}
                        </h4>
                        {priority && (
                          <Badge
                            variant={priority === "HIGH" ? "blocked" : "warning"}
                            size="sm"
                          >
                            {priority}
                          </Badge>
                        )}
                      </div>
                      {body && (
                        <p className="text-xs text-stone-600 mt-1.5 leading-relaxed">
                          {body}
                        </p>
                      )}
                      {rec.suggested_action && (
                        <p className="text-[11px] font-semibold text-[#1B4332] mt-2">
                          Next step: {rec.suggested_action}
                        </p>
                      )}
                    </div>
                  </div>
                );
              })}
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

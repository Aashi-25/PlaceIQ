import { useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/axios";
import { Card, PageTitle, State, useResource } from "../components/Placement";
import ReadinessCard from "../components/ReadinessCard";
import ScoreBreakdown from "../components/ScoreBreakdown";
import OAModelExplanation from "../components/OAModelExplanation";
import RadarSkillChart from "../components/RadarSkillChart";
import InterviewReadinessModal from "../components/InterviewReadinessModal";
import { motion } from "framer-motion";

export default function StudentDashboard() {
  const { data, loading, error } = useResource("/api/student/dashboard");
  const { data: interviewData } = useResource("/api/student/interview-readiness");
  const [breakdownView, setBreakdownView] = useState(null); // "service" | "product" | "technical" | "oa" | "interview" | null
  const [downloading, setDownloading] = useState(false);

  const handleDownloadDossier = async () => {
    setDownloading(true);
    try {
      const res = await api.get("/api/student/export-pdf", { responseType: "blob" });
      const blob = new Blob([res.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      const studentName = data?.student?.name ? data.student.name.replace(/\s+/g, "_") : "Candidate";
      link.setAttribute("download", `BPIT_PlaceIQ_Dossier_${studentName}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Dossier PDF download error:", err);
      let errMsg = "Failed to download dossier PDF. Please retry.";
      if (err.response?.data instanceof Blob) {
        try {
          const text = await err.response.data.text();
          const parsed = JSON.parse(text);
          if (parsed.detail) errMsg = `Failed to download PDF: ${parsed.detail}`;
        } catch (_) {}
      }
      alert(errMsg);
    } finally {
      setDownloading(false);
    }
  };

  if (loading || error || !data) {
    return (
      <div className="space-y-8">
        <State loading={loading} error={error} />
      </div>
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
    message,
  } = data;

  const eligPct = eligibility.total_companies
    ? Math.round((100 * eligibility.eligible_companies) / eligibility.total_companies)
    : null;

  const oaScore = oa_readiness?.score;
  const isOaReady = oaScore != null && oaScore >= 70;
  const isOaModerate = oaScore != null && oaScore >= 45 && oaScore < 70;

  const positiveDrivers = oa_readiness?.explanation?.positive_contributors || [];
  const negativeDrivers = oa_readiness?.explanation?.negative_contributors || [];
  const counterfactuals = oa_readiness?.counterfactuals || [];

  return (
    <div className="space-y-8">
      {/* ── SECTION 1: Header ────────────────────────────────────────── */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-extrabold uppercase tracking-wider">
              BPIT · Student Portal
            </span>
            <span className="text-xs text-stone-400 font-semibold">•</span>
            <span className="text-xs font-bold text-stone-500">
              {student.branch || "CSE"} • Batch {student.batch || "2026"}
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-stone-900 tracking-tight">
            Hi, {student.name}
          </h1>
          <p className="text-xs sm:text-sm text-stone-500 font-medium mt-0.5">
            Real-time readiness diagnostics across BPIT campus placement drives.
          </p>
        </div>

        <button
          disabled={downloading}
          onClick={handleDownloadDossier}
          className="flex items-center gap-2.5 px-5 py-3 rounded-2xl bg-stone-900 text-white hover:bg-emerald-800 text-xs font-bold shadow-md hover:shadow-lg transition-all cursor-pointer disabled:opacity-50"
          title="Download official placement readiness report in PDF"
        >
          <svg className="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
          </svg>
          <span>{downloading ? "Generating PDF..." : "Download Official Dossier (PDF)"}</span>
        </button>
      </div>

      {/* ── SECTION 2: Direct Diagnostic Verdict & Gap Analysis ────── */}
      <div className="bg-white rounded-[32px] p-6 sm:p-8 border border-stone-200 shadow-xs space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-stone-100 pb-5">
          <div>
            <span className="text-[10px] uppercase font-extrabold text-stone-400 tracking-widest block mb-1">
              Readiness Verdict &amp; Gap Analysis
            </span>
            <h2 className="text-xl font-extrabold text-stone-900">
              Are You Placement Ready?
            </h2>
          </div>

          <div className="flex items-center gap-3">
            {isOaReady ? (
              <span className="px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-xs font-extrabold uppercase tracking-wide flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                OA Ready · High Clearance Odds ({oaScore}%)
              </span>
            ) : isOaModerate ? (
              <span className="px-4 py-1.5 rounded-full bg-amber-100 text-amber-800 text-xs font-extrabold uppercase tracking-wide flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-amber-500" />
                Moderate Odds ({oaScore}%) · Targeted Practice Needed
              </span>
            ) : (
              <span className="px-4 py-1.5 rounded-full bg-rose-100 text-rose-800 text-xs font-extrabold uppercase tracking-wide flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-rose-500" />
                At-Risk for OA ({oaScore ?? 0}%) · Immediate Action Required
              </span>
            )}
          </div>
        </div>

        {/* 2-Column Breakdown: What Lifts You vs What Lacks */}
        <div className="grid md:grid-cols-2 gap-6">
          {/* Left Column: Strengths */}
          <div className="p-5 rounded-2xl bg-emerald-50/60 border border-emerald-100 space-y-3">
            <div className="flex items-center gap-2">
              <span className="w-6 h-6 rounded-full bg-emerald-200 text-emerald-900 flex items-center justify-center text-xs font-black">
                ✓
              </span>
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-emerald-900">
                Your Primary Strengths (What Lifts Your Odds)
              </h3>
            </div>

            {positiveDrivers.length > 0 ? (
              <div className="space-y-2 pt-1">
                {positiveDrivers.slice(0, 3).map((item, idx) => (
                  <div key={idx} className="flex items-start justify-between gap-3 text-xs">
                    <div>
                      <p className="font-bold text-stone-900">{item.feature}</p>
                      <p className="text-[11px] text-stone-600 mt-0.5">{item.description}</p>
                    </div>
                    {item.impact && (
                      <span className="font-extrabold font-mono text-emerald-700 shrink-0 bg-emerald-100 px-2 py-0.5 rounded-md">
                        +{Math.round(item.impact * 100)}%
                      </span>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-xs text-stone-600">
                {strengths?.length > 0 ? (
                  <ul className="list-disc list-inside space-y-1">
                    {strengths.slice(0, 3).map((s, idx) => (
                      <li key={idx} className="font-medium text-stone-800">{s}</li>
                    ))}
                  </ul>
                ) : (
                  <p>Complete mock assessments to populate verified skill strengths.</p>
                )}
              </div>
            )}
          </div>

          {/* Right Column: What You Lack (Gaps & Weaknesses) */}
          <div className="p-5 rounded-2xl bg-rose-50/60 border border-rose-100 space-y-3">
            <div className="flex items-center gap-2">
              <span className="w-6 h-6 rounded-full bg-rose-200 text-rose-900 flex items-center justify-center text-xs font-black">
                ⚠️
              </span>
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-rose-900">
                What You Lack (Areas Dragging You Down)
              </h3>
            </div>

            {negativeDrivers.length > 0 ? (
              <div className="space-y-2 pt-1">
                {negativeDrivers.slice(0, 3).map((item, idx) => (
                  <div key={idx} className="flex items-start justify-between gap-3 text-xs">
                    <div>
                      <p className="font-bold text-stone-900">{item.feature}</p>
                      <p className="text-[11px] text-stone-600 mt-0.5">{item.description}</p>
                    </div>
                    {item.impact && (
                      <span className="font-extrabold font-mono text-rose-700 shrink-0 bg-rose-100 px-2 py-0.5 rounded-md">
                        {Math.round(item.impact * 100)}%
                      </span>
                    )}
                  </div>
                ))}
              </div>
            ) : Object.keys(bottlenecks || {}).length > 0 ? (
              <div className="space-y-2 pt-1">
                {Object.entries(bottlenecks).slice(0, 3).map(([key, count], idx) => (
                  <div key={idx} className="flex items-center justify-between text-xs">
                    <span className="font-bold text-stone-800 capitalize">{key.replaceAll("_", " ")}</span>
                    <span className="text-[11px] font-bold text-rose-700 bg-rose-100 px-2 py-0.5 rounded-md">
                      Restricts {count} drives
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-stone-600">
                No critical skill gaps detected. You meet baseline requirements across evaluated dimensions.
              </p>
            )}
          </div>
        </div>

        {/* Action Recommendation Banner */}
        {counterfactuals.length > 0 ? (
          <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200/80 flex items-start gap-3">
            <span className="text-lg">🎯</span>
            <div className="text-xs text-amber-900">
              <strong className="font-bold">Immediate Prescription to Boost Odds: </strong>
              {counterfactuals[0]?.suggestion || counterfactuals[0]?.message || "Revise weak topic areas to elevate your clearance band."}
            </div>
          </div>
        ) : recommendations?.length > 0 ? (
          <div className="p-4 rounded-2xl bg-stone-50 border border-stone-200 flex items-start gap-3">
            <span className="text-lg">🎯</span>
            <div className="text-xs text-stone-800">
              <strong className="font-bold">Next Recommended Step: </strong>
              {recommendations[0]?.title}: {recommendations[0]?.description}
            </div>
          </div>
        ) : null}
      </div>

      {/* ── SECTION 3: The 3 Evaluation Gates ────────────────────────── */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-extrabold text-stone-900 tracking-tight">
            Stage-Gated Placement Diagnostics
          </h2>
          <span className="text-xs font-semibold text-stone-400">
            3-Tier Evaluation Architecture
          </span>
        </div>

        <div className="grid md:grid-cols-3 gap-5">
          {/* Gate 1 */}
          <div className="bg-white rounded-3xl p-6 border border-stone-200 shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="px-2.5 py-0.5 rounded-full bg-stone-100 text-stone-700 text-[10px] font-extrabold uppercase tracking-wider">
                  Gate 1
                </span>
                <span className="text-[10px] font-bold text-stone-400 uppercase tracking-wider">
                  Policy Filter
                </span>
              </div>
              <h3 className="text-sm font-extrabold text-stone-900">
                Campus Drive Eligibility
              </h3>
              <p className="text-xs text-stone-500 mt-1">
                Evaluation against academic cutoffs, branch criteria, and backlogs.
              </p>

              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-3xl font-black text-stone-900 font-mono">
                  {eligibility.eligible_companies} / {eligibility.total_companies}
                </span>
                <span className="text-xs font-bold text-stone-500">
                  Drives Eligible ({eligPct}%)
                </span>
              </div>
            </div>

            <div className="mt-5 pt-4 border-t border-stone-100 flex items-center justify-between text-xs">
              <span className="font-semibold text-rose-600">
                {eligibility.blocked_companies} Restricted
              </span>
              <Link
                to="/student/companies"
                className="font-bold text-emerald-700 hover:text-emerald-900"
              >
                Browse Drives →
              </Link>
            </div>
          </div>

          {/* Gate 2 */}
          <div className="bg-white rounded-3xl p-6 border border-stone-200 shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 text-[10px] font-extrabold uppercase tracking-wider border border-indigo-100">
                  Gate 2 · AI Predictor
                </span>
                <span className="text-[10px] font-bold text-indigo-600 uppercase tracking-wider">
                  SHAP Explainable
                </span>
              </div>
              <h3 className="text-sm font-extrabold text-stone-900">
                Online Assessment (OA) Odds
              </h3>
              <p className="text-xs text-stone-500 mt-1">
                ML-calibrated probability of clearing automated coding/aptitude tests.
              </p>

              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-3xl font-black text-indigo-600 font-mono">
                  {oaScore != null ? `${oaScore}%` : "Pending"}
                </span>
                <span className="text-xs font-bold text-stone-500">
                  Clearance Probability
                </span>
              </div>
            </div>

            <div className="mt-5 pt-4 border-t border-stone-100 flex items-center justify-between text-xs">
              <span className="font-semibold text-stone-500">
                Confidence: {oa_readiness?.confidence || "High"}
              </span>
              <button
                onClick={() => setBreakdownView("oa")}
                className="font-bold text-indigo-600 hover:text-indigo-800 cursor-pointer"
              >
                View SHAP Breakdown →
              </button>
            </div>
          </div>

          {/* Gate 3 */}
          <div className="bg-white rounded-3xl p-6 border border-stone-200 shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-800 text-[10px] font-extrabold uppercase tracking-wider border border-emerald-100">
                  Gate 3 · Technical
                </span>
                <span className="text-[10px] font-bold text-emerald-700 uppercase tracking-wider">
                  Verified Evidence
                </span>
              </div>
              <h3 className="text-sm font-extrabold text-stone-900">
                Interview Readiness Index
              </h3>
              <p className="text-xs text-stone-500 mt-1">
                Evaluation of authenticated projects, LeetCode ratings, and core CS.
              </p>

              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-3xl font-black text-emerald-600 font-mono">
                  {interviewData?.score != null ? `${interviewData.score}/100` : "Pending"}
                </span>
                <span className="text-xs font-bold text-stone-500">
                  Band: {interviewData?.band || "EVALUATED"}
                </span>
              </div>
            </div>

            <div className="mt-5 pt-4 border-t border-stone-100 flex items-center justify-between text-xs">
              <span className="font-semibold text-stone-500">
                Coverage: {interviewData?.coverage_pct ?? 100}%
              </span>
              <button
                onClick={() => setBreakdownView("interview")}
                className="font-bold text-emerald-700 hover:text-emerald-900 cursor-pointer"
              >
                Inspect Factors →
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* ── SECTION 4: Hiring Tracks (Product vs Service) ─────────────── */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-extrabold text-stone-900 tracking-tight">
              Hiring Track Alignment
            </h2>
            <p className="text-xs text-stone-500">
              Understanding your readiness across Product firms vs. Service &amp; Consulting firms.
            </p>
          </div>
        </div>

        <div className="grid md:grid-cols-2 gap-5">
          {/* Product Track Card */}
          <div className="bg-white rounded-3xl p-6 border border-stone-200 shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 text-xs font-extrabold uppercase tracking-wider border border-indigo-200">
                  Product Engineering Track
                </span>
                <span className="text-2xl font-black font-mono text-indigo-600">
                  {tracks?.product?.score != null ? `${tracks.product.score}%` : "N/A"}
                </span>
              </div>
              <p className="text-xs text-stone-600 leading-relaxed mt-2">
                <strong className="font-bold text-stone-800">Target Companies:</strong> Namma Yatri (15 LPA), Josh Technology (14.88 LPA), Info Edge (10 LPA), Travclan.
              </p>
              <p className="text-xs text-stone-500 mt-1">
                <strong className="font-bold text-stone-700">What It Demands:</strong> LeetCode Medium/Hard problem-solving, System Design, DSA speed, and live deployed GitHub projects.
              </p>
            </div>

            <div className="mt-5 pt-4 border-t border-stone-100 flex items-center justify-between text-xs">
              <span className="font-semibold text-stone-500">
                Status: {tracks?.product?.label || "Evaluated"}
              </span>
              <button
                onClick={() => setBreakdownView("product")}
                className="font-bold text-indigo-600 hover:text-indigo-800 cursor-pointer"
              >
                View Component Weights →
              </button>
            </div>
          </div>

          {/* Service Track Card */}
          <div className="bg-white rounded-3xl p-6 border border-stone-200 shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="px-3 py-1 rounded-full bg-amber-50 text-amber-800 text-xs font-extrabold uppercase tracking-wider border border-amber-200">
                  Service &amp; Consulting Track
                </span>
                <span className="text-2xl font-black font-mono text-amber-600">
                  {tracks?.service?.score != null ? `${tracks.service.score}%` : "N/A"}
                </span>
              </div>
              <p className="text-xs text-stone-600 leading-relaxed mt-2">
                <strong className="font-bold text-stone-800">Target Companies:</strong> CG Infinity (7 LPA), Consultadd (10 LPA), Gemini Solutions (7 LPA), Xcelore, RTDS.
              </p>
              <p className="text-xs text-stone-500 mt-1">
                <strong className="font-bold text-stone-700">What It Demands:</strong> High academic consistency (65–75%+ CGPA), general cognitive aptitude, core CS fundamentals, and Group Discussion.
              </p>
            </div>

            <div className="mt-5 pt-4 border-t border-stone-100 flex items-center justify-between text-xs">
              <span className="font-semibold text-stone-500">
                Status: {tracks?.service?.label || "Evaluated"}
              </span>
              <button
                onClick={() => setBreakdownView("service")}
                className="font-bold text-amber-700 hover:text-amber-900 cursor-pointer"
              >
                View Component Weights →
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* ── MODALS / OVERLAYS ────────────────────────────────────────── */}
      {breakdownView && (
        <div className="space-y-4">
          <div className="flex items-center justify-between bg-stone-100 px-4 py-2.5 rounded-2xl">
            <span className="text-xs font-bold text-stone-700 uppercase tracking-wider">
              Diagnostic Details View
            </span>
            <button
              onClick={() => setBreakdownView(null)}
              className="text-xs font-extrabold text-stone-700 hover:text-stone-900 cursor-pointer"
            >
              ✕ Close Overlay
            </button>
          </div>

          {breakdownView === "interview" && interviewData && (
            <InterviewReadinessModal
              readiness={interviewData}
              onClose={() => setBreakdownView(null)}
            />
          )}

          {breakdownView === "oa" && oa_readiness && (
            <OAModelExplanation
              oaReadiness={oa_readiness}
              onClose={() => setBreakdownView(null)}
            />
          )}

          {breakdownView === "service" && tracks?.service && (
            <ScoreBreakdown
              title="Service &amp; Consulting Readiness"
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

      {/* ── SECTION 5: Placement Skill Radar ─────────────────────────── */}
      <RadarSkillChart
        skills={data.radar_skills || []}
        title="BPIT Placement Readiness Radar"
        subtitle="Multi-dimensional spider polygon mapping competitive coding, core CS, project depth, engineering practice, OA, and academics."
      />

      {/* ── SECTION 6: Targeted TnP Recommendations ──────────────────── */}
      {recommendations?.length > 0 && (
        <Card title="Targeted TnP Placement Action Items">
          <div className="space-y-3">
            {recommendations.map((rec, idx) => (
              <div
                key={idx}
                className="p-4 rounded-2xl bg-stone-50 border border-stone-200/80 flex items-start gap-4"
              >
                <div className="w-8 h-8 rounded-xl bg-emerald-100 text-emerald-800 flex items-center justify-center text-xs font-black shrink-0">
                  {idx + 1}
                </div>
                <div>
                  <h4 className="text-xs font-extrabold text-stone-900">
                    {rec.title}
                  </h4>
                  <p className="text-xs text-stone-600 mt-0.5 leading-relaxed">
                    {rec.description}
                  </p>
                  {rec.suggested_action && (
                    <p className="text-[11px] font-bold text-emerald-700 mt-1.5">
                      Recommended Action: {rec.suggested_action}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

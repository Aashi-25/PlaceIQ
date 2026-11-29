import { useState } from "react";
import InterviewReadinessModal from "../components/InterviewReadinessModal";
import { Link, useParams } from "react-router-dom";
import api from "../api/axios";
import OAModelExplanation from "../components/OAModelExplanation";
import {
  Card,
  PageTitle,
  Metric,
  EligibilityTable,
  State,
  useResource,
} from "../components/Placement";

export default function StudentDetail() {
  const { id } = useParams();
  const [evidenceRev, setEvidenceRev] = useState(0);
  const { data, loading, error } = useResource(`/api/students/${id}/diagnosis`, evidenceRev);
  const { data: evidence, loading: evLoading, error: evError } = useResource(`/api/tpc/students/${id}/evidence`, evidenceRev);
  const { data: interviewReadiness } = useResource(`/api/tpc/students/${id}/interview-readiness`, evidenceRev);
  const [showInterviewModal, setShowInterviewModal] = useState(false);

  const [verifyingId, setVerifyingId] = useState(null);
  const [reviewNote, setReviewNote] = useState("");
  const [complexityInput, setComplexityInput] = useState("");
  const [autoCheckingId, setAutoCheckingId] = useState(null);
  const [inspectionReports, setInspectionReports] = useState({});
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  const handleDownloadDossier = async () => {
    setDownloadingPdf(true);
    try {
      const res = await api.get(`/api/tpc/students/${id}/export-pdf`, { responseType: "blob" });
      const blob = new Blob([res.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      const sName = data?.student?.name ? data.student.name.replace(/\s+/g, "_") : id;
      link.setAttribute("download", `PlaceIQ_Candidate_Dossier_${sName}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error("TPC Dossier export error:", err);
      let errMsg = "Failed to export student dossier PDF.";
      if (err.response?.data instanceof Blob) {
        try {
          const text = await err.response.data.text();
          const parsed = JSON.parse(text);
          if (parsed.detail) errMsg = `Failed to export PDF: ${parsed.detail}`;
        } catch (_) {}
      }
      alert(errMsg);
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleAutoCheck = async (projectId, apply = false) => {
    setAutoCheckingId(projectId);
    try {
      const res = await api.post(`/api/tpc/students/${id}/projects/${projectId}/auto-check?apply=${apply}`);
      setInspectionReports((prev) => ({
        ...prev,
        [projectId]: res.data.report,
      }));
      if (apply) {
        setEvidenceRev((r) => r + 1);
      }
    } catch (e) {
      alert(e.response?.data?.detail || "Automated inspection failed");
    } finally {
      setAutoCheckingId(null);
    }
  };

  const handleVerifyProject = async (projectId, status) => {
    try {
      const payload = {
        status,
        note: reviewNote.trim() || undefined,
        complexity_score: complexityInput ? parseFloat(complexityInput) : undefined,
      };
      await api.put(`/api/tpc/students/${id}/projects/${projectId}/verification`, payload);
      setVerifyingId(null);
      setReviewNote("");
      setComplexityInput("");
      setEvidenceRev((r) => r + 1);
    } catch (e) {
      alert(e.response?.data?.detail || "Failed to update project verification");
    }
  };

  const handleVerifyInternship = async (internshipId, status) => {
    try {
      const payload = {
        status,
        note: reviewNote.trim() || undefined,
      };
      await api.put(`/api/tpc/students/${id}/internships/${internshipId}/verification`, payload);
      setVerifyingId(null);
      setReviewNote("");
      setEvidenceRev((r) => r + 1);
    } catch (e) {
      alert(e.response?.data?.detail || "Failed to update internship verification");
    }
  };

  return (
    <div className="space-y-8">
      <State loading={loading} error={error} />
      {data && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <PageTitle
              title={data.student.name}
              subtitle={`${data.student.branch || "Branch unavailable"} / Batch ${data.student.batch || "unavailable"}`}
            />
            <button
              disabled={downloadingPdf}
              onClick={handleDownloadDossier}
              className="flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-stone-900 text-white hover:bg-emerald-800 text-xs font-bold shadow-md transition-all disabled:opacity-50"
              title="Export official student placement readiness dossier in PDF format"
            >
              <svg className="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
              </svg>
              <span>{downloadingPdf ? "Generating PDF..." : "Export Candidate Dossier (PDF)"}</span>
            </button>
          </div>
          <Card title="Student profile">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-5">
              {[
                ["CGPA", data.student.cgpa],
                ["10th %", data.student.marks_10],
                ["12th %", data.student.marks_12],
                ["Active backlogs", data.student.active_backlogs],
              ].map(([k, v]) => (
                <div key={k}>
                  <p className="text-xs uppercase text-stone-500">{k}</p>
                  <p className="text-2xl font-bold mt-2">{v ?? "Unknown"}</p>
                </div>
              ))}
            </div>
          </Card>
          <div className="grid md:grid-cols-3 gap-5">
            <Metric
              label="Opportunity lockout"
              value={
                data.eligibility.lockout_index == null
                  ? "Unavailable"
                  : `${data.eligibility.lockout_index}%`
              }
              detail={
                data.eligibility.is_complete
                  ? "Based on configured company-role opportunities"
                  : "Partial result: some criteria need verification"
              }
            />
            <Metric
              label="Eligible opportunities"
              value={`${data.eligibility.eligible_companies} / ${data.eligibility.total_companies}`}
            />
            <Metric
              label="Blocked opportunities"
              value={data.eligibility.blocked_companies}
              detail={`${data.eligibility.unknown_companies} unknown`}
            />
          </div>
          <p className="rounded-2xl bg-amber-50 border border-amber-200 p-5 text-amber-900">
            {data.message}
          </p>

          {/* EVIDENCE VERIFICATION WORKFLOW */}
          <Card title="Evidence Verification (Projects & Internships)">
            <p className="text-xs text-stone-500 mb-5">
              Review student-submitted technical claims. Verified evidence receives full weighting (1.0x), unverified submissions carry partial weighting (0.4x), and rejected items are zeroed.
            </p>

            {evLoading && <p className="text-xs text-stone-400">Loading student evidence...</p>}
            {evError && <p className="text-xs text-rose-500">Failed to load evidence: {evError}</p>}

            {evidence && (
              <div className="space-y-6">
                {/* Projects Review */}
                <div>
                  <h4 className="text-sm font-extrabold uppercase tracking-wider text-stone-700 mb-3 flex items-center gap-2">
                    <span>Submitted Projects</span>
                    <span className="text-xs font-mono font-bold text-stone-400">({evidence.projects?.length || 0})</span>
                  </h4>
                  {evidence.projects?.length ? (
                    <div className="space-y-4">
                      {evidence.projects.map((p) => {
                        const isSelected = verifyingId === p.id;
                        const vStatus = p.verification_status || (p.verified ? "TPC_VERIFIED" : "UNVERIFIED");
                        return (
                          <div key={p.id} className="p-4 rounded-2xl bg-stone-50 border border-stone-200 space-y-3">
                            <div className="flex flex-wrap items-start justify-between gap-3">
                              <div>
                                <div className="flex items-center gap-2.5">
                                  <p className="text-sm font-bold text-stone-900">{p.title}</p>
                                  <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider bg-stone-200 text-stone-700">
                                    {p.project_type?.replaceAll("_", " ")}
                                  </span>
                                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider border ${
                                    vStatus === "TPC_VERIFIED"
                                      ? "bg-emerald-100 text-emerald-800 border-emerald-300"
                                      : vStatus === "AUTO_VERIFIED"
                                      ? "bg-sky-100 text-sky-800 border-sky-300"
                                      : vStatus === "REJECTED"
                                      ? "bg-rose-100 text-rose-800 border-rose-300"
                                      : "bg-amber-100 text-amber-800 border-amber-300"
                                  }`}>
                                    {vStatus.replaceAll("_", " ")}
                                  </span>
                                </div>
                                {p.description && <p className="text-xs text-stone-600 mt-1 leading-relaxed">{p.description}</p>}
                              </div>
                              <div className="text-right">
                                {p.complexity_score != null && (
                                  <p className="text-xs font-mono font-bold text-emerald-700">
                                    Complexity: {Math.round(p.complexity_score)}/100
                                  </p>
                                )}
                              </div>
                            </div>

                            {/* Links & Tech Stack */}
                            <div className="flex flex-wrap items-center gap-4 text-xs">
                              {p.github_url && (
                                <a
                                  href={p.github_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-emerald-700 hover:text-emerald-900 font-bold underline flex items-center gap-1"
                                >
                                  <span>Repository</span> ↗
                                </a>
                              )}
                              {p.live_url && (
                                <a
                                  href={p.live_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-emerald-700 hover:text-emerald-900 font-bold underline flex items-center gap-1"
                                >
                                  <span>Live Deployment</span> ↗
                                </a>
                              )}
                              <div className="flex flex-wrap gap-1">
                                {(p.tech_stack || []).map((t) => (
                                  <span key={t} className="px-2 py-0.5 rounded bg-white border border-stone-200 text-[10px] font-medium text-stone-600">
                                    {t}
                                  </span>
                                ))}
                              </div>
                            </div>

                            {/* Verification Provenance / Notes */}
                            {(p.verified_by || p.verification_note) && (
                              <div className="pt-2 border-t border-stone-200/60 text-[11px] text-stone-500">
                                {p.verified_by && <span>Reviewed by: <strong className="text-stone-700">{p.verified_by}</strong></span>}
                                {p.verification_note && <span className="ml-2 italic">— "{p.verification_note}"</span>}
                              </div>
                            )}

                            {/* Automated Evidence Audit Report Result */}
                            {inspectionReports[p.id] && (
                              <div className="p-3 rounded-xl bg-white border border-stone-200 text-xs space-y-2">
                                <div className="flex items-center justify-between">
                                  <span className="font-bold text-stone-800 flex items-center gap-1.5">
                                    <span className="w-2 h-2 rounded-full bg-sky-500 animate-pulse" />
                                    Automated Evidence Audit
                                  </span>
                                  <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                                    inspectionReports[p.id].verdict.startsWith("PASSED")
                                      ? "bg-emerald-100 text-emerald-800"
                                      : "bg-rose-100 text-rose-800"
                                  }`}>
                                    {inspectionReports[p.id].verdict}
                                  </span>
                                </div>
                                <div className="grid sm:grid-cols-2 gap-2 text-[11px]">
                                  <div className="p-2 rounded bg-stone-50 border border-stone-150">
                                    <p className="font-semibold text-stone-700">Deployment Health</p>
                                    <p className="text-stone-500 mt-0.5">
                                      {inspectionReports[p.id].live_url_check?.is_live
                                        ? `🟢 HTTP ${inspectionReports[p.id].live_url_check.status_code} (${inspectionReports[p.id].live_url_check.response_time_ms}ms)`
                                        : `🔴 ${inspectionReports[p.id].live_url_check?.reason}`}
                                    </p>
                                  </div>
                                  <div className="p-2 rounded bg-stone-50 border border-stone-150">
                                    <p className="font-semibold text-stone-700">GitHub Repository</p>
                                    <p className="text-stone-500 mt-0.5">
                                      {inspectionReports[p.id].github_check?.exists
                                        ? `🟢 ${inspectionReports[p.id].github_check.primary_language || 'Code'} (${inspectionReports[p.id].github_check.stars} ★, ${inspectionReports[p.id].github_check.is_fork ? 'Fork' : 'Original'})`
                                        : `⚪ ${inspectionReports[p.id].github_check?.reason}`}
                                    </p>
                                  </div>
                                </div>
                                <p className="text-[11px] text-stone-600 italic">
                                  {inspectionReports[p.id].summary}
                                </p>
                              </div>
                            )}

                            {/* Coordinator Actions */}
                            <div className="pt-2 flex flex-wrap items-center gap-2">
                              {isSelected ? (
                                <div className="w-full space-y-2.5 pt-2 border-t border-stone-200">
                                  <div className="grid sm:grid-cols-2 gap-2">
                                    <input
                                      type="text"
                                      placeholder="Verification note (e.g. Code reviewed, live URL verified)"
                                      className="text-xs px-3 py-1.5 rounded-xl border border-stone-300 bg-white w-full"
                                      value={reviewNote}
                                      onChange={(e) => setReviewNote(e.target.value)}
                                    />
                                    <input
                                      type="number"
                                      placeholder="Optional complexity override (0-100)"
                                      className="text-xs px-3 py-1.5 rounded-xl border border-stone-300 bg-white w-full"
                                      value={complexityInput}
                                      onChange={(e) => setComplexityInput(e.target.value)}
                                    />
                                  </div>
                                  <div className="flex items-center gap-2">
                                    <button
                                      onClick={() => handleVerifyProject(p.id, "TPC_VERIFIED")}
                                      className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold transition-colors"
                                    >
                                      Confirm TnP Verified (1.0x)
                                    </button>
                                    <button
                                      onClick={() => handleVerifyProject(p.id, "REJECTED")}
                                      className="px-3 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold transition-colors"
                                    >
                                      Reject Evidence (0.0x)
                                    </button>
                                    <button
                                      onClick={() => handleVerifyProject(p.id, "UNVERIFIED")}
                                      className="px-3 py-1.5 rounded-xl bg-stone-200 hover:bg-stone-300 text-stone-700 text-xs font-bold transition-colors"
                                    >
                                      Reset to Unverified
                                    </button>
                                    <button
                                      onClick={() => {
                                        setVerifyingId(null);
                                        setReviewNote("");
                                        setComplexityInput("");
                                      }}
                                      className="px-2 py-1 text-xs text-stone-500 hover:text-stone-700"
                                    >
                                      Cancel
                                    </button>
                                  </div>
                                </div>
                              ) : (
                                <>
                                  <button
                                    onClick={() => {
                                      setVerifyingId(p.id);
                                      setReviewNote(p.verification_note || "");
                                      setComplexityInput(p.complexity_score != null ? String(p.complexity_score) : "");
                                    }}
                                    className="px-3 py-1 rounded-xl bg-white border border-stone-300 hover:border-emerald-500 text-stone-800 text-xs font-bold shadow-2xs transition-colors"
                                  >
                                    Review / Change Status
                                  </button>
                                  <button
                                    disabled={autoCheckingId === p.id}
                                    onClick={() => handleAutoCheck(p.id, false)}
                                    className="px-3 py-1 rounded-xl bg-sky-50 text-sky-800 border border-sky-200 hover:bg-sky-100 text-xs font-bold transition-colors flex items-center gap-1.5 disabled:opacity-50"
                                    title="Audit live URL response and inspect GitHub repository metadata"
                                  >
                                    {autoCheckingId === p.id ? (
                                      <>
                                        <span className="w-1.5 h-1.5 rounded-full bg-sky-600 animate-ping" />
                                        <span>Auditing...</span>
                                      </>
                                    ) : (
                                      <>
                                        <span>Auto-Inspect</span> ⚡
                                      </>
                                    )}
                                  </button>
                                  {vStatus !== "AUTO_VERIFIED" && vStatus !== "TPC_VERIFIED" && (
                                    <button
                                      disabled={autoCheckingId === p.id}
                                      onClick={() => handleAutoCheck(p.id, true)}
                                      className="px-3 py-1 rounded-xl bg-stone-900 text-white hover:bg-emerald-700 text-xs font-bold transition-colors flex items-center gap-1 disabled:opacity-50"
                                      title="Run automated audit and apply verified status if checks pass"
                                    >
                                      Auto-Verify ✓
                                    </button>
                                  )}
                                  {vStatus !== "TPC_VERIFIED" && (
                                    <button
                                      onClick={() => handleVerifyProject(p.id, "TPC_VERIFIED")}
                                      className="px-3 py-1 rounded-xl bg-emerald-50 text-emerald-800 border border-emerald-200 hover:bg-emerald-100 text-xs font-bold transition-colors"
                                    >
                                      Quick Verify ✓
                                    </button>
                                  )}
                                  {vStatus !== "REJECTED" && (
                                    <button
                                      onClick={() => handleVerifyProject(p.id, "REJECTED")}
                                      className="px-3 py-1 rounded-xl bg-rose-50 text-rose-800 border border-rose-200 hover:bg-rose-100 text-xs font-bold transition-colors"
                                    >
                                      Quick Reject ✗
                                    </button>
                                  )}
                                </>
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <p className="text-xs text-stone-400 italic">No project submissions added by student yet.</p>
                  )}
                </div>

                {/* Internships Review */}
                <div className="pt-4 border-t border-stone-200">
                  <h4 className="text-sm font-extrabold uppercase tracking-wider text-stone-700 mb-3 flex items-center gap-2">
                    <span>Submitted Internships</span>
                    <span className="text-xs font-mono font-bold text-stone-400">({evidence.internships?.length || 0})</span>
                  </h4>
                  {evidence.internships?.length ? (
                    <div className="space-y-4">
                      {evidence.internships.map((i) => {
                        const isSelected = verifyingId === i.id;
                        const vStatus = i.verification_status || "UNVERIFIED";
                        return (
                          <div key={i.id} className="p-4 rounded-2xl bg-stone-50 border border-stone-200 space-y-3">
                            <div className="flex flex-wrap items-start justify-between gap-3">
                              <div>
                                <div className="flex items-center gap-2.5">
                                  <p className="text-sm font-bold text-stone-900">{i.company_name}</p>
                                  <span className="text-xs text-stone-600 font-semibold">• {i.role}</span>
                                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider border ${
                                    vStatus === "VERIFIED"
                                      ? "bg-emerald-100 text-emerald-800 border-emerald-300"
                                      : vStatus === "REJECTED"
                                      ? "bg-rose-100 text-rose-800 border-rose-300"
                                      : "bg-amber-100 text-amber-800 border-amber-300"
                                  }`}>
                                    {vStatus}
                                  </span>
                                </div>
                                <p className="text-xs text-stone-500 mt-1">
                                  Duration: {i.duration_months ? `${i.duration_months} months` : "Not specified"}
                                  {i.start_date && ` (${i.start_date} to ${i.end_date || "Present"})`}
                                </p>
                                {i.description && <p className="text-xs text-stone-600 mt-1.5 leading-relaxed">{i.description}</p>}
                              </div>
                            </div>

                            {/* Tech Stack */}
                            <div className="flex flex-wrap gap-1">
                              {(i.tech_stack || []).map((t) => (
                                <span key={t} className="px-2 py-0.5 rounded bg-white border border-stone-200 text-[10px] font-medium text-stone-600">
                                  {t}
                                </span>
                              ))}
                            </div>

                            {/* Review Notes */}
                            {(i.verified_by || i.verification_note) && (
                              <div className="pt-2 border-t border-stone-200/60 text-[11px] text-stone-500">
                                {i.verified_by && <span>Reviewed by: <strong className="text-stone-700">{i.verified_by}</strong></span>}
                                {i.verification_note && <span className="ml-2 italic">— "{i.verification_note}"</span>}
                              </div>
                            )}

                            {/* Actions */}
                            <div className="pt-2 flex flex-wrap items-center gap-2">
                              {isSelected ? (
                                <div className="w-full space-y-2.5 pt-2 border-t border-stone-200">
                                  <input
                                    type="text"
                                    placeholder="Verification note (e.g. Offer letter and completion certificate checked)"
                                    className="text-xs px-3 py-1.5 rounded-xl border border-stone-300 bg-white w-full"
                                    value={reviewNote}
                                    onChange={(e) => setReviewNote(e.target.value)}
                                  />
                                  <div className="flex items-center gap-2">
                                    <button
                                      onClick={() => handleVerifyInternship(i.id, "VERIFIED")}
                                      className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold transition-colors"
                                    >
                                      Confirm Verified (1.0x)
                                    </button>
                                    <button
                                      onClick={() => handleVerifyInternship(i.id, "REJECTED")}
                                      className="px-3 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold transition-colors"
                                    >
                                      Reject (0.0x)
                                    </button>
                                    <button
                                      onClick={() => handleVerifyInternship(i.id, "UNVERIFIED")}
                                      className="px-3 py-1.5 rounded-xl bg-stone-200 hover:bg-stone-300 text-stone-700 text-xs font-bold transition-colors"
                                    >
                                      Reset to Unverified
                                    </button>
                                    <button
                                      onClick={() => {
                                        setVerifyingId(null);
                                        setReviewNote("");
                                      }}
                                      className="px-2 py-1 text-xs text-stone-500 hover:text-stone-700"
                                    >
                                      Cancel
                                    </button>
                                  </div>
                                </div>
                              ) : (
                                <>
                                  <button
                                    onClick={() => {
                                      setVerifyingId(i.id);
                                      setReviewNote(i.verification_note || "");
                                    }}
                                    className="px-3 py-1 rounded-xl bg-white border border-stone-300 hover:border-emerald-500 text-stone-800 text-xs font-bold shadow-2xs transition-colors"
                                  >
                                    Review / Change Status
                                  </button>
                                  {vStatus !== "VERIFIED" && (
                                    <button
                                      onClick={() => handleVerifyInternship(i.id, "VERIFIED")}
                                      className="px-3 py-1 rounded-xl bg-emerald-50 text-emerald-800 border border-emerald-200 hover:bg-emerald-100 text-xs font-bold transition-colors"
                                    >
                                      Quick Verify ✓
                                    </button>
                                  )}
                                  {vStatus !== "REJECTED" && (
                                    <button
                                      onClick={() => handleVerifyInternship(i.id, "REJECTED")}
                                      className="px-3 py-1 rounded-xl bg-rose-50 text-rose-800 border border-rose-200 hover:bg-rose-100 text-xs font-bold transition-colors"
                                    >
                                      Quick Reject ✗
                                    </button>
                                  )}
                                </>
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <p className="text-xs text-stone-400 italic">No internship submissions added by student yet.</p>
                  )}
                </div>
              </div>
            )}
          </Card>

          <Card title="Company eligibility">
            <EligibilityTable companies={data.companies} />
          </Card>
          <Card title="Recruitment history">
            {data.funnel.history.length ? (
              <div className="space-y-4">
                {data.funnel.history.map((r) => (
                  <div
                    key={r.id}
                    className="flex flex-wrap gap-3 justify-between border-b pb-4"
                  >
                    <div>
                      <strong>
                        {r.company_name} / {r.role_name}
                      </strong>
                      <p className="text-sm text-stone-500">
                        {r.visit_date} / Round {r.round_order}: {r.round_name}
                      </p>
                    </div>
                    <span className="text-sm font-bold">
                      {r.status.replaceAll("_", " ")}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-stone-500">
                No recruitment round history has been imported for this student.
              </p>
            )}
          </Card>
                      {showInterviewModal && interviewReadiness && (
              <div className="fixed inset-0 z-50 bg-stone-900/40 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto">
                <div className="max-w-4xl w-full my-8">
                  <InterviewReadinessModal
                    readiness={interviewReadiness}
                    onClose={() => setShowInterviewModal(false)}
                  />
                </div>
              </div>
            )}
            <div className="grid md:grid-cols-2 gap-6">
            <Card title="OA clearance readiness">
              <div className="flex flex-wrap items-center gap-2 mb-2">
                {data.funnel.oa_readiness.status && (
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider border ${
                      data.funnel.oa_readiness.status === "DEMO_MODEL"
                        ? "bg-purple-50 text-purple-700 border-purple-200"
                        : data.funnel.oa_readiness.status === "MODEL"
                          ? "bg-indigo-50 text-indigo-700 border-indigo-200"
                          : "bg-stone-100 text-stone-600 border-stone-200"
                    }`}
                  >
                    {data.funnel.oa_readiness.status}
                  </span>
                )}
                {data.funnel.oa_readiness.model_name && (
                  <span className="text-xs font-mono text-stone-500">
                    {data.funnel.oa_readiness.model_name}
                    {data.funnel.oa_readiness.model_version ? ` • ${data.funnel.oa_readiness.model_version}` : ""}
                  </span>
                )}
              </div>
              {data.funnel.oa_readiness.score != null && (
                <p className="text-2xl font-bold mb-2">{data.funnel.oa_readiness.score}% estimated OA clearance</p>
              )}
              <p className="text-stone-500">
                {data.funnel.oa_readiness.message}
              </p>
            </Card>
            <Card title="Technical readiness indicator">
              <p className="text-stone-500">
                {data.technical_readiness.score == null ? "Not enough technical evidence yet." : `${data.technical_readiness.score} / 100 — ${data.technical_readiness.status}; evidence coverage ${data.technical_readiness.evidence_coverage}%.`}
              </p>
            </Card>
            <Card title="Service / product readiness">
              <p className="text-stone-500">
                Service: {data.tracks.service.score ?? "Unavailable"} / 100 ({data.tracks.service.status}); evidence coverage {data.tracks.service.evidence_coverage}%.
              </p>
              <p className="text-stone-500 mt-2">
                Product: {data.tracks.product.score ?? "Unavailable"} / 100 ({data.tracks.product.status}); evidence coverage {data.tracks.product.evidence_coverage}%.
              </p>
              <p className="text-xs text-stone-500 mt-2">
                Heuristic readiness indicators; eligibility is deterministic policy.
              </p>
            </Card>
            <Card title="Explanation">
              {["MODEL", "DEMO_MODEL"].includes(data.oa_readiness.status) && (
                <OAModelExplanation oaReadiness={data.oa_readiness} />
              )}
              <p className="text-stone-500">
                {data.explanation_status} Exact restrictions are listed in the
                company table above.
              </p>
            </Card>
          </div>
          <Card title="Recommended actions">
            {data.recommendations.length ? (
              data.recommendations.map((a) => (
                <div key={a.factor} className="border-b border-stone-100 py-4">
                  <span className="text-xs uppercase text-emerald-700 font-bold">
                    {a.priority} priority
                  </span>
                  <p className="mt-2">{a.message}</p>
                </div>
              ))
            ) : (
              <p className="text-stone-500">
                No policy-specific actions identified from available data.
              </p>
            )}
            <Link
              className="inline-block mt-5 text-emerald-700 font-bold"
              to="/interventions"
            >
              View readiness action plans
            </Link>
          </Card>
        </>
      )}
    </div>
  );
}

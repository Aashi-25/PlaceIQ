import { useState, useEffect, useCallback } from "react";
import { Card, PageTitle, State, useResource, inputClass, buttonClass } from "../components/Placement";
import api from "../api/axios";

const PROJECT_TYPES = ["FULL_STACK", "BACKEND", "FRONTEND", "ML", "AI", "MOBILE", "SYSTEMS", "OTHER"];

export default function StudentProfile() {
  const [revision, setRevision] = useState(0);
  const reload = useCallback(() => setRevision(r => r + 1), []);

  return (
    <div className="space-y-8">
      <PageTitle
        title="My skill profile"
        subtitle="Connect coding platforms, add projects and internships. Official academic records are managed by your institution."
      />
      <PlatformHandles revision={revision} onSave={reload} />
      <ProjectsSection revision={revision} onSave={reload} />
      <InternshipsSection revision={revision} onSave={reload} />
    </div>
  );
}

/* ── Platform Handles Section ────────────────────────────── */

function extractHandle(key, val) {
  if (!val) return "";
  let s = val.trim().split("?")[0].split("#")[0].replace(/\/+$/, "");
  if (!s) return "";
  if (s.includes("codeforces.com")) {
    const m = s.match(/codeforces\.com\/(?:profile\/)?([^/?#]+)/i);
    return m ? m[1] : s;
  }
  if (s.includes("leetcode.com")) {
    const m = s.match(/leetcode\.com\/(?:u\/)?([^/?#]+)/i);
    return m ? m[1] : s;
  }
  if (s.includes("codechef.com")) {
    const m = s.match(/codechef\.com\/(?:users\/)?([^/?#]+)/i);
    return m ? m[1] : s;
  }
  if (s.includes("github.com")) {
    const m = s.match(/github\.com\/([^/?#]+)/i);
    return m ? m[1] : s;
  }
  if (s.includes("/")) return s.split("/").pop().replace(/^@/, "");
  return s.replace(/^@/, "");
}

function PlatformHandles({ revision, onSave }) {
  const { data, loading, error } = useResource("/api/student/developer-profile", revision);
  const [form, setForm] = useState({
    leetcode_username: "", codeforces_handle: "", codechef_username: "",
    github_username: "", portfolio_url: "",
  });
  const [saving, setSaving] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [syncResult, setSyncResult] = useState(null);
  const [msg, setMsg] = useState(null);

  useEffect(() => {
    if (data && data.exists) {
      setForm({
        leetcode_username: data.leetcode_username || "",
        codeforces_handle: data.codeforces_handle || "",
        codechef_username: data.codechef_username || "",
        github_username: data.github_username || "",
        portfolio_url: (data.portfolio_url && !data.portfolio_url.includes("github.com/")) ? data.portfolio_url : "",
      });
    }
  }, [data]);

  const handleSave = async () => {
    setSaving(true);
    setMsg(null);
    try {
      await api.put("/api/student/developer-profile", form);
      setMsg("Handles saved successfully");
      onSave();
    } catch (e) {
      setMsg(e.response?.data?.detail || "Failed to save");
    }
    setSaving(false);
  };

  const handleSync = async () => {
    setSyncing(true);
    setSyncResult(null);
    try {
      const { data: result } = await api.post("/api/student/platforms/sync");
      setSyncResult(result.results);
      onSave();
    } catch (e) {
      setSyncResult({ error: e.response?.data?.detail || "Sync failed" });
    }
    setSyncing(false);
  };

  return (
    <>
      <State loading={loading} error={error} />
      {(data || !loading) && (
        <Card title="Coding platform handles">
          <p className="text-xs text-stone-500 mb-4">
            Enter your usernames or paste full profile URLs (e.g. <code>https://leetcode.com/u/your_user</code>).
            PlaceIQ automatically parses URLs and scrapes public ratings, ranks, and solved counts.
          </p>
          <div className="grid sm:grid-cols-2 gap-4">
            {[
              { key: "leetcode_username", label: "LeetCode (Handle or URL)", placeholder: "e.g. neal_wu or https://leetcode.com/u/neal_wu" },
              { key: "codeforces_handle", label: "Codeforces (Handle or URL)", placeholder: "e.g. tourist or https://codeforces.com/profile/tourist" },
              { key: "codechef_username", label: "CodeChef (Handle or URL)", placeholder: "e.g. gennady or https://www.codechef.com/users/gennady" },
              { key: "github_username", label: "GitHub (Handle or URL)", placeholder: "e.g. torvalds or https://github.com/torvalds" },
              { key: "portfolio_url", label: "Portfolio URL (Optional)", placeholder: "https://yourportfolio.com" },
            ].map(({ key, label, placeholder }) => {
              const detected = key !== "portfolio_url" ? extractHandle(key, form[key]) : "";
              const isUrl = form[key] && (form[key].includes("http") || form[key].includes("/"));
              return (
                <div key={key}>
                  <label className="block text-xs font-bold uppercase tracking-wider text-stone-600 mb-1">{label}</label>
                  <input
                    className={inputClass}
                    value={form[key]}
                    onChange={e => setForm({ ...form, [key]: e.target.value })}
                    placeholder={placeholder}
                  />
                  {key !== "portfolio_url" && isUrl && detected && (
                    <p className="text-[11px] font-mono text-emerald-700 mt-1 flex items-center gap-1 font-semibold">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 shrink-0" />
                      Detected handle: <span className="bg-emerald-100 text-emerald-900 px-1.5 py-0.5 rounded-md font-bold">{detected}</span>
                    </p>
                  )}
                </div>
              );
            })}
          </div>
          <div className="flex flex-wrap items-center gap-3 mt-5">
            <button className={buttonClass} onClick={handleSave} disabled={saving}>
              {saving ? "Saving..." : "Save handles"}
            </button>
            <button
              className={`${buttonClass} bg-emerald-600 hover:bg-emerald-700`}
              onClick={handleSync}
              disabled={syncing || !data?.exists}
            >
              {syncing ? "Syncing..." : "Sync platform data"}
            </button>
            <button
              type="button"
              className="px-4 py-2.5 rounded-full text-xs font-bold uppercase tracking-wider bg-stone-100 hover:bg-stone-200 text-stone-700 border border-stone-300 transition-colors shadow-2xs"
              title="Clear all fields to enter fresh handles or test someone else's profile"
              onClick={() => {
                setForm({
                  leetcode_username: "",
                  codeforces_handle: "",
                  codechef_username: "",
                  github_username: "",
                  portfolio_url: "",
                });
                setMsg(null);
              }}
            >
              Clear fields
            </button>
            <button
              type="button"
              className="px-4 py-2.5 rounded-full text-xs font-bold uppercase tracking-wider bg-stone-100 hover:bg-stone-200 text-stone-700 border border-stone-300 transition-colors shadow-2xs"
              title="Pre-populate with real, highly-rated active profiles to test full live fetching"
              onClick={() => {
                setForm({
                  leetcode_username: "https://leetcode.com/u/neal_wu",
                  codeforces_handle: "https://codeforces.com/profile/tourist",
                  codechef_username: "https://www.codechef.com/users/gennady.korotkevich",
                  github_username: "https://github.com/torvalds",
                  portfolio_url: "",
                });
              }}
            >
              ⚡ Load Active Test Profiles
            </button>
          </div>
          {msg && <p className="text-xs font-bold text-emerald-700 mt-3">{msg}</p>}

          {/* Sync Cooldown Notice */}
          {data?.exists && data.last_synced_at && (
            <div className="mt-3 flex items-center gap-2 text-xs text-stone-500">
              <span className="w-1.5 h-1.5 rounded-full bg-stone-400" />
              <span>
                Last synced: {Math.max(0, Math.floor((Date.now() - new Date(data.last_synced_at).getTime()) / 60000))}m ago
              </span>
              {Date.now() - new Date(data.last_synced_at).getTime() < 300000 ? (
                <span className="text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full text-[10px] font-bold border border-amber-200">
                  Cooldown active (5m interval) — Next refresh in {Math.ceil((300000 - (Date.now() - new Date(data.last_synced_at).getTime())) / 60000)}m
                </span>
              ) : (
                <span className="text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full text-[10px] font-bold border border-emerald-200">
                  Ready to refresh
                </span>
              )}
            </div>
          )}

          {syncResult && !syncResult.error && (
            <div className="mt-4 p-4 rounded-2xl bg-stone-50 border border-stone-200 space-y-2.5">
              <div className="flex items-center justify-between">
                <p className="text-xs font-bold uppercase tracking-wider text-stone-500">
                  Public Profile Sync Provenance
                </p>
                <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-stone-200/80 text-stone-600">
                  Auto-Synced Public Profiles (Self-Declared)
                </span>
              </div>
              {Object.entries(syncResult).map(([platform, result]) => (
                <div key={platform} className="flex flex-wrap items-center gap-2 py-1.5 border-b border-stone-100 last:border-none">
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider ${
                    result.status === "SUCCESS"
                      ? "bg-emerald-100 text-emerald-800 border border-emerald-300"
                      : result.status === "NOT_FOUND"
                      ? "bg-rose-100 text-rose-800 border border-rose-300"
                      : "bg-amber-100 text-amber-800 border border-amber-300"
                  }`}>
                    {result.status}
                  </span>
                  {result.source && (
                    <span className="px-1.5 py-0.5 rounded bg-stone-200/70 text-[9px] font-mono font-bold text-stone-600">
                      {result.source}
                    </span>
                  )}
                  <span className="text-xs font-extrabold capitalize text-stone-900">{platform}:</span>
                  <span className="text-xs text-stone-600 font-medium">
                    {result.rating ? `Rating: ${result.rating}${result.rank ? ` (${result.rank})` : ""}` : ""}
                    {result.total_solved != null ? ` • ${result.total_solved} solved (E:${result.easy || 0} M:${result.medium || 0} H:${result.hard || 0})` : ""}
                    {result.recent_unique_solved != null ? ` • ${result.recent_unique_solved} recent solved` : ""}
                    {result.public_repos != null ? ` • ${result.public_repos} repos` : ""}
                    {result.note ? ` • ${result.note}` : ""}
                    {result.message ? ` — ${result.message}` : ""}
                  </span>
                </div>
              ))}
              <p className="text-[10px] text-stone-400 italic pt-1">
                * Note: Public profile sync extracts open statistics; account ownership remains self-declared.
              </p>
            </div>
          )}
          {syncResult?.error && (
            <p className="text-xs font-bold text-rose-600 mt-3">{syncResult.error}</p>
          )}

          {/* Show synced stats if available */}
          {data?.exists && data.last_synced_at && (
            <div className="mt-5 pt-4 border-t border-stone-100">
              <div className="flex items-center justify-between mb-3">
                <p className="text-xs font-bold uppercase tracking-wider text-stone-400">
                  Last synced: {new Date(data.last_synced_at).toLocaleString()}
                </p>
                <span className="text-[10px] font-semibold text-stone-400">
                  Provenance: Public APIs / Self-Declared Handles
                </span>
              </div>
              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {data.leetcode_username && (
                  <StatCard label="LeetCode" stats={[
                    ["Solved", data.leetcode_total_solved],
                    ["Easy", data.leetcode_easy],
                    ["Medium", data.leetcode_medium],
                    ["Hard", data.leetcode_hard],
                    ["Contest Rating", data.leetcode_contest_rating ? Math.round(data.leetcode_contest_rating) : null],
                  ]} />
                )}
                {data.codeforces_handle && (
                  <StatCard label="Codeforces" stats={[
                    ["Rating", data.codeforces_rating],
                    ["Max Rating", data.codeforces_max_rating],
                    ["Rank", data.codeforces_rank],
                    ["Contests", data.codeforces_contests],
                    ["Recent Solved (100 subs)", data.codeforces_recent_unique_solved ?? data.codeforces_solved_count],
                  ]} />
                )}
                {data.codechef_username && (
                  <StatCard label="CodeChef" stats={[
                    ["Rating", data.codechef_rating],
                    ["Highest", data.codechef_highest_rating],
                    ["Stars", data.codechef_stars],
                    ["Contests", data.codechef_contests],
                  ]} />
                )}
                {data.github_username && (
                  <StatCard label="GitHub" stats={[
                    ["Public Repos", data.github_public_repos],
                    ["Activity Signal", data.github_contributions_signal ? `${Math.round(data.github_contributions_signal)}/100` : null],
                  ]} />
                )}
              </div>
            </div>
          )}
        </Card>
      )}
    </>
  );
}

function StatCard({ label, stats }) {
  return (
    <div className="rounded-2xl bg-stone-50 border border-stone-200 p-4">
      <p className="text-xs font-bold uppercase tracking-wider text-stone-500 mb-2">{label}</p>
      {stats.map(([name, value]) => (
        <div key={name} className="flex justify-between text-xs py-0.5">
          <span className="text-stone-500">{name}</span>
          <span className="font-bold">{value ?? "—"}</span>
        </div>
      ))}
    </div>
  );
}

/* ── Projects Section ────────────────────────────────────── */

function ProjectsSection({ revision, onSave }) {
  const { data: projects, loading, error } = useResource("/api/student/projects", revision);
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState(null);
  const [checkingId, setCheckingId] = useState(null);
  const [auditResults, setAuditResults] = useState({});

  const handleTestProject = async (projectId) => {
    setCheckingId(projectId);
    try {
      const res = await api.post(`/api/student/projects/${projectId}/auto-check`);
      setAuditResults((prev) => ({ ...prev, [projectId]: res.data.report }));
    } catch (e) {
      alert(e.response?.data?.detail || "Link verification failed");
    } finally {
      setCheckingId(null);
    }
  };

  return (
    <Card title="Projects">
      <State loading={loading} error={error} />
      {projects && (
        <>
          <p className="text-xs text-stone-500 mb-4">
            Add projects to showcase technical depth. Student-submitted projects are marked unverified until reviewed.
          </p>
          {projects.map(p => (
            <div key={p.id} className="border-b border-stone-100 py-4">
              <div className="flex justify-between items-start">
                <div>
                  <p className="font-bold text-sm">{p.title}</p>
                  <p className="text-xs text-stone-500 mt-1">{p.project_type.replaceAll("_", " ")}</p>
                  {p.description && <p className="text-xs text-stone-600 mt-1">{p.description}</p>}
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {(p.tech_stack || []).map(t => (
                      <span key={t} className="px-2 py-0.5 rounded-full bg-stone-100 text-[10px] font-bold text-stone-600">{t}</span>
                    ))}
                  </div>
                  <div className="flex gap-3 mt-2 text-xs">
                    {p.github_url && <a href={p.github_url} target="_blank" rel="noreferrer" className="text-emerald-700 font-bold">GitHub</a>}
                    {p.live_url && <a href={p.live_url} target="_blank" rel="noreferrer" className="text-emerald-700 font-bold">Live</a>}
                    <button
                      disabled={checkingId === p.id}
                      onClick={() => handleTestProject(p.id)}
                      className="text-sky-700 hover:text-sky-900 font-bold flex items-center gap-1 disabled:opacity-50"
                    >
                      {checkingId === p.id ? "Auditing links..." : "Test Links ⚡"}
                    </button>
                  </div>
                  {auditResults[p.id] && (
                    <div className="mt-2 text-[11px] p-2 rounded-lg bg-stone-50 border border-stone-200 text-stone-700 space-y-0.5 max-w-md">
                      <p>
                        <strong>Live URL:</strong>{" "}
                        {auditResults[p.id].live_url_check?.is_live
                          ? `🟢 Active (${auditResults[p.id].live_url_check.response_time_ms}ms)`
                          : `🔴 ${auditResults[p.id].live_url_check?.reason}`}
                      </p>
                      <p>
                        <strong>GitHub:</strong>{" "}
                        {auditResults[p.id].github_check?.exists
                          ? `🟢 Valid repository (${auditResults[p.id].github_check.primary_language || 'Code'})`
                          : `⚪ ${auditResults[p.id].github_check?.reason}`}
                      </p>
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${p.verified ? "bg-emerald-100 text-emerald-700" : "bg-stone-100 text-stone-500"}`}>
                    {p.verified ? "Verified" : "Unverified"}
                  </span>
                  <button onClick={() => { setEditId(p.id); setShowForm(true); }} className="text-xs font-bold text-stone-500 hover:text-stone-700">Edit</button>
                  <DeleteButton url={`/api/student/projects/${p.id}`} onDone={onSave} />
                </div>
              </div>
            </div>
          ))}
          {projects.length === 0 && <p className="text-stone-500 text-sm">No projects added yet.</p>}
          <button className={`${buttonClass} mt-4`} onClick={() => { setEditId(null); setShowForm(true); }}>
            + Add project
          </button>
          {showForm && (
            <ProjectForm
              editId={editId}
              projects={projects}
              onClose={() => setShowForm(false)}
              onSave={() => { setShowForm(false); onSave(); }}
            />
          )}
        </>
      )}
    </Card>
  );
}

function ProjectForm({ editId, projects, onClose, onSave }) {
  const existing = editId ? projects.find(p => p.id === editId) : null;
  const [form, setForm] = useState({
    title: existing?.title || "",
    description: existing?.description || "",
    github_url: existing?.github_url || "",
    live_url: existing?.live_url || "",
    tech_stack: (existing?.tech_stack || []).join(", "),
    project_type: existing?.project_type || "OTHER",
  });
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const payload = {
      ...form,
      tech_stack: form.tech_stack.split(",").map(s => s.trim()).filter(Boolean),
    };
    try {
      if (editId) {
        await api.put(`/api/student/projects/${editId}`, payload);
      } else {
        await api.post("/api/student/projects", payload);
      }
      onSave();
    } catch (e) {
      setErr(e.response?.data?.detail || "Failed to save");
    }
    setSaving(false);
  };

  return (
    <form onSubmit={handleSubmit} className="mt-4 p-4 rounded-2xl bg-stone-50 border border-stone-200 space-y-3">
      <div className="grid sm:grid-cols-2 gap-3">
        <div>
          <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Title *</label>
          <input className={inputClass} value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} required />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Type</label>
          <select className={inputClass} value={form.project_type} onChange={e => setForm({ ...form, project_type: e.target.value })}>
            {PROJECT_TYPES.map(t => <option key={t} value={t}>{t.replaceAll("_", " ")}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs font-bold uppercase text-stone-600 mb-1">GitHub URL</label>
          <input className={inputClass} value={form.github_url} onChange={e => setForm({ ...form, github_url: e.target.value })} />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Live URL</label>
          <input className={inputClass} value={form.live_url} onChange={e => setForm({ ...form, live_url: e.target.value })} />
        </div>
      </div>
      <div>
        <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Description</label>
        <textarea className={`${inputClass} min-h-[60px]`} value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} />
      </div>
      <div>
        <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Tech stack (comma-separated)</label>
        <input className={inputClass} value={form.tech_stack} onChange={e => setForm({ ...form, tech_stack: e.target.value })} placeholder="React, FastAPI, PostgreSQL" />
      </div>
      {err && <p className="text-xs text-rose-600 font-bold">{err}</p>}
      <div className="flex gap-3">
        <button type="submit" className={buttonClass} disabled={saving}>{saving ? "Saving..." : editId ? "Update" : "Add project"}</button>
        <button type="button" onClick={onClose} className="text-xs font-bold text-stone-500 hover:text-stone-700">Cancel</button>
      </div>
    </form>
  );
}

/* ── Internships Section ─────────────────────────────────── */

function InternshipsSection({ revision, onSave }) {
  const { data: internships, loading, error } = useResource("/api/student/internships", revision);
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState(null);

  return (
    <Card title="Internships">
      <State loading={loading} error={error} />
      {internships && (
        <>
          <p className="text-xs text-stone-500 mb-4">
            Add internship experience. Student-submitted internships start as unverified.
          </p>
          {internships.map(i => (
            <div key={i.id} className="border-b border-stone-100 py-4">
              <div className="flex justify-between items-start">
                <div>
                  <p className="font-bold text-sm">{i.company_name} — {i.role}</p>
                  <p className="text-xs text-stone-500 mt-1">
                    {i.start_date || "?"} to {i.end_date || "present"}
                    {i.duration_months && ` (${i.duration_months} months)`}
                  </p>
                  {i.description && <p className="text-xs text-stone-600 mt-1">{i.description}</p>}
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {(i.tech_stack || []).map(t => (
                      <span key={t} className="px-2 py-0.5 rounded-full bg-stone-100 text-[10px] font-bold text-stone-600">{t}</span>
                    ))}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                    i.verification_status === "VERIFIED" ? "bg-emerald-100 text-emerald-700" :
                    i.verification_status === "REJECTED" ? "bg-rose-100 text-rose-700" :
                    "bg-stone-100 text-stone-500"
                  }`}>
                    {i.verification_status}
                  </span>
                  <button onClick={() => { setEditId(i.id); setShowForm(true); }} className="text-xs font-bold text-stone-500 hover:text-stone-700">Edit</button>
                  <DeleteButton url={`/api/student/internships/${i.id}`} onDone={onSave} />
                </div>
              </div>
            </div>
          ))}
          {internships.length === 0 && <p className="text-stone-500 text-sm">No internships added yet.</p>}
          <button className={`${buttonClass} mt-4`} onClick={() => { setEditId(null); setShowForm(true); }}>
            + Add internship
          </button>
          {showForm && (
            <InternshipForm
              editId={editId}
              internships={internships}
              onClose={() => setShowForm(false)}
              onSave={() => { setShowForm(false); onSave(); }}
            />
          )}
        </>
      )}
    </Card>
  );
}

function InternshipForm({ editId, internships, onClose, onSave }) {
  const existing = editId ? internships.find(i => i.id === editId) : null;
  const [form, setForm] = useState({
    company_name: existing?.company_name || "",
    role: existing?.role || "",
    start_date: existing?.start_date || "",
    end_date: existing?.end_date || "",
    duration_months: existing?.duration_months || "",
    description: existing?.description || "",
    tech_stack: (existing?.tech_stack || []).join(", "),
  });
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const payload = {
      ...form,
      start_date: form.start_date || null,
      end_date: form.end_date || null,
      duration_months: form.duration_months ? parseFloat(form.duration_months) : null,
      tech_stack: form.tech_stack.split(",").map(s => s.trim()).filter(Boolean),
    };
    try {
      if (editId) {
        await api.put(`/api/student/internships/${editId}`, payload);
      } else {
        await api.post("/api/student/internships", payload);
      }
      onSave();
    } catch (e) {
      setErr(e.response?.data?.detail || "Failed to save");
    }
    setSaving(false);
  };

  return (
    <form onSubmit={handleSubmit} className="mt-4 p-4 rounded-2xl bg-stone-50 border border-stone-200 space-y-3">
      <div className="grid sm:grid-cols-2 gap-3">
        <div>
          <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Company *</label>
          <input className={inputClass} value={form.company_name} onChange={e => setForm({ ...form, company_name: e.target.value })} required />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Role *</label>
          <input className={inputClass} value={form.role} onChange={e => setForm({ ...form, role: e.target.value })} required />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Start date</label>
          <input type="date" className={inputClass} value={form.start_date} onChange={e => setForm({ ...form, start_date: e.target.value })} />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase text-stone-600 mb-1">End date</label>
          <input type="date" className={inputClass} value={form.end_date} onChange={e => setForm({ ...form, end_date: e.target.value })} />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Duration (months)</label>
          <input type="number" step="0.5" className={inputClass} value={form.duration_months} onChange={e => setForm({ ...form, duration_months: e.target.value })} />
        </div>
      </div>
      <div>
        <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Description</label>
        <textarea className={`${inputClass} min-h-[60px]`} value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} />
      </div>
      <div>
        <label className="block text-xs font-bold uppercase text-stone-600 mb-1">Tech stack (comma-separated)</label>
        <input className={inputClass} value={form.tech_stack} onChange={e => setForm({ ...form, tech_stack: e.target.value })} placeholder="Python, Django, PostgreSQL" />
      </div>
      {err && <p className="text-xs text-rose-600 font-bold">{err}</p>}
      <div className="flex gap-3">
        <button type="submit" className={buttonClass} disabled={saving}>{saving ? "Saving..." : editId ? "Update" : "Add internship"}</button>
        <button type="button" onClick={onClose} className="text-xs font-bold text-stone-500 hover:text-stone-700">Cancel</button>
      </div>
    </form>
  );
}

/* ── Shared Delete Button ────────────────────────────────── */

function DeleteButton({ url, onDone }) {
  const [confirming, setConfirming] = useState(false);

  const handleDelete = async () => {
    try {
      await api.delete(url);
      onDone();
    } catch {
      // silently fail
    }
  };

  if (confirming) {
    return (
      <div className="flex gap-1">
        <button onClick={handleDelete} className="text-[10px] font-bold text-rose-600">Confirm</button>
        <button onClick={() => setConfirming(false)} className="text-[10px] font-bold text-stone-400">Cancel</button>
      </div>
    );
  }

  return (
    <button onClick={() => setConfirming(true)} className="text-xs font-bold text-stone-400 hover:text-rose-600">
      Delete
    </button>
  );
}

import { useState, useEffect, useCallback, useMemo } from "react";
import {
  Card,
  PageTitle,
  State,
  useResource,
  inputClass,
} from "../components/Placement";
import ProfileCompletion from "../components/ProfileCompletion";
import { Badge, Button, EmptyState, useToast } from "../components/ui";
import { TabSelector } from "../components/motion";
import api from "../api/axios";

const PROJECT_TYPES = [
  "FULL_STACK",
  "BACKEND",
  "FRONTEND",
  "ML",
  "AI",
  "MOBILE",
  "SYSTEMS",
  "OTHER",
];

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

const TABS = [
  { id: "handles", label: "Coding Profiles" },
  { id: "projects", label: "My Projects" },
  { id: "internships", label: "Internships" },
];

export default function StudentProfile() {
  const [revision, setRevision] = useState(0);
  const [activeTab, setActiveTab] = useState("handles");
  const reload = useCallback(() => setRevision((r) => r + 1), []);
  const { data: profileData } = useResource("/api/student/developer-profile", revision);

  const completion = useMemo(() => {
    const checks = [
      ["LeetCode", Boolean(profileData?.leetcode_username)],
      ["Codeforces", Boolean(profileData?.codeforces_handle)],
      ["CodeChef", Boolean(profileData?.codechef_username)],
      ["GitHub", Boolean(profileData?.github_username)],
      [
        "Portfolio",
        Boolean(
          profileData?.portfolio_url &&
            !profileData.portfolio_url.includes("github.com/"),
        ),
      ],
    ];
    const connected = checks.filter(([, ok]) => ok).map(([name]) => name);
    const missing = checks.filter(([, ok]) => !ok).map(([name]) => name);
    const percentage = Math.round((connected.length / checks.length) * 100);
    return { percentage, connected, missing };
  }, [profileData]);

  return (
    <div className="space-y-6">
      <PageTitle
        title="Coding Profiles & Projects"
        eyebrow="Your Public Work"
        subtitle="Connect your coding handles, check project links, and add internships. Your college marks are managed by T&P."
      />

      {profileData && <ProfileCompletion completion={completion} compact />}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <TabSelector
          tabs={TABS}
          activeTab={activeTab}
          onChange={setActiveTab}
          layoutId="studentProfileTab"
          activeColor="bg-[#1B4332] text-[#FAF6F0]"
        />
      </div>

      {activeTab === "handles" && (
        <PlatformHandles revision={revision} onSave={reload} />
      )}
      {activeTab === "projects" && (
        <ProjectsSection revision={revision} onSave={reload} />
      )}
      {activeTab === "internships" && (
        <InternshipsSection revision={revision} onSave={reload} />
      )}
    </div>
  );
}

/* ── Platform Handles Section ────────────────────────────── */

function PlatformHandles({ revision, onSave }) {
  const { data, loading, error } = useResource(
    "/api/student/developer-profile",
    revision,
  );
  const [form, setForm] = useState({
    leetcode_username: "",
    codeforces_handle: "",
    codechef_username: "",
    github_username: "",
    portfolio_url: "",
  });
  const [saving, setSaving] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [syncResult, setSyncResult] = useState(null);
  const [msg, setMsg] = useState(null);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const toast = useToast();

  useEffect(() => {
    const id = setInterval(() => setNowMs(Date.now()), 15000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (data && data.exists) {
      setForm({
        leetcode_username: data.leetcode_username || "",
        codeforces_handle: data.codeforces_handle || "",
        codechef_username: data.codechef_username || "",
        github_username: data.github_username || "",
        portfolio_url:
          data.portfolio_url && !data.portfolio_url.includes("github.com/")
            ? data.portfolio_url
            : "",
      });
    }
  }, [data]);

  const handleSave = async () => {
    setSaving(true);
    setMsg(null);
    try {
      await api.put("/api/student/developer-profile", form);
      setMsg("Handles saved successfully.");
      toast.success("Coding handles saved!");
      onSave();
    } catch (e) {
      const errMsg = e.response?.data?.detail || "Failed to save handles.";
      setMsg(errMsg);
      toast.error(errMsg);
    }
    setSaving(false);
  };

  const handleSync = async () => {
    setSyncing(true);
    setSyncResult(null);
    try {
      const { data: result } = await api.post("/api/student/platforms/sync");
      setSyncResult(result.results);
      toast.success("Platform stats synced!");
      onSave();
    } catch (e) {
      const errMsg = e.response?.data?.detail || "Sync failed";
      setSyncResult({ error: errMsg });
      toast.error(errMsg);
    }
    setSyncing(false);
  };

  const lastSyncMs = data?.last_synced_at
    ? new Date(data.last_synced_at).getTime()
    : null;
  const elapsedMs = lastSyncMs ? Math.max(0, nowMs - lastSyncMs) : null;
  const cooldownLeftMs =
    elapsedMs != null && elapsedMs < 300000 ? 300000 - elapsedMs : 0;

  return (
    <>
      <State loading={loading} error={error} />
      {(data || !loading) && (
        <Card
          title="Coding Platform Handles"
          subtitle="Paste handles or full profile URLs (e.g. https://leetcode.com/u/handle). Public stats sync automatically with rate-limited cooldown."
          action={
            lastSyncMs && (
              <Badge
                variant={cooldownLeftMs > 0 ? "warning" : "verified"}
                dot
                size="sm"
                className="font-mono tabular-nums"
              >
                {cooldownLeftMs > 0
                  ? `Cooldown · ${Math.ceil(cooldownLeftMs / 60000)}m left`
                  : "Ready to refresh"}
              </Badge>
            )
          }
        >
          <div className="grid sm:grid-cols-2 gap-4">
            {[
              {
                key: "leetcode_username",
                label: "LeetCode (Handle or URL)",
                placeholder: "e.g. neal_wu or https://leetcode.com/u/neal_wu",
              },
              {
                key: "codeforces_handle",
                label: "Codeforces (Handle or URL)",
                placeholder: "e.g. tourist or https://codeforces.com/profile/tourist",
              },
              {
                key: "codechef_username",
                label: "CodeChef (Handle or URL)",
                placeholder: "e.g. gennady or https://www.codechef.com/users/gennady",
              },
              {
                key: "github_username",
                label: "GitHub (Handle or URL)",
                placeholder: "e.g. torvalds or https://github.com/torvalds",
              },
              {
                key: "portfolio_url",
                label: "Portfolio URL (Optional)",
                placeholder: "https://yourportfolio.com",
              },
            ].map(({ key, label, placeholder }) => {
              const detected =
                key !== "portfolio_url" ? extractHandle(key, form[key]) : "";
              const isUrl =
                form[key] &&
                (form[key].includes("http") || form[key].includes("/"));
              return (
                <div key={key}>
                  <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1.5">
                    {label}
                  </label>
                  <input
                    className={inputClass}
                    value={form[key]}
                    onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                    placeholder={placeholder}
                  />
                  {key !== "portfolio_url" && isUrl && detected && (
                    <p className="text-[11px] font-mono text-[#1B4332] mt-1.5 flex items-center gap-1.5 font-medium">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-600 shrink-0" />
                      Detected handle:{" "}
                      <span className="bg-[#E7F0EA] text-[#143325] px-1.5 py-0.5 rounded-md font-semibold">
                        {detected}
                      </span>
                    </p>
                  )}
                </div>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-2.5 mt-5">
            <Button
              variant="primary"
              size="md"
              loading={saving}
              onClick={handleSave}
            >
              {saving ? "Saving..." : "Save handles"}
            </Button>
            <Button
              variant="secondary"
              size="md"
              loading={syncing}
              disabled={!data?.exists}
              onClick={handleSync}
            >
              {syncing ? "Syncing..." : "Sync platform data"}
            </Button>
            <Button
              variant="ghost"
              size="md"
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
            </Button>
            <Button
              variant="ghost"
              size="md"
              title="Pre-populate with active sample public profiles"
              onClick={() => {
                setForm({
                  leetcode_username: "https://leetcode.com/u/neal_wu",
                  codeforces_handle: "https://codeforces.com/profile/tourist",
                  codechef_username:
                    "https://www.codechef.com/users/gennady.korotkevich",
                  github_username: "https://github.com/torvalds",
                  portfolio_url: "",
                });
              }}
            >
              Load Active Test Profiles
            </Button>
          </div>

          {msg && (
            <p className="text-xs font-semibold text-[#1B4332] mt-3">{msg}</p>
          )}

          {data?.exists && data.last_synced_at && (
            <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-stone-500 font-mono tabular-nums">
              <span className="w-1.5 h-1.5 rounded-full bg-stone-400" />
              <span>
                Last synced:{" "}
                {Math.max(0, Math.floor((elapsedMs || 0) / 60000))}m ago (
                {new Date(data.last_synced_at).toLocaleString()})
              </span>
            </div>
          )}

          {syncResult && !syncResult.error && (
            <div className="mt-4 p-4 rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                  Public Profile Sync Provenance
                </p>
                <Badge variant="neutral" size="sm">
                  Self-Declared Public APIs
                </Badge>
              </div>
              {Object.entries(syncResult).map(([platform, result]) => (
                <div
                  key={platform}
                  className="flex flex-wrap items-center gap-2 py-2 border-b border-[#EFE7DA] last:border-none"
                >
                  <Badge
                    variant={
                      result.status === "SUCCESS"
                        ? "verified"
                        : result.status === "NOT_FOUND"
                          ? "blocked"
                          : "warning"
                    }
                    size="sm"
                  >
                    {result.status}
                  </Badge>
                  {result.source && (
                    <Badge variant="neutral" size="sm" className="font-mono">
                      {result.source}
                    </Badge>
                  )}
                  <span className="text-xs font-semibold capitalize text-stone-900">
                    {platform}:
                  </span>
                  <span className="text-xs font-mono tabular-nums text-stone-600">
                    {result.rating
                      ? `Rating ${result.rating}${result.rank ? ` (${result.rank})` : ""}`
                      : ""}
                    {result.total_solved != null
                      ? ` · ${result.total_solved} solved (E:${result.easy || 0} M:${result.medium || 0} H:${result.hard || 0})`
                      : ""}
                    {result.recent_unique_solved != null
                      ? ` · ${result.recent_unique_solved} recent solved`
                      : ""}
                    {result.public_repos != null
                      ? ` · ${result.public_repos} repos`
                      : ""}
                    {result.note ? ` · ${result.note}` : ""}
                    {result.message ? ` — ${result.message}` : ""}
                  </span>
                </div>
              ))}
              <p className="text-[11px] text-stone-400 italic">
                * Public profile sync extracts open statistics; account ownership remains self-declared.
              </p>
            </div>
          )}

          {syncResult?.error && (
            <p className="text-xs font-semibold text-rose-700 mt-3">
              {syncResult.error}
            </p>
          )}

          {data?.exists && data.last_synced_at && (
            <div className="mt-5 pt-4 border-t border-[#EFE7DA]">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-stone-400 mb-3">
                Synced Platform Metrics
              </p>
              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {data.leetcode_username && (
                  <StatCard
                    label="LeetCode"
                    stats={[
                      ["Solved", data.leetcode_total_solved],
                      ["Easy", data.leetcode_easy],
                      ["Medium", data.leetcode_medium],
                      ["Hard", data.leetcode_hard],
                      [
                        "Contest Rating",
                        data.leetcode_contest_rating
                          ? Math.round(data.leetcode_contest_rating)
                          : null,
                      ],
                    ]}
                  />
                )}
                {data.codeforces_handle && (
                  <StatCard
                    label="Codeforces"
                    stats={[
                      ["Rating", data.codeforces_rating],
                      ["Max Rating", data.codeforces_max_rating],
                      ["Rank", data.codeforces_rank],
                      ["Contests", data.codeforces_contests],
                      [
                        "Recent Solved",
                        data.codeforces_recent_unique_solved ??
                          data.codeforces_solved_count,
                      ],
                    ]}
                  />
                )}
                {data.codechef_username && (
                  <StatCard
                    label="CodeChef"
                    stats={[
                      ["Rating", data.codechef_rating],
                      ["Highest", data.codechef_highest_rating],
                      ["Stars", data.codechef_stars],
                      ["Contests", data.codechef_contests],
                    ]}
                  />
                )}
                {data.github_username && (
                  <StatCard
                    label="GitHub"
                    stats={[
                      ["Public Repos", data.github_public_repos],
                      [
                        "Activity Signal (Repos, Recency & Docs)",
                        data.github_contributions_signal
                          ? `${Math.round(data.github_contributions_signal)}/100`
                          : null,
                      ],
                    ]}
                  />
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
    <div className="rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] p-4 space-y-1">
      <p className="text-[11px] font-semibold uppercase tracking-wider text-stone-500 mb-2">
        {label}
      </p>
      {stats.map(([name, value]) => (
        <div key={name} className="flex justify-between text-xs py-0.5">
          <span className="text-stone-500">{name}</span>
          <span className="font-mono tabular-nums font-semibold text-stone-900">
            {value ?? "—"}
          </span>
        </div>
      ))}
    </div>
  );
}

/* ── Projects Section ────────────────────────────────────── */

function ProjectsSection({ revision, onSave }) {
  const { data: projects, loading, error } = useResource(
    "/api/student/projects",
    revision,
  );
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState(null);
  const [checkingId, setCheckingId] = useState(null);
  const [auditResults, setAuditResults] = useState({});
  const [auditError, setAuditError] = useState(null);

  const handleTestProject = async (projectId) => {
    setCheckingId(projectId);
    setAuditError(null);
    try {
      const res = await api.post(`/api/student/projects/${projectId}/auto-check`);
      setAuditResults((prev) => ({ ...prev, [projectId]: res.data.report }));
    } catch (e) {
      setAuditError(e.response?.data?.detail || "Link verification failed");
    } finally {
      setCheckingId(null);
    }
  };

  return (
    <Card
      title="Projects & Live Deployment Audit"
      subtitle="Verified projects receive full 1.0x weighting in readiness scores; self-submitted projects remain unverified (0.4x) until TPC or automated review."
      action={
        <Button
          variant="primary"
          size="sm"
          onClick={() => {
            setEditId(null);
            setShowForm(true);
          }}
        >
          + Add project
        </Button>
      }
    >
      <State loading={loading} error={error} />
      {auditError && (
        <p className="text-xs font-medium text-rose-700 mb-3">{auditError}</p>
      )}
      {projects && (
        <>
          {projects.length === 0 ? (
            <EmptyState
              title="No projects logged yet"
              description="Add GitHub repositories and deployed apps so TPC coordinators can audit and verify your engineering depth."
              actionLabel="+ Add your first project"
              onAction={() => {
                setEditId(null);
                setShowForm(true);
              }}
            />
          ) : (
            <div className="divide-y divide-[#EFE7DA]">
              {projects.map((p) => (
                <div key={p.id} className="py-4 first:pt-0 last:pb-0">
                  <div className="flex flex-wrap justify-between items-start gap-3">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="font-semibold text-sm text-stone-900">{p.title}</p>
                        <Badge variant="neutral" size="sm">
                          {p.project_type.replaceAll("_", " ")}
                        </Badge>
                      </div>
                      {p.description && (
                        <p className="text-xs text-stone-600 mt-1.5 leading-relaxed">
                          {p.description}
                        </p>
                      )}
                      <div className="flex flex-wrap gap-1.5 mt-2">
                        {(p.tech_stack || []).map((t) => (
                          <Badge key={t} variant="neutral" size="sm">
                            {t}
                          </Badge>
                        ))}
                      </div>
                      <div className="flex flex-wrap items-center gap-3 mt-3">
                        {p.github_url && (
                          <a
                            href={p.github_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-xs font-semibold text-[#1B4332] hover:underline"
                          >
                            GitHub ↗
                          </a>
                        )}
                        {p.live_url && (
                          <a
                            href={p.live_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-xs font-semibold text-[#1B4332] hover:underline"
                          >
                            Live App ↗
                          </a>
                        )}
                        <Button
                          variant="secondary"
                          size="sm"
                          loading={checkingId === p.id}
                          onClick={() => handleTestProject(p.id)}
                        >
                          {checkingId === p.id ? "Auditing links..." : "Test Links"}
                        </Button>
                      </div>

                      {auditResults[p.id] && (
                        <div className="mt-3 text-xs p-3 rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] text-stone-700 space-y-1 max-w-lg font-mono tabular-nums">
                          <p>
                            <strong className="font-sans">Live URL:</strong>{" "}
                            {auditResults[p.id].live_url_check?.is_live
                              ? `Active (${auditResults[p.id].live_url_check.response_time_ms}ms)`
                              : auditResults[p.id].live_url_check?.reason}
                          </p>
                          <p>
                            <strong className="font-sans">GitHub:</strong>{" "}
                            {auditResults[p.id].github_check?.exists
                              ? `Valid repo (${auditResults[p.id].github_check.primary_language || "Code"})`
                              : auditResults[p.id].github_check?.reason}
                          </p>
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <Badge variant={p.verified ? "verified" : "unverified"} dot size="sm">
                        {p.verified ? "Verified" : "Unverified"}
                      </Badge>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => {
                          setEditId(p.id);
                          setShowForm(true);
                        }}
                      >
                        Edit
                      </Button>
                      <DeleteButton
                        url={`/api/student/projects/${p.id}`}
                        onDone={onSave}
                      />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {showForm && (
            <ProjectForm
              editId={editId}
              projects={projects}
              onClose={() => setShowForm(false)}
              onSave={() => {
                setShowForm(false);
                onSave();
              }}
            />
          )}
        </>
      )}
    </Card>
  );
}

function ProjectForm({ editId, projects, onClose, onSave }) {
  const existing = editId ? projects.find((p) => p.id === editId) : null;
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
      tech_stack: form.tech_stack
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
    };
    try {
      if (editId) {
        await api.put(`/api/student/projects/${editId}`, payload);
      } else {
        await api.post("/api/student/projects", payload);
      }
      onSave();
    } catch (e) {
      setErr(e.response?.data?.detail || "Failed to save project");
    }
    setSaving(false);
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-5 p-4 sm:p-5 rounded-2xl bg-[#FAF6F0] border border-[#E7DFD3] space-y-3"
    >
      <div className="grid sm:grid-cols-2 gap-3">
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
            Title *
          </label>
          <input
            className={inputClass}
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
          />
        </div>
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
            Type
          </label>
          <select
            className={inputClass}
            value={form.project_type}
            onChange={(e) => setForm({ ...form, project_type: e.target.value })}
          >
            {PROJECT_TYPES.map((t) => (
              <option key={t} value={t}>
                {t.replaceAll("_", " ")}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
            GitHub URL
          </label>
          <input
            className={inputClass}
            value={form.github_url}
            onChange={(e) => setForm({ ...form, github_url: e.target.value })}
          />
        </div>
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
            Live URL
          </label>
          <input
            className={inputClass}
            value={form.live_url}
            onChange={(e) => setForm({ ...form, live_url: e.target.value })}
          />
        </div>
      </div>
      <div>
        <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
          Description
        </label>
        <textarea
          className={`${inputClass} min-h-[68px]`}
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
        />
      </div>
      <div>
        <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
          Tech stack (comma-separated)
        </label>
        <input
          className={inputClass}
          value={form.tech_stack}
          onChange={(e) => setForm({ ...form, tech_stack: e.target.value })}
          placeholder="React, FastAPI, PostgreSQL"
        />
      </div>
      {err && <p className="text-xs text-rose-700 font-semibold">{err}</p>}
      <div className="flex gap-2.5">
        <Button type="submit" variant="primary" size="sm" loading={saving}>
          {saving ? "Saving..." : editId ? "Update project" : "Save project"}
        </Button>
        <Button type="button" variant="ghost" size="sm" onClick={onClose}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

/* ── Internships Section ─────────────────────────────────── */

function InternshipsSection({ revision, onSave }) {
  const { data: internships, loading, error } = useResource(
    "/api/student/internships",
    revision,
  );
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState(null);

  return (
    <Card
      title="Internships & Work Experience"
      subtitle="Add completed or ongoing internships. Verified experiences contribute 1.0x weighting toward Interview & Product readiness."
      action={
        <Button
          variant="primary"
          size="sm"
          onClick={() => {
            setEditId(null);
            setShowForm(true);
          }}
        >
          + Add internship
        </Button>
      }
    >
      <State loading={loading} error={error} />
      {internships && (
        <>
          {internships.length === 0 ? (
            <EmptyState
              title="No internships added yet"
              description="Log past engineering internships or apprenticeships so coordinators can review and verify them."
              actionLabel="+ Add internship"
              onAction={() => {
                setEditId(null);
                setShowForm(true);
              }}
            />
          ) : (
            <div className="divide-y divide-[#EFE7DA]">
              {internships.map((i) => (
                <div key={i.id} className="py-4 first:pt-0 last:pb-0">
                  <div className="flex flex-wrap justify-between items-start gap-3">
                    <div>
                      <p className="font-semibold text-sm text-stone-900">
                        {i.company_name} — {i.role}
                      </p>
                      <p className="text-xs font-mono tabular-nums text-stone-500 mt-1">
                        {i.start_date || "?"} to {i.end_date || "present"}
                        {i.duration_months && ` (${i.duration_months} months)`}
                      </p>
                      {i.description && (
                        <p className="text-xs text-stone-600 mt-1.5 leading-relaxed">
                          {i.description}
                        </p>
                      )}
                      <div className="flex flex-wrap gap-1.5 mt-2">
                        {(i.tech_stack || []).map((t) => (
                          <Badge key={t} variant="neutral" size="sm">
                            {t}
                          </Badge>
                        ))}
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <Badge
                        variant={
                          i.verification_status === "VERIFIED"
                            ? "verified"
                            : i.verification_status === "REJECTED"
                              ? "rejected"
                              : "unverified"
                        }
                        dot
                        size="sm"
                      >
                        {i.verification_status}
                      </Badge>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => {
                          setEditId(i.id);
                          setShowForm(true);
                        }}
                      >
                        Edit
                      </Button>
                      <DeleteButton
                        url={`/api/student/internships/${i.id}`}
                        onDone={onSave}
                      />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {showForm && (
            <InternshipForm
              editId={editId}
              internships={internships}
              onClose={() => setShowForm(false)}
              onSave={() => {
                setShowForm(false);
                onSave();
              }}
            />
          )}
        </>
      )}
    </Card>
  );
}

function InternshipForm({ editId, internships, onClose, onSave }) {
  const existing = editId ? internships.find((i) => i.id === editId) : null;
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
      duration_months: form.duration_months
        ? parseFloat(form.duration_months)
        : null,
      tech_stack: form.tech_stack
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
    };
    try {
      if (editId) {
        await api.put(`/api/student/internships/${editId}`, payload);
      } else {
        await api.post("/api/student/internships", payload);
      }
      onSave();
    } catch (e) {
      setErr(e.response?.data?.detail || "Failed to save internship");
    }
    setSaving(false);
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-5 p-4 sm:p-5 rounded-2xl bg-[#FAF6F0] border border-[#E7DFD3] space-y-3"
    >
      <div className="grid sm:grid-cols-2 gap-3">
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
            Company *
          </label>
          <input
            className={inputClass}
            value={form.company_name}
            onChange={(e) => setForm({ ...form, company_name: e.target.value })}
            required
          />
        </div>
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
            Role *
          </label>
          <input
            className={inputClass}
            value={form.role}
            onChange={(e) => setForm({ ...form, role: e.target.value })}
            required
          />
        </div>
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
            Start date
          </label>
          <input
            type="date"
            className={inputClass}
            value={form.start_date}
            onChange={(e) => setForm({ ...form, start_date: e.target.value })}
          />
        </div>
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
            End date
          </label>
          <input
            type="date"
            className={inputClass}
            value={form.end_date}
            onChange={(e) => setForm({ ...form, end_date: e.target.value })}
          />
        </div>
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
            Duration (months)
          </label>
          <input
            type="number"
            step="0.5"
            className={inputClass}
            value={form.duration_months}
            onChange={(e) =>
              setForm({ ...form, duration_months: e.target.value })
            }
          />
        </div>
      </div>
      <div>
        <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
          Description
        </label>
        <textarea
          className={`${inputClass} min-h-[68px]`}
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
        />
      </div>
      <div>
        <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1">
          Tech stack (comma-separated)
        </label>
        <input
          className={inputClass}
          value={form.tech_stack}
          onChange={(e) => setForm({ ...form, tech_stack: e.target.value })}
          placeholder="Python, Django, PostgreSQL"
        />
      </div>
      {err && <p className="text-xs text-rose-700 font-semibold">{err}</p>}
      <div className="flex gap-2.5">
        <Button type="submit" variant="primary" size="sm" loading={saving}>
          {saving ? "Saving..." : editId ? "Update internship" : "Save internship"}
        </Button>
        <Button type="button" variant="ghost" size="sm" onClick={onClose}>
          Cancel
        </Button>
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
      // ignored
    }
  };

  if (confirming) {
    return (
      <div className="flex gap-1.5">
        <Button variant="destructive" size="sm" onClick={handleDelete}>
          Confirm
        </Button>
        <Button variant="ghost" size="sm" onClick={() => setConfirming(false)}>
          Cancel
        </Button>
      </div>
    );
  }

  return (
    <Button variant="ghost" size="sm" onClick={() => setConfirming(true)}>
      Delete
    </Button>
  );
}

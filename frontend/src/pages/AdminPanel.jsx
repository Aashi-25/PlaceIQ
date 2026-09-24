import { useState } from "react";
import api from "../api/axios";
import {
  Card,
  PageTitle,
  State,
  useResource,
  inputClass,
  buttonClass,
} from "../components/Placement";
const empty = {
  company_name: "",
  role_name: "",
  company_track: "SERVICE",
  min_cgpa: 0,
  min_10th: 0,
  min_12th: 0,
  max_active_backlogs: 0,
  branches: [],
  batches: [],
  additional_criteria: {},
};
export default function AdminPanel() {
  const [form, setForm] = useState(empty),
    [id, setId] = useState(null),
    [revision, setRevision] = useState(0),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false);
  const companies = useResource("/api/companies", revision),
    profiles = useResource("/api/admin/profiles", revision),
    visits = useResource("/api/company-visits", revision),
    audit = useResource("/api/admin/audit", revision),
    modelInfo = useResource("/api/model-info", revision);
  async function changeRole(profile, role) {
    const studentId =
      role === "STUDENT"
        ? window.prompt("Student UUID to link", profile.student_id || "")
        : null;
    if (role === "STUDENT" && !studentId) return;
    try {
      await api.put(`/api/admin/profiles/${profile.id}`, {
        role,
        student_id: studentId,
      });
      setRevision((v) => v + 1);
      setMessage("Account role updated.");
    } catch (e) {
      setMessage(e.response?.data?.detail || "Could not update account role.");
    }
  }
  async function save(e) {
    e.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await api[id ? "put" : "post"](
        id ? `/api/companies/${id}` : "/api/companies",
        form,
      );
      setRevision((v) => v + 1);
      setId(null);
      setForm(empty);
      setMessage(
        "Company criteria saved. Historical visit snapshots are preserved.",
      );
    } catch (e) {
      setMessage(
        e.response?.data?.detail || "Could not save company criteria.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="space-y-8">
      <PageTitle
        title="Placement controls"
        subtitle="Manage company eligibility and inspect account access, visits and audit history."
      />
      <Card title={id ? "Edit company criteria" : "Add company criteria"}>
        <form className="space-y-5" onSubmit={save}>
          <div className="grid md:grid-cols-2 gap-5">
            {["company_name", "role_name"].map((k) => (
              <label key={k}>
                {k.replaceAll("_", " ")}
                <input
                  required
                  className={inputClass}
                  value={form[k]}
                  onChange={(e) => setForm({ ...form, [k]: e.target.value })}
                />
              </label>
            ))}
            <label>
              Track
              <select
                className={inputClass}
                value={form.company_track}
                onChange={(e) =>
                  setForm({ ...form, company_track: e.target.value })
                }
              >
                <option>SERVICE</option>
                <option>PRODUCT</option>
              </select>
            </label>
            {["min_cgpa", "min_10th", "min_12th", "max_active_backlogs"].map(
              (k) => (
                <label key={k}>
                  {k.replaceAll("_", " ")}
                  <input
                    required
                    className={inputClass}
                    type="number"
                    min="0"
                    max={k === "min_cgpa" ? 10 : 100}
                    step={k === "max_active_backlogs" ? 1 : 0.01}
                    value={form[k]}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        [k]:
                          e.target.value === "" ? "" : Number(e.target.value),
                      })
                    }
                  />
                </label>
              ),
            )}
            <label>
              Branches (comma separated, blank = all)
              <input
                className={inputClass}
                value={form.branches.join(",")}
                onChange={(e) =>
                  setForm({
                    ...form,
                    branches: e.target.value ? e.target.value.split(",") : [],
                  })
                }
              />
            </label>
            <label>
              Batches (comma separated, blank = all)
              <input
                className={inputClass}
                value={form.batches.join(",")}
                onChange={(e) =>
                  setForm({
                    ...form,
                    batches: e.target.value ? e.target.value.split(",") : [],
                  })
                }
              />
            </label>
          </div>
          <button className={buttonClass} disabled={busy}>
            {busy ? "Saving..." : "Save criteria"}
          </button>
          {id && (
            <button
              type="button"
              className="ml-4"
              onClick={() => {
                setId(null);
                setForm(empty);
              }}
            >
              Cancel edit
            </button>
          )}
          {message && (
            <p role="status">
              {typeof message === "string" ? message : JSON.stringify(message)}
            </p>
          )}
        </form>
      </Card>
      <State loading={companies.loading} error={companies.error} />
      {companies.data && (
        <Card title="Companies">
          {companies.data.length ? (
            companies.data.map((c) => (
              <div key={c.id} className="flex justify-between border-b py-4">
                <div>
                  <strong>{c.company_name}</strong>
                  <p className="text-sm text-stone-500">
                    {c.role_name} / {c.company_track}
                  </p>
                </div>
                <button
                  className="text-emerald-700 font-bold"
                  onClick={() => {
                    setId(c.id);
                    setForm({
                      company_name: c.company_name,
                      role_name: c.role_name,
                      company_track: c.company_track,
                      ...c.criteria,
                    });
                    window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                >
                  Edit criteria
                </button>
              </div>
            ))
          ) : (
            <p>No companies yet.</p>
          )}
        </Card>
      )}
      <Card title="Account access">
        <State loading={profiles.loading} error={profiles.error} />
        {profiles.data?.map((p) => (
          <div
            className="flex flex-wrap justify-between border-b py-3"
            key={p.id}
          >
            <span>{p.email}</span>
            <select
              aria-label={`Role for ${p.email}`}
              className="rounded-xl border p-2"
              value={p.role}
              onChange={(e) => changeRole(p, e.target.value)}
            >
              {["STUDENT", "TPC_COORDINATOR", "MENTOR", "ADMIN"].map((role) => (
                <option key={role}>{role}</option>
              ))}
            </select>
          </div>
        ))}
        <p className="text-sm text-stone-500 mt-4">
          New accounts are provisioned by an authorized operator. Student
          accounts must link to a student profile.
        </p>
      </Card>
      <Card title="Company visits">
        <State loading={visits.loading} error={visits.error} />
        {visits.data?.length ? (
          visits.data.map((v) => (
            <p key={v.id} className="border-b py-3">
              {companies.data?.find((c) => c.id === v.company_id)
                ?.company_name || "Company"}{" "}
              / {v.visit_date} / {v.academic_year}
            </p>
          ))
        ) : (
          <p>No visits imported yet.</p>
        )}
      </Card>
      <Card title="Audit history">
        <State loading={audit.loading} error={audit.error} />
        {audit.data?.map((a) => (
          <p key={a.id} className="border-b py-3 text-sm">
            {new Date(a.created_at).toLocaleString()} / {a.action} / {a.entity}
          </p>
        ))}
      </Card>
      <Card title="Gate 2 OA Model Provenance & Metrics">
        <State loading={modelInfo.loading} error={modelInfo.error} />
        {modelInfo.data?.status === "UNAVAILABLE" || !modelInfo.data?.model_name ? (
          <p className="text-stone-500 text-sm">
            No trained OA model artifacts found. Use <code>python -m app.ml.train_oa</code> to train.
          </p>
        ) : (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-stone-100">
              <div className="flex items-center gap-2">
                <span className="text-sm font-extrabold text-stone-900">{modelInfo.data.model_name}</span>
                <span className="text-xs text-stone-400 font-mono">({modelInfo.data.model_version})</span>
              </div>
              {modelInfo.data.is_synthetic ? (
                <span className="px-3 py-1 rounded-full bg-purple-100 text-purple-800 text-xs font-black tracking-wider uppercase border border-purple-300">
                  DEMO / SYNTHETIC DATA
                </span>
              ) : (
                <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-800 text-xs font-black tracking-wider uppercase border border-emerald-300">
                  VALIDATED INSTITUTIONAL MODEL
                </span>
              )}
            </div>

            <div className="grid sm:grid-cols-2 md:grid-cols-4 gap-4 text-xs">
              <div className="p-3 rounded-xl bg-stone-50 border border-stone-200">
                <p className="text-stone-400 font-bold uppercase tracking-wider text-[10px]">Dataset Type</p>
                <p className="text-stone-800 font-mono font-bold mt-1">{modelInfo.data.dataset_type}</p>
                <p className="text-stone-400 text-[10px] truncate mt-0.5">{modelInfo.data.dataset_source}</p>
              </div>
              <div className="p-3 rounded-xl bg-stone-50 border border-stone-200">
                <p className="text-stone-400 font-bold uppercase tracking-wider text-[10px]">Training Population</p>
                <p className="text-stone-800 font-mono font-bold mt-1">
                  {modelInfo.data.training_rows} appearances ({modelInfo.data.unique_students} students)
                </p>
                <p className="text-stone-400 text-[10px] mt-0.5">
                  Pos: {modelInfo.data.positive_count} | Neg: {modelInfo.data.negative_count}
                </p>
              </div>
              <div className="p-3 rounded-xl bg-stone-50 border border-stone-200">
                <p className="text-stone-400 font-bold uppercase tracking-wider text-[10px]">Validation Scheme</p>
                <p className="text-stone-800 font-bold mt-1">GroupKFold CV on Train</p>
                <p className="text-stone-400 text-[10px] mt-0.5">Untouched Test Split: {modelInfo.data.test_set_size} rows</p>
              </div>
              <div className="p-3 rounded-xl bg-stone-50 border border-stone-200">
                <p className="text-stone-400 font-bold uppercase tracking-wider text-[10px]">Training Date</p>
                <p className="text-stone-800 font-bold mt-1">
                  {modelInfo.data.training_date ? new Date(modelInfo.data.training_date).toLocaleDateString() : "Recent"}
                </p>
                <p className="text-stone-400 text-[10px] mt-0.5">{modelInfo.data.training_environment}</p>
              </div>
            </div>

            {/* Test Split Evaluation Metrics */}
            {modelInfo.data.metrics?.selected_model && (
              <div>
                <p className="text-xs font-extrabold uppercase tracking-wider text-stone-600 mb-2">
                  Untouched Test Cohort Metrics
                </p>
                <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-7 gap-2.5 text-center">
                  {[
                    ["Macro F1", modelInfo.data.metrics.selected_model.macro_f1],
                    ["PR-AUC", modelInfo.data.metrics.selected_model.pr_auc],
                    ["ROC-AUC", modelInfo.data.metrics.selected_model.roc_auc],
                    ["Accuracy", modelInfo.data.metrics.selected_model.accuracy],
                    ["Precision", modelInfo.data.metrics.selected_model.precision],
                    ["Recall", modelInfo.data.metrics.selected_model.recall],
                    ["Brier Score", modelInfo.data.metrics.selected_model.brier_score],
                  ].map(([label, val]) => (
                    <div key={label} className="p-2.5 rounded-xl bg-white border border-stone-200 shadow-2xs">
                      <p className="text-[10px] text-stone-400 font-bold uppercase">{label}</p>
                      <p className="text-base font-extrabold font-mono text-stone-800 mt-0.5">
                        {val != null ? val : "N/A"}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {modelInfo.data.selection_rationale && (
              <p className="text-xs text-stone-500 bg-stone-50 p-3 rounded-xl border border-stone-200 leading-relaxed">
                <strong className="text-stone-700">Selection Rationale: </strong>
                {modelInfo.data.selection_rationale}
              </p>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}

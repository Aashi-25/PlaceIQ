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
    audit = useResource("/api/admin/audit", revision);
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
      <Card title="Model versions">
        <p className="text-stone-500">
          No placement model has been trained. Evaluation metrics and SHAP
          explanations will appear with validated model artifacts.
        </p>
      </Card>
    </div>
  );
}

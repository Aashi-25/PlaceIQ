import { useState } from "react";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import {
  Card,
  PageTitle,
  State,
  useResource,
  inputClass,
  buttonClass,
} from "../components/Placement";
const actionTypes = [
  { value: "APTITUDE_REMEDIATION", label: "Aptitude Remediation" },
  { value: "DSA_PRACTICE", label: "DSA Practice" },
  { value: "MOCK_INTERVIEW", label: "Mock Interview" },
  { value: "PROJECT_REVIEW", label: "Project Review & Mentoring" },
  { value: "BACKLOG_CLEARANCE", label: "Backlog Clearance Plan" },
  { value: "COMPANY_TARGETING", label: "Company Targeting Strategy" },
  { value: "OFF_CAMPUS_ROUTE", label: "Off-Campus Preparation Route" },
  { value: "CS_FUNDAMENTALS_REVISION", label: "CS Fundamentals Revision" },
];
export default function Interventions() {
  const { role } = useAuth();
  const [revision, setRevision] = useState(0),
    [selected, setSelected] = useState([]),
    [type, setType] = useState("APTITUDE_REMEDIATION"),
    [description, setDescription] = useState(""),
    [date, setDate] = useState(""),
    [busy, setBusy] = useState(false),
    [message, setMessage] = useState("");
  const actions = useResource("/api/actions", revision),
    students = useResource("/api/students");
  async function save(e) {
    e.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const r = await api.post("/api/actions", {
        student_ids: selected,
        type,
        description,
        scheduled_date: date || null,
      });
      setMessage(`Saved ${r.data.created} action plans.`);
      setRevision((v) => v + 1);
      setDescription("");
    } catch (e) {
      setMessage(e.response?.data?.detail || "Could not save action plan.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="space-y-8">
      <PageTitle
        title="Readiness action plans"
        subtitle="Plan practical support for an individual student or selected cohort."
      />
      {role !== "STUDENT" && (
        <Card title="Create an action plan">
          <form onSubmit={save} className="space-y-5">
            <label className="block text-sm">
              Students (select one or more)
              <select
                aria-label="Students"
                multiple
                required
                className={`${inputClass} mt-2 min-h-32`}
                value={selected}
                onChange={(e) =>
                  setSelected(
                    Array.from(e.target.selectedOptions, (o) => o.value),
                  )
                }
              >
                {students.data?.map((s) => (
                  <option value={s.id} key={s.id}>
                    {s.name} / {s.branch} / {s.batch}
                  </option>
                ))}
              </select>
            </label>
            {students.error && <p role="alert">Unable to load students.</p>}
            <div className="grid md:grid-cols-2 gap-5">
              <label>
                Action type
                <select
                  className={inputClass}
                  value={type}
                  onChange={(e) => setType(e.target.value)}
                >
                  {actionTypes.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Scheduled date
                <input
                  className={inputClass}
                  type="date"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                />
              </label>
            </div>
            <label className="block">
              Plan
              <textarea
                required
                maxLength={5000}
                className={inputClass}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </label>
            <button className={buttonClass} disabled={busy || !selected.length}>
              {busy ? "Saving..." : "Save action plan"}
            </button>
            {message && (
              <p role="status">
                {typeof message === "string"
                  ? message
                  : JSON.stringify(message)}
              </p>
            )}
          </form>
        </Card>
      )}
      <State loading={actions.loading} error={actions.error} />
      {actions.data && (
        <Card title="Action history">
          {actions.data.length ? (
            actions.data.map((a) => (
              <div className="py-5 border-b" key={a.id}>
                <div className="flex justify-between">
                  <strong>{a.type.replaceAll("_", " ")}</strong>
                  <span className="text-xs uppercase text-emerald-700">
                    {a.status}
                  </span>
                </div>
                <p className="text-sm text-stone-500 mt-1">
                  {students.data?.find((s) => s.id === a.student_id)?.name ||
                    "Student"}{" "}
                  / {a.scheduled_date || "Date not scheduled"}
                </p>
                <p className="mt-3">{a.description}</p>
              </div>
            ))
          ) : (
            <p>No action plans yet.</p>
          )}
        </Card>
      )}
    </div>
  );
}

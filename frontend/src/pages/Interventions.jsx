import { useState } from "react";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import {
  Card,
  PageTitle,
  State,
  useResource,
  inputClass,
} from "../components/Placement";
import { Badge, Button, EmptyState } from "../components/ui";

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
  const [revision, setRevision] = useState(0);
  const [selected, setSelected] = useState([]);
  const [type, setType] = useState("APTITUDE_REMEDIATION");
  const [description, setDescription] = useState("");
  const [date, setDate] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const actions = useResource("/api/actions", revision);
  const students = useResource("/api/students");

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
    } catch (err) {
      setMessage(
        err.response?.data?.detail || "Could not save action plan.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6 sm:space-y-8">
      <PageTitle
        title="Readiness Action Plans"
        eyebrow="TPC Cohort Interventions"
        subtitle="Assign practical remediation, mock interviews, and project reviews for an individual student or selected cohort."
      />

      {role !== "STUDENT" && (
        <Card title="Create an Action Plan">
          <form onSubmit={save} className="space-y-5">
            <label className="block text-xs font-semibold uppercase tracking-wider text-stone-600">
              Students (select one or more)
              <select
                aria-label="Students"
                multiple
                required
                className={`${inputClass} mt-1.5 min-h-32 font-normal`}
                value={selected}
                onChange={(e) =>
                  setSelected(
                    Array.from(e.target.selectedOptions, (o) => o.value),
                  )
                }
              >
                {students.data?.map((s) => (
                  <option value={s.id} key={s.id}>
                    {s.name} · {s.branch} · {s.batch}
                  </option>
                ))}
              </select>
            </label>
            {students.error && (
              <p role="alert" className="text-xs font-medium text-rose-700">
                Unable to load students.
              </p>
            )}

            <div className="grid md:grid-cols-2 gap-4">
              <label className="block text-xs font-semibold uppercase tracking-wider text-stone-600">
                Action Type
                <select
                  className={`${inputClass} mt-1.5 font-normal`}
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
              <label className="block text-xs font-semibold uppercase tracking-wider text-stone-600">
                Scheduled Date
                <input
                  className={`${inputClass} mt-1.5 font-mono tabular-nums font-normal`}
                  type="date"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                />
              </label>
            </div>

            <label className="block text-xs font-semibold uppercase tracking-wider text-stone-600">
              Plan Details
              <textarea
                required
                maxLength={5000}
                className={`${inputClass} mt-1.5 min-h-[88px] font-normal`}
                placeholder="Outline specific milestones, practice targets, or review criteria..."
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </label>

            <div className="flex flex-wrap items-center gap-3">
              <Button
                type="submit"
                variant="primary"
                size="md"
                loading={busy}
                disabled={busy || !selected.length}
              >
                {busy
                  ? "Saving..."
                  : `Save Action Plan${selected.length > 0 ? ` (${selected.length})` : ""}`}
              </Button>
              {message && (
                <Badge variant="verified" size="md" role="status">
                  {typeof message === "string"
                    ? message
                    : JSON.stringify(message)}
                </Badge>
              )}
            </div>
          </form>
        </Card>
      )}

      <State loading={actions.loading} error={actions.error} />

      {actions.data && (
        <Card
          title="Action History"
          action={
            <Badge variant="neutral" size="sm" className="font-mono tabular-nums">
              {actions.data.length} logged
            </Badge>
          }
        >
          {actions.data.length ? (
            <div className="divide-y divide-[#EFE7DA]">
              {actions.data.map((a) => (
                <div className="py-4 first:pt-0 last:pb-0 space-y-1.5" key={a.id}>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <strong className="text-sm font-semibold text-stone-900">
                      {a.type.replaceAll("_", " ")}
                    </strong>
                    <Badge
                      variant={a.status === "COMPLETED" ? "verified" : "warning"}
                      dot
                      size="sm"
                    >
                      {a.status}
                    </Badge>
                  </div>
                  <p className="text-xs font-mono tabular-nums text-stone-500">
                    {students.data?.find((s) => s.id === a.student_id)?.name ||
                      "Student"}{" "}
                    · {a.scheduled_date || "Date not scheduled"}
                  </p>
                  <p className="text-xs sm:text-sm text-stone-700 leading-relaxed pt-1">
                    {a.description}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              title="No action plans yet"
              description="Assign a targeted remediation or mock interview plan above to track follow-ups."
            />
          )}
        </Card>
      )}
    </div>
  );
}

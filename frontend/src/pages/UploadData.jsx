import { useState } from "react";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import {
  Card,
  PageTitle,
  inputClass,
  buttonClass,
  useResource,
} from "../components/Placement";
const types = {
  students: [
    "Student master",
    "roll_no,name,branch,batch,cgpa,marks_10,marks_12,active_backlogs",
  ],
  "company-criteria": [
    "Company criteria",
    "company_name,role_name,company_track,min_cgpa,min_10th,min_12th,max_active_backlogs,branches,batches",
  ],
  "company-visits": [
    "Company visits",
    "company_name,role_name,visit_date,academic_year",
  ],
  "oa-results": [
    "OA results",
    "roll_no,company_name,role_name,visit_date,appeared,status",
  ],
  "recruitment-rounds": [
    "Recruitment rounds",
    "roll_no,company_name,role_name,visit_date,round_name,round_order,appeared,status",
  ],
  "skill-assessments": [
    "Skill assessments (DSA, DBMS, OS, Networks, OOP, System Design, Aptitude, Reasoning)",
    "roll_no,dsa_score,dbms_score,os_score,cn_score,oop_score,system_design_score,aptitude_score,reasoning_score,assessment_source,assessed_at",
  ],
  "mock-assessments": [
    "Mock assessments & practice tests",
    "roll_no,dsa_score,aptitude_score,reasoning_score,assessment_source,assessed_at",
  ],
};
export default function UploadData() {
  const { role } = useAuth();
  const [kind, setKind] = useState("students"),
    [file, setFile] = useState(null),
    [sheet, setSheet] = useState("");
  const [report, setReport] = useState(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(null),
    [revision, setRevision] = useState(0);
  const history = useResource("/api/imports", revision);
  const reset = () => {
    setReport(null);
    setError(null);
  };
  async function submit(mode) {
    setBusy(true);
    setError(null);
    const body = new FormData();
    body.append("file", file);
    try {
      const r = await api.post(
        `/api/uploads/${kind}?mode=${mode}${sheet ? `&sheet=${encodeURIComponent(sheet)}` : ""}`,
        body,
        { headers: { "Content-Type": "multipart/form-data" } },
      );
      setReport(r.data);
      if (mode === "import") setRevision((v) => v + 1);
    } catch (e) {
      setError(
        e.response?.data?.detail ||
          "Upload failed. Check file format and try again.",
      );
      setReport(null);
    } finally {
      setBusy(false);
    }
  }
  async function download(id) {
    try {
      const r = await api.get(`/api/imports/${id}?download=true`, {
        responseType: "blob",
      });
      const url = URL.createObjectURL(r.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = "import-errors.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setError("Could not download the error report.");
    }
  }
  return (
    <div className="space-y-8">
      <PageTitle
        title="Placement data imports"
        subtitle="Import student master, company criteria and visits before historical recruitment rounds. Validation does not save data."
      />
      <Card title="Validate and import">
        <div className="grid md:grid-cols-2 gap-5">
          <label className="text-sm">
            Data type
            <select
              disabled={busy}
              className={`${inputClass} mt-2`}
              value={kind}
              onChange={(e) => {
                setKind(e.target.value);
                reset();
              }}
            >
              {Object.entries(types)
                .filter(([k]) => role === "ADMIN" || k !== "company-criteria")
                .map(([k, [name]]) => (
                  <option key={k} value={k}>
                    {name}
                  </option>
                ))}
            </select>
          </label>
          <label className="text-sm">
            Excel sheet name (optional)
            <input
              disabled={busy}
              value={sheet}
              onChange={(e) => {
                setSheet(e.target.value);
                reset();
              }}
              className={`${inputClass} mt-2`}
              placeholder="First sheet by default"
            />
          </label>
        </div>
        <div className="rounded-2xl bg-[#FAF6F0] border border-stone-200 p-5 my-6">
          <p className="text-xs uppercase tracking-wider font-bold mb-2">
            Canonical columns
          </p>
          <code className="text-sm break-all">{types[kind][1]}</code>
          <p className="text-xs text-stone-500 mt-3">
            Common aliases such as Roll No and Enrollment No are recognized.
            Dates: YYYY-MM-DD. Track: SERVICE or PRODUCT. Appeared: true/false.
            Empty branch/batch criteria allow all.
          </p>
        </div>
        <label
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            if (!busy) {
              setFile(e.dataTransfer.files[0] || null);
              reset();
            }
          }}
          className="block rounded-[28px] border-2 border-dashed border-stone-300 p-8 text-center hover:border-emerald-500"
        >
          <span className="block font-bold mb-4">
            Drop an Excel or CSV file, or choose one
          </span>
          <input
            aria-label="Placement data file"
            disabled={busy}
            type="file"
            accept=".csv,.xlsx,.xls"
            onChange={(e) => {
              setFile(e.target.files[0] || null);
              reset();
            }}
          />
          <p className="text-sm text-stone-500 mt-3">
            {file?.name || "CSV, XLSX or XLS / up to 10 MB"}
          </p>
        </label>
        <div className="flex flex-wrap gap-4 mt-6">
          <button
            className={buttonClass}
            disabled={!file || busy}
            onClick={() => submit("validate")}
          >
            {busy ? "Processing..." : "Validate"}
          </button>
          <button
            className={buttonClass}
            disabled={
              busy ||
              !report ||
              report.mode !== "validate" ||
              !report.rows_accepted
            }
            onClick={() => submit("import")}
          >
            Import accepted rows
          </button>
        </div>
        {error && (
          <p role="alert" className="text-rose-700 mt-4">
            {typeof error === "string" ? error : JSON.stringify(error)}
          </p>
        )}
      </Card>
      {report && (
        <Card
          title={
            report.mode === "import" ? "Import complete" : "Validation report"
          }
        >
          <div className="flex flex-wrap gap-8 text-lg font-bold">
            <span>Accepted: {report.rows_accepted}</span>
            <span>Rejected: {report.rows_rejected}</span>
            <span>Warnings: {report.warnings.length}</span>
          </div>
          <p className="text-sm text-stone-500 mt-3">
            {report.mode === "validate"
              ? "Preview only. Import revalidates the file against current database records. Existing student profiles and current company criteria are updated; duplicate visits and rounds are rejected."
              : "Accepted rows were saved. Rejected rows were not imported."}
          </p>
          {report.warnings.map((w, i) => (
            <p key={i} className="text-amber-700 mt-3">
              {w}
            </p>
          ))}
          <div className="max-h-96 overflow-auto mt-4">
            {report.errors.map((e) => (
              <div key={e.row} className="border-b py-3">
                <strong>Row {e.row}</strong>
                {e.errors.map((x, i) => (
                  <p key={i} className="text-sm text-rose-700">
                    {x.field}: {x.message}
                  </p>
                ))}
              </div>
            ))}
          </div>
          {report.import_id && (
            <button
              className={`${buttonClass} mt-4`}
              onClick={() => download(report.import_id)}
            >
              Download error report
            </button>
          )}
        </Card>
      )}
      <Card title="Recent imports">
        {history.error && <p role="alert">Unable to load import history.</p>}
        {history.loading ? (
          <p>Loading...</p>
        ) : history.data?.length ? (
          history.data.map((r) => (
            <div
              className="flex flex-wrap justify-between gap-3 border-b py-4"
              key={r.id}
            >
              <div>
                <strong>{types[r.data_type]?.[0] || r.data_type}</strong>
                <p className="text-sm text-stone-500">
                  {new Date(r.created_at).toLocaleString()} /{" "}
                  {r.report.rows_accepted} accepted / {r.report.rows_rejected}{" "}
                  rejected
                </p>
              </div>
              <button
                className="font-bold text-emerald-700"
                onClick={() => download(r.id)}
              >
                Error report
              </button>
            </div>
          ))
        ) : (
          <p>No imports yet.</p>
        )}
      </Card>
    </div>
  );
}

import { useState } from "react";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import {
  Card,
  PageTitle,
  inputClass,
  useResource,
} from "../components/Placement";
import { Badge, Button, EmptyState } from "../components/ui";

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
  const [kind, setKind] = useState("students");
  const [file, setFile] = useState(null);
  const [sheet, setSheet] = useState("");
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [revision, setRevision] = useState(0);
  const [dragging, setDragging] = useState(false);
  const history = useResource("/api/imports", revision);

  const reset = () => {
    setReport(null);
    setError(null);
  };

  async function submit(mode) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const body = new FormData();
      body.append("file", file);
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

  const availableTypes = Object.entries(types).filter(
    ([k]) => role === "ADMIN" || k !== "company-criteria",
  );

  return (
    <div className="space-y-6 sm:space-y-8">
      <PageTitle
        title="Placement Data Imports"
        eyebrow="Validated Ingestion Pipeline"
        subtitle="Import student master, company criteria, and visits before historical recruitment rounds. Dry-run validation never alters saved database records."
      />

      <Card title="1. Select Dataset & Upload File">
        {/* Dataset Selector Pills */}
        <div className="flex flex-wrap gap-1.5 mb-5">
          {availableTypes.map(([k, [label]]) => {
            const shortLabel = label.split("(")[0].trim();
            const isSelected = kind === k;
            return (
              <button
                key={k}
                type="button"
                disabled={busy}
                onClick={() => {
                  setKind(k);
                  reset();
                }}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition-all cursor-pointer border ${
                  isSelected
                    ? "bg-[#1B4332] text-[#FAF6F0] border-[#1B4332]"
                    : "bg-[#FAF6F0] text-stone-700 border-[#E7DFD3] hover:bg-[#F3ECE1]"
                }`}
              >
                {shortLabel}
              </button>
            );
          })}
        </div>

        <div className="grid md:grid-cols-2 gap-4">
          <label className="block text-xs font-semibold uppercase tracking-wider text-stone-600">
            Data type
            <select
              disabled={busy}
              className={`${inputClass} mt-1.5 font-normal`}
              value={kind}
              onChange={(e) => {
                setKind(e.target.value);
                reset();
              }}
            >
              {availableTypes.map(([k, [name]]) => (
                <option key={k} value={k}>
                  {name}
                </option>
              ))}
            </select>
          </label>
          <label className="block text-xs font-semibold uppercase tracking-wider text-stone-600">
            Excel sheet name (optional)
            <input
              disabled={busy}
              value={sheet}
              onChange={(e) => {
                setSheet(e.target.value);
                reset();
              }}
              className={`${inputClass} mt-1.5 font-normal`}
              placeholder="First sheet by default"
            />
          </label>
        </div>

        <div className="rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] p-4 my-5">
          <div className="flex items-center justify-between gap-2 mb-1.5">
            <p className="text-[11px] uppercase tracking-wider font-semibold text-stone-600">
              Canonical Columns
            </p>
            <Badge variant="neutral" size="sm">
              Aliases auto-mapped
            </Badge>
          </div>
          <code className="text-xs font-mono break-all text-[#1B4332] font-medium block">
            {types[kind][1]}
          </code>
          <p className="text-xs text-stone-500 mt-2 leading-relaxed">
            Common headers such as Roll No and Enrollment No are recognized. Dates: YYYY-MM-DD.
            Track: SERVICE or PRODUCT. Appeared: true/false. Empty branch/batch criteria allow all.
          </p>
        </div>

        <label
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            if (!busy) {
              setFile(e.dataTransfer.files[0] || null);
              reset();
            }
          }}
          className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition-colors cursor-pointer ${
            dragging
              ? "border-[#1B4332] bg-[#E7F0EA]/40"
              : "border-[#D6CFC2] bg-[#FAF6F0]/60 hover:border-[#1B4332]/60"
          }`}
        >
          <div className="w-11 h-11 rounded-2xl bg-[#E7F0EA] text-[#1B4332] flex items-center justify-center mb-3">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.85} viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
            </svg>
          </div>
          <span className="font-semibold text-sm text-stone-900 mb-2">
            Drop an Excel or CSV file here, or browse
          </span>
          <input
            aria-label="Placement data file"
            disabled={busy}
            type="file"
            accept=".csv,.xlsx,.xls"
            className="text-xs text-stone-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-xl file:border file:border-[#BBD4C3] file:bg-[#E7F0EA] file:text-[#143325] file:font-semibold file:text-xs cursor-pointer"
            onChange={(e) => {
              setFile(e.target.files[0] || null);
              reset();
            }}
          />
          <p className="text-xs font-mono tabular-nums text-stone-500 mt-3">
            {file?.name
              ? `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`
              : "CSV, XLSX or XLS · up to 10 MB"}
          </p>
        </label>

        <div className="flex flex-wrap items-center gap-3 mt-5">
          <Button
            variant="secondary"
            size="md"
            loading={busy}
            disabled={!file || busy}
            onClick={() => submit("validate")}
          >
            {busy ? "Processing..." : "Dry-Run Validate"}
          </Button>
          <Button
            variant="primary"
            size="md"
            loading={busy}
            disabled={
              busy ||
              !report ||
              report.mode !== "validate" ||
              !report.rows_accepted
            }
            onClick={() => submit("import")}
          >
            Commit Import ({report?.rows_accepted ?? 0} accepted)
          </Button>
        </div>

        {error && (
          <p
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-800 mt-4"
          >
            {typeof error === "string" ? error : JSON.stringify(error)}
          </p>
        )}
      </Card>

      {report && (
        <Card
          title={
            report.mode === "import" ? "Import Complete" : "Dry-Run Validation Report"
          }
          action={
            report.import_id && (
              <Button
                variant="secondary"
                size="sm"
                onClick={() => download(report.import_id)}
              >
                Download error report CSV
              </Button>
            )
          }
        >
          <div className="grid sm:grid-cols-3 gap-4 mb-4">
            <div className="rounded-xl bg-[#E7F0EA]/70 border border-[#BBD4C3] p-3.5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-[#143325]">
                Accepted Rows
              </span>
              <p className="text-2xl font-bold font-mono tabular-nums text-[#1B4332] mt-1">
                {report.rows_accepted}
              </p>
            </div>
            <div className="rounded-xl bg-rose-50/70 border border-rose-200/80 p-3.5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-rose-900">
                Rejected Rows
              </span>
              <p className="text-2xl font-bold font-mono tabular-nums text-rose-800 mt-1">
                {report.rows_rejected}
              </p>
            </div>
            <div className="rounded-xl bg-amber-50/70 border border-amber-200/80 p-3.5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-amber-900">
                Warnings
              </span>
              <p className="text-2xl font-bold font-mono tabular-nums text-amber-800 mt-1">
                {report.warnings.length}
              </p>
            </div>
          </div>

          <p className="text-xs text-stone-500 mb-4 leading-relaxed">
            {report.mode === "validate"
              ? "Preview only. Commit Import revalidates against live database records. Existing student profiles and company criteria update idempotently; duplicate visits and rounds are rejected."
              : "Accepted rows were committed. Rejected rows were skipped and remain downloadable in the error CSV."}
          </p>

          {report.warnings.map((w, i) => (
            <p
              key={i}
              className="rounded-xl bg-amber-50 border border-amber-200 px-3.5 py-2 text-xs font-medium text-amber-900 mb-2"
            >
              {w}
            </p>
          ))}

          {report.errors?.length > 0 && (
            <div className="overflow-x-auto max-h-80 rounded-xl border border-[#E7DFD3] mt-4">
              <table className="w-full text-xs text-left border-collapse">
                <thead className="sticky top-0 bg-[#F3ECE1] border-b border-[#E3D8C8]">
                  <tr className="text-[11px] uppercase tracking-wider font-semibold text-stone-600">
                    <th className="py-2.5 px-3 w-24">Row</th>
                    <th className="py-2.5 px-3">Validation Errors</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EFE7DA] bg-[#FFFDF9]">
                  {report.errors.map((e) => (
                    <tr key={e.row} className="hover:bg-[#FAF6F0]">
                      <td className="py-2.5 px-3 font-mono tabular-nums font-semibold text-stone-900 align-top">
                        Row {e.row}
                      </td>
                      <td className="py-2.5 px-3 space-y-1">
                        {e.errors.map((x, i) => (
                          <p key={i} className="text-rose-800 font-medium">
                            <span className="font-mono font-semibold">{x.field}:</span>{" "}
                            {x.message}
                          </p>
                        ))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      <Card title="Recent Imports">
        {history.error && (
          <p role="alert" className="text-xs font-medium text-rose-700">
            Unable to load import history.
          </p>
        )}
        {history.loading ? (
          <p className="text-xs text-stone-500">Loading import history...</p>
        ) : history.data?.length ? (
          <div className="divide-y divide-[#EFE7DA]">
            {history.data.map((r) => (
              <div
                className="flex flex-wrap items-center justify-between gap-3 py-3.5 first:pt-0 last:pb-0"
                key={r.id}
              >
                <div>
                  <strong className="text-sm font-semibold text-stone-900">
                    {types[r.data_type]?.[0] || r.data_type}
                  </strong>
                  <p className="text-xs font-mono tabular-nums text-stone-500 mt-0.5">
                    {new Date(r.created_at).toLocaleString()} ·{" "}
                    <span className="text-[#1B4332] font-semibold">
                      {r.report.rows_accepted} accepted
                    </span>{" "}
                    ·{" "}
                    <span className="text-rose-700">
                      {r.report.rows_rejected} rejected
                    </span>
                  </p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-[#1B4332]"
                  onClick={() => download(r.id)}
                >
                  Error report CSV ↓
                </Button>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState
            title="No imports recorded yet"
            description="Validate and commit your first student master or criteria sheet above."
          />
        )}
      </Card>
    </div>
  );
}

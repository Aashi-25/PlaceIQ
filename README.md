# PlaceIQ

**Placement Prediction & Readiness System**

PlaceIQ helps students and Training & Placement Cell (TPC) teams understand campus eligibility, opportunity restrictions and recruitment progress. It is a student-support system, not a hiring decision engine.

This is an incremental migration of the existing Sentinel application. React, Vite, Tailwind, Framer Motion, Recharts, FastAPI, SQLAlchemy and Supabase remain the stack. Existing student UUIDs and legacy records are retained.

## Current milestone: Phases 1 and 2

Implemented:

- Supabase session sign-in, server-side role checks and student ownership enforcement.
- Student master, company criteria, company visits, OA and generic recruitment-round CSV/XLSX/XLS ingestion.
- Header detection in the first 20 rows, common column aliases, validation, duplicate detection and row reports.
- Separate validation and import operations; validation rolls back all writes.
- SHA-256 normalized roll-number matching; API student profiles exclude raw and hashed roll numbers.
- Deterministic company eligibility with exact policy comparisons and unknown states.
- Opportunity Lockout Index, company directory, student diagnosis and TPC batch dashboard.
- Recruitment history, preserved visit criteria snapshots and explicit absent outcomes.
- Company/criteria management, role changes, import reports and audit history.
- Persistent readiness action plans for one or several selected students.

### Why placement is stage-based

Eligibility, OA participation, OA clearance and technical rounds describe different populations. Failing a policy rule does not imply low technical capability. Absence does not mean OA failure. Later rounds may not have been recorded at all.

The application therefore shows **current eligibility**, **recorded stage history** and **model-estimated readiness** separately. Missing predictions return `UNAVAILABLE` and `probability: null`.

### Eligibility and opportunity lockout

Eligibility compares CGPA, 10th and 12th percentages, active backlogs, allowed branches and batches. Unknown required values produce an unknown result unless a known failed criterion already establishes a block. Additional unimplemented criteria require manual verification.

`lockout_index = blocked_opportunities / total_configured_opportunities * 100`

The opportunity unit is a **company-role pair**. Branch and batch exclusions count as policy blocks. Unknown opportunities remain in the denominator and the result is marked partial. No configured opportunities returns null rather than 0%. Multiple restriction reasons can apply to one opportunity.

For 34 blocked out of 54 opportunities the index is **62.96%**. A student with CGPA 8.7 and 12th marks 57 may be blocked by a 60% board requirement; this says nothing about technical capability.

### Actionability

Historical board marks and completed outcomes are immutable. Recommendations target suitable companies or backlog clearance. Backlog unlock counts rerun every criterion, so a company still blocked by board marks is not counted as unlocked. Future CGPA planning, skill scoring and model counterfactuals are later-phase work.

## Architecture

```text
Existing React pages + shared components
                  |
        FastAPI /api + Supabase JWT verification
                  |
       Trusted profiles / role and ownership checks
                  |
  Pandas ingestion -> validation -> hashed matching
                  |
     SQLAlchemy -> Supabase PostgreSQL
                  |
  Rule-based eligibility -> lockout -> diagnosis / TPC dashboard
```

Key implementation locations:

- `backend/app/models/placement.py`: placement entities.
- `backend/app/schemas/placement.py`: validated inputs.
- `backend/app/services/ingestion.py`: shared Excel/CSV processing.
- `backend/app/services/eligibility.py`: eligibility, lockout and actionable policy guidance.
- `backend/app/services/diagnosis.py`: diagnosis aggregation.
- `backend/app/routers/placement.py`: authorized placement APIs.
- `backend/app/migrate.py`: versioned transactional PostgreSQL migration.
- `frontend/src/components/Placement.jsx`: shared cards, metrics, loading/error states and eligibility table.

Legacy routes remain restricted to ADMIN and are hidden from the new OpenAPI schema. The placement interface does not consume legacy risk scores or demo endpoints.

## Setup

Use Python 3.10+ and a Node.js release compatible with the installed Vite version (Node 22.12+ recommended for this repository).

### Backend

From `backend`:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If `.env` already exists, retain it and check these keys rather than overwriting it:

```dotenv
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anonymous-key
SUPABASE_SERVICE_KEY=your-service-role-key
DATABASE_URL=postgresql://postgres:password@your-database-host:5432/postgres
```

Use the Supabase PostgreSQL connection string appropriate to your network. The backend DB connection must be an authorized server connection capable of migrations and access to RLS-protected tables. Never put the service-role key or database credentials in frontend variables.

Apply the migration explicitly:

```powershell
.venv/Scripts/python.exe -m app.migrate
```

Migration `001_placeiq`:

- Adds placement fields without replacing student UUIDs or deleting legacy tables.
- Backfills normalized roll hashes and branch from existing enrollment/department data.
- Leaves unknown academic values null.
- Creates placement tables, uniqueness and range constraints.
- Enables RLS and revokes browser `anon`/`authenticated` access on application tables. The browser accesses data through FastAPI.
- Records the migration version; repeat execution is a no-op.

The migration is transactional. Hash collisions caused by duplicate normalized legacy enrollment numbers stop the migration for correction; they do not silently merge students. Review/back up a deployed database before applying schema changes. API startup no longer creates or alters tables.

Create a user with Supabase Auth, then provision its trusted PlaceIQ profile:

```powershell
.venv/Scripts/python.exe -m app.provision_profile USER_UUID admin@example.edu ADMIN
.venv/Scripts/python.exe -m app.provision_profile USER_UUID tpc@example.edu TPC_COORDINATOR
.venv/Scripts/python.exe -m app.provision_profile USER_UUID student@example.edu STUDENT --student-id STUDENT_UUID
```

Substitute real UUIDs. Roles are `STUDENT`, `TPC_COORDINATOR`, `MENTOR`, `ADMIN`. Existing accounts with only editable `user_metadata.role` must be provisioned; that metadata is no longer an authorization source. Admins can edit existing profile roles in Placement Controls. Students can only see their linked profile and actions.

```powershell
.venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

Health: `http://localhost:8000/` / API docs: `http://localhost:8000/docs`.

### Frontend

From `frontend`:

```powershell
npm.cmd install
Copy-Item .env.example .env
npm.cmd run dev
```

Retain an existing `.env`. Configure `VITE_API_URL`, `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`. The API URL is the backend origin without `/api`. Missing Supabase configuration does not grant demo access. Configure matching frontend origins in backend CORS when deploying.

## Data formats and import order

Synthetic examples in `backend/examples/` are test/demo inputs, not historical training data. Do not import them into an institutional dataset.

1. **Student master** (`students`)

```csv
roll_no,name,branch,batch,cgpa,marks_10,marks_12,active_backlogs
001,Example Student,CSE,2027,8.7,84,57,0
```

2. **Company criteria** (`company-criteria`, ADMIN only)

```csv
company_name,role_name,company_track,min_cgpa,min_10th,min_12th,max_active_backlogs,branches,batches
Example Recruiter,SDE,PRODUCT,7,60,60,0,CSE,2027
```

All numeric criteria are required. Use 0 for no minimum. Empty branches/batches allow all. Multiple values use semicolons or quoted comma-separated lists. `additional_criteria` may contain a JSON object and triggers manual verification until a structured evaluator exists. Tracks are SERVICE or PRODUCT; MASS and CORE TECH are recognized aliases.

3. **Company visits** (`company-visits`)

```csv
company_name,role_name,visit_date,academic_year
Example Recruiter,SDE,2026-09-01,2026-27
```

Import the correct historical criteria before creating a historical visit: the visit snapshots the criteria available at import time. A company-role pair can have one visit per date in this milestone.

4. **OA results** (`oa-results`)

```csv
roll_no,company_name,role_name,visit_date,appeared,status
001,Example Recruiter,SDE,2026-09-01,true,CLEARED
```

5. **Other recruitment rounds** (`recruitment-rounds`)

```csv
roll_no,company_name,role_name,visit_date,round_name,round_order,appeared,status
001,Example Recruiter,SDE,2026-09-01,TECHNICAL 1,2,true,PENDING
```

Use `YYYY-MM-DD` dates. Unknown students, companies and visits are rejected. OA uploads use round OA/order 1; use generic round uploads when a company's OA has another order. Generic round names support APTITUDE, CODING, TECHNICAL 1, TECHNICAL 2, HR and other company-specific stages.

Statuses: `CLEARED`, `NOT_CLEARED`, `ABSENT`, `PENDING`. Qualified/Selected/Yes normalize to CLEARED; No/Failed normalize to NOT_CLEARED. Original status strings are retained. Participation must be explicit for non-absent outcomes. ABSENT requires `appeared=false`; conflicting fields are rejected. Missing result rows never imply failure, advancement or offers.

Roll numbers are read as strings, normalized with Unicode NFKC, whitespace collapse and uppercase, then SHA-256 hashed. Leading zeroes already lost by Excel numeric formatting cannot be recovered; store roll numbers as text. Common aliases include Roll No, Roll Number, Enrollment No, 10th Percentage, 12th Percentage and OA Status. Ambiguous duplicate mapped headers are rejected.

### Validation and import behavior

Choose a data type and file, optionally specify the Excel worksheet name, then Validate. The preview includes accepted/rejected counts, warnings and source row numbers. Import revalidates and saves accepted rows with an audit record. Student masters and current company criteria upsert; existing visits/rounds and duplicates within a file are rejected. Database conflicts roll back the entire import.

All row errors remain available in Recent Imports and downloadable CSV reports. Reports omit raw roll numbers and source rows. Files are processed in memory and are not archived. The upload limit is 10 MB.

## Main APIs

| Endpoint | Purpose |
| --- | --- |
| `GET /api/me` | Verified account role and student link |
| `GET /api/students` | Authorized student roster |
| `GET /api/students/{id}/diagnosis` | Combined placement diagnosis |
| `GET /api/students/{id}/eligibility` | Company-level comparisons |
| `GET /api/students/{id}/lockout` | Lockout summary |
| `GET /api/students/{id}/funnel` | Recorded history and stage availability |
| `GET /api/companies` | Company-role criteria catalog |
| `POST /api/companies`, `PUT /api/companies/{id}` | ADMIN company controls |
| `GET /api/company-visits` | Historical criteria snapshots |
| `POST /api/uploads/{type}?mode=validate|import` | Validated imports |
| `GET /api/imports/{id}?download=true` | Error CSV |
| `GET /api/tpc/dashboard?batch=2027` | Current eligibility and recorded cohort stages |
| `GET/POST /api/actions` | Readiness plans |
| `GET /api/admin/profiles`, `PUT /api/admin/profiles/{id}` | Account role controls |
| `GET /api/admin/audit` | Recent audit events |

Historical funnel counts are unique students per recorded round across visits. These stages may represent different populations; the chart does not imply a single cohort conversion probability. Current eligibility is not retroactively used to alter historical results.

## Privacy

Analytics matching uses roll hashes and relational UUIDs. New master imports do not store raw rolls. Existing legacy enrollment fields are retained for compatibility, access restricted to administrators, and excluded from placement response schemas. Display names are separate from analytics identifiers. Hashing is pseudonymization, not anonymization: roll-number spaces can be enumerable. Access controls still matter.

## ML limitations and next phases

This milestone trains no model and claims no accuracy or calibrated probabilities. The UI uses unavailable states for OA prediction, technical readiness, service/product readiness and SHAP.

- Phase 3: Logistic Regression baseline and XGBoost OA model, evaluated using precision, recall, F1, macro F1, ROC-AUC where valid, confusion matrices and grouped/time-aware splits.
- Train OA only on candidates who appeared with CLEARED/NOT_CLEARED labels. Exclude ABSENT and PENDING by default. Do not include identifiers, future outcomes or post-event assessments as predictors.
- Phase 4: skill indicators and separate service/product readiness; technical clearance only with sufficient reached-round labels.
- Phase 5: SHAP for trained predictions and actionability-constrained counterfactuals. Historical board marks remain immutable.
- Phase 6: deeper cohort trends, notifications and additional workflow polish.

Semester, mock-assessment, project and internship ingestion are not enabled in this milestone. No final placement labels or offers are inferred from OA/technical records. Model artifacts and metadata will be added only alongside real training.

## Verification

```powershell
# From backend
.venv/Scripts/python.exe -m pytest -q
# From frontend
npm.cmd run build
```

Tests use an isolated SQLite database and exercise eligibility, lockout, actionability, Excel/CSV parsing, hashed matching, import rollback, duplicate rejection, history, audit reports, persistent actions and RBAC. They never connect to institutional data. PostgreSQL migration and live Supabase login also require a reachable configured service; passing isolated tests does not establish live connectivity.

For a PostgreSQL migration check, install local PostgreSQL binaries on PATH and run from `backend`:

```powershell
.venv/Scripts/python.exe -m tests.check_postgres_migration
```

This creates a temporary cluster on localhost port 55439 with synthetic data, checks migration idempotence, legacy preservation, RLS and the complete import/diagnosis flow, then stops and removes the cluster. It never connects to the configured `DATABASE_URL`.

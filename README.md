# PlaceIQ

**Placement Intelligence & Readiness System**

PlaceIQ is an institutional intelligence platform designed for students and Training & Placement Cell (TPC) teams to understand campus eligibility, opportunity restrictions, technical engineering capability, and recruitment screening readiness.

PlaceIQ is built around a fundamental product principle:

> **Policy Restriction ≠ Technical Capability ≠ OA Stage Clearance Probability ≠ Final Placement Selection**
>
> PlaceIQ does NOT reduce students to a simplistic `LeetCode + CGPA = Placement Score`. Academic policies, technical competencies, screening test odds, and final hiring decisions describe different populations and must remain distinct.

---

## 5-Layer System Architectu

```text
┌────────────────────────────────────────────────────────────────────────┐
│ LAYER 1: Institutional Policy                                          │
│ Deterministic company eligibility engine & Opportunity Lockout Index   │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼─────────────────────────────────────┐
│ LAYER 2: Skill & Engineering Evidence                                  │
│ Platform sync (LeetCode, CF, CC, GitHub) + Verified Projects &        │
│ Internships + Institutional Skill Assessments (DSA, DBMS, OS, CN)     │
│ ──> Heuristic Service, Product & Technical Readiness Indicators        │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼─────────────────────────────────────┐
│ LAYER 3: Stage Prediction (Gate 2 Real OA Machine Learning)            │
│ Trained classifier (LogisticRegression / XGBoost) predicting empirical │
│ next-stage Online Assessment clearance odds using pre-OA signals only  │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼─────────────────────────────────────┐
│ LAYER 4: Explainability (SHAP)                                         │
│ Local SHAP feature attributions explaining model strengths & hurdles    │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼─────────────────────────────────────┐
│ LAYER 5: Actionability                                                 │
│ Constrained counterfactual pathways & readiness action plans           │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Heuristic Readiness vs. Model-Based Prediction

A core requirement of PlaceIQ is never confusing heuristic aggregate indicators with calibrated probabilistic models:

| Dimension | Heuristic Readiness Indicators | Gate 2 Model-Based OA Prediction |
| :--- | :--- | :--- |
| **Domain** | Service, Product, and Technical Readiness | Online Assessment (OA) Clearance Probability |
| **Method** | Weighted multi-component evidence aggregation with coverage validation | Trained scikit-learn / XGBoost binary classification pipeline |
| **Output** | Score (0–100) + Evidence Coverage % + Status (`HEURISTIC` / `PARTIAL` / `UNAVAILABLE`) | Calibrated Probability (e.g. 0.74) + Percentage (74%) + Confidence (`HIGH` / `MODERATE`) |
| **Low Evidence** | If evidence coverage < 30%, returns `PARTIAL` and avoids misleading aggregate score | If model artifacts do not exist, returns `status: UNAVAILABLE` and `probability: null` |
| **Explainability** | Component-level evidence weights & breakdown tables | **SHAP feature attributions** (strictly applied to the ML model only) |

---

## Features & Subsystems

### 1. Multidimensional Placement Radar
- 6-axis spider web polygon: `DSA / Competitive Coding`, `CS Fundamentals`, `Project Depth`, `Engineering Evidence`, `Assessment Performance`, `Academic Foundation`.
- **Missing Data Correctness**: Unassessed dimensions strictly remain `score: null, available: false` with dashed spokes and ghost nodes. Missing data is **never silently plotted as zero**.

### 2. Evidence Trust & TPC Verification Workflow
- **Student Evidence**: Students submit projects (with GitHub/live URLs, tech stack) and internships.
- **Verification Multipliers**:
  - Projects: `TPC_VERIFIED` (1.0), `AUTO_VERIFIED` (0.8), `UNVERIFIED` (0.4), `REJECTED` (0.0).
  - Internships: `VERIFIED` (1.0), `UNVERIFIED` (0.4), `REJECTED` (0.0).
- **TPC Review UI**: Coordinators/mentors review repositories, deployments, assign auditable complexity scores, and verify/reject evidence via `PUT /api/tpc/students/{id}/projects/{pid}/verification`.

### 3. Platform Synchronization with Provenance & Cooldown
- Syncs public profiles from **LeetCode**, **Codeforces**, **CodeChef**, and **GitHub**.
- **Provenance Tracking**: Records `sync_source` (`OFFICIAL_API`, `PUBLIC_GRAPHQL`, `COMMUNITY_API`) and explicitly labels ownership as `ownership_status: "SELF_DECLARED"` (does not falsely claim verified identity).
- **Accurate Metrics**: Codeforces solved count is strictly labeled `codeforces_recent_unique_solved` (derived from recent submission history, not lifetime).
- **Sync Cooldown**: Enforces a 5-minute cooldown (`SYNC_COOLDOWN_SECONDS = 300`) with persistent PostgreSQL caching.

### 4. Institutional Skill Assessment Ingestion
- Upload CSV/Excel test results for official university/mock tests:
  `roll_no, dsa_score, dbms_score, os_score, cn_score, oop_score, system_design_score, aptitude_score, reasoning_score, assessment_source, assessed_at`
- Enforces strict 0–100 range validation and SHA-256 roll hash normalization.
- Instantly updates student radar charts and readiness tracks.

### 5. Gate 2 OA Clearance Readiness ML Pipeline
- Located in `backend/app/ml/`:
  - `dataset.py`: Extracts historical recruitment records where `round_name == 'OA'` and `appeared == True`. Strictly separates `INSTITUTIONAL` and `SYNTHETIC_DEMO` datasets. Assembles pre-OA features (CGPA, branch, backlogs, assessments, prior OA clearance rate) without temporal leakage.
    - **Temporal Guard**: Assessments are filtered to `assessed_at <= visit_date`.
    - **Live Profile Isolation**: Un-snapshot platform stats (LeetCode/CF) are excluded from historical supervised training.
    - **Historical Company Criteria**: Prioritizes `CompanyVisit.criteria_snapshot` over current criteria.
    - **No Domain Default Inventions**: Missing values are preserved as `NaN` for standardized median imputation.
  - `preprocessing.py`: Reproducible `ColumnTransformer` with median numerical imputation and categorical one-hot encoding.
  - `train_oa.py`:
    - Model selection via **GroupKFold cross-validation** strictly within the training split (grouped by `student_id`).
    - Evaluates class-imbalance weighting (`balanced` Logistic Regression and `scale_pos_weight` XGBoost).
    - Single final evaluation on an untouched, grouped test split.
    - Generates and persists representative training background (`oa_shap_background.joblib`).
  - `predict.py`: Real-time inference service returning `DEMO_MODEL` for synthetic demo models, `MODEL` for validated institutional models, or `UNAVAILABLE` when unready.
  - `evaluate.py`: Computes Precision, Recall, F1, Macro F1, ROC-AUC, **PR-AUC (Average Precision)**, Brier score, and Confusion Matrix.

> [!IMPORTANT]
> **Dataset Provenance & Non-Guarantee Policy:**
> - The Gate 2 model predicts **initial Online Assessment (OA) clearance readiness**, NOT final placement, job offers, or selection guarantees.
> - Models trained on `seed_historical_recruitment.py` are strictly marked `SYNTHETIC_DEMO` (`DEMO_MODEL`). Do not use synthetic seed data for institutional evaluation or final reported metrics.

### 6. Model Explainability with SHAP
- Located in `backend/app/services/explainability/shap_service.py`.
- Computes mathematical SHAP values from the trained model using saved training background.
- Aggregates one-hot categories back to root domain features.
- Never fabricates synthetic attributions if an exception occurs (returns `available: false`).

### 7. Constrained Actionable Counterfactual Engine
- Located in `backend/app/services/counterfactual/counterfactual_engine.py`.
- Enforces strict separation between **immutable** records (10th, 12th marks, branch, past OA history) and **actionable** competencies (aptitude, reasoning, DSA, backlogs).
- Never invents baseline scores for missing assessments (requires diagnostic assessments before projecting improvements).
- Bounds actionable simulated increments (+5, +10, +15 max) and computes projected probability delta without guaranteeing job offers.

### 8. Gate 3 Interview Readiness, Evidence Automation & Reporting
- **Technical Interview Readiness Index**: Located in `backend/app/services/readiness/interview_readiness.py`; evaluates Skill Depth (40%), Verified Evidence Depth (35%), and Engineering Activity (25%) via `/api/student/interview-readiness` and `/api/admin/interview-readiness/batch`.
- **Automated Project Verification**: `backend/app/services/verification/` checks GitHub repository metadata and live deployment URLs (`AUTO_VERIFIED`).
- **Official Dossier Exports (PDF & DOCX)**: `backend/app/services/pdf/dossier_generator.py` and `backend/app/services/reports/dossier_docx.py` serve downloadable PDF and BPIT-formatted DOCX dossiers (`/api/student/export-pdf`, `/api/student/export-docx`, `/api/students/{id}/dossier/docx`, and `/api/tpc/students/{id}/export-pdf|export-docx`).
- **Placement Copilot & Notifications**: Grounded Gemini chatbot (`/api/chatbot/`) and SMTP email notifications (`backend/app/services/notifications/email_service.py`) for project reviews and action plans.
- **Company Intelligence**: TPC/Admin company analytics (`/api/companies/intelligence`) surfacing cutoff policies, per-company cohort eligibility, primary lockout bottlenecks, and historical `CompanyVisit.criteria_snapshot` drift.

---

## Technology Stack

- **Frontend**: React (Vite), Tailwind CSS, Framer Motion, Recharts, Axios.
- **Backend**: FastAPI, SQLAlchemy, PostgreSQL, Pydantic v2, Python-Multipart, Pandas, OpenPyXL, ReportLab, Google Generative AI.
- **Machine Learning**: Scikit-Learn (`1.5.2`), XGBoost, SHAP, Joblib.
- **Auth & Database**: Supabase Auth (JWT role verification: `STUDENT`, `TPC_COORDINATOR`, `MENTOR`, `ADMIN`).

---

## Setup & Running Locally

### Backend Configuration

1. In `backend/.env` (or root `.env` for Docker — see `.env.example`):
```dotenv
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anonymous-key
SUPABASE_SERVICE_KEY=your-service-role-key
DATABASE_URL=postgresql://postgres:password@host:5432/postgres
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000
GEMINI_API_KEY=
SMTP_ENABLED=false
```

2. Install dependencies:
```powershell
cd backend
pip install -r requirements.txt
```

3. Run schema migrations:
```powershell
python -m app.migrate
```

4. Train OA model:
- **Production Institutional Mode** (default; requires >= 100 institutional round outcomes):
```powershell
python -m app.ml.train_oa --mode institutional
```
- **Demo Mode** (for development, architecture testing, and viva demonstration):
```powershell
python -m app.ml.train_oa --mode demo
```

5. Start backend development server:
```powershell
uvicorn app.main:app --reload --port 8000
```

### Frontend Configuration

1. In `frontend/.env`:
```dotenv
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anonymous-key
VITE_API_URL=http://localhost:8000
```

2. Install and run frontend:
```powershell
cd frontend
npm install
npm run dev
```

---

## Running with Docker

1. Copy `.env.example` to `.env` in the repository root and fill in your Supabase credentials:
```powershell
Copy-Item .env.example .env
```

2. Build and start PostgreSQL, FastAPI backend, and Nginx-served Vite frontend:
```powershell
docker compose up --build -d
```

3. Run schema migrations inside the backend container (first startup; if using the fresh local `postgres` container instead of Supabase Postgres, create the `anon` and `authenticated` roles first):
```powershell
docker compose exec postgres psql -U postgres -d placeiq -c "CREATE ROLE anon NOLOGIN;" -c "CREATE ROLE authenticated NOLOGIN;"
docker compose exec backend python -m app.migrate
```

4. Access the services:
- **Frontend**: http://localhost:3000
- **Backend API & Swagger Docs**: http://localhost:8000/docs

5. Stop containers:
```powershell
docker compose down
```

> **Cloud Deployment:** [frontend/vercel.json](frontend/vercel.json) configures SPA routing rewrites for Vite deployments on Vercel (set `VITE_API_URL`, `VITE_SUPABASE_URL`, and `VITE_SUPABASE_ANON_KEY`). [render.yaml](render.yaml) configures the containerized FastAPI backend service for Render.

---

## Testing

Run the automated backend test suite:
```powershell
cd backend
pytest tests/ -v
```

The automated test suite validates:
- Eligibility rules, Opportunity Lockout, company intelligence cohort aggregation, and immutable recommendation logic.
- Evidence verification workflow, automated GitHub/live URL checks, and auditable project complexity scoring.
- Skill & mock assessment ingestion (`backend/examples/skill-assessments.csv`, `mock-assessments.csv`) and automatic radar updates.
- Real OA dataset construction without temporal leakage, Logistic Regression vs. XGBoost evaluation with group-aware splitting, SHAP explainability, and constrained counterfactual simulations.
- Gate 3 interview readiness, Placement Copilot chatbot, SMTP notification logging, PDF & DOCX dossier exports, student ownership isolation, and RBAC.

Run frontend production build verification:
```powershell
cd frontend
npm run build
```

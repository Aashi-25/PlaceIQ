# PlaceIQ

**Placement Intelligence & Readiness System**

PlaceIQ is an institutional intelligence platform designed for students and Training & Placement Cell (TPC) teams to understand campus eligibility, opportunity restrictions, technical engineering capability, and recruitment screening readiness.

PlaceIQ is built around a fundamental product principle:

> **Policy Restriction ≠ Technical Capability ≠ OA Stage Clearance Probability ≠ Final Placement Selection**
>
> PlaceIQ does NOT reduce students to a simplistic `LeetCode + CGPA = Placement Score`. Academic policies, technical competencies, screening test odds, and final hiring decisions describe different populations and must remain distinct.

---

## 5-Layer System Architecture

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

### 5. Gate 2 OA Machine Learning Pipeline
- Located in `backend/app/ml/`:
  - `dataset.py`: Extracts historical recruitment records where `round_name == 'OA'` and `appeared == True`. Strictly excludes `ABSENT` and `PENDING`. Assembles pre-OA features (CGPA, branch, backlogs, assessments, dev profile, prior OA clearance rate) without temporal leakage.
  - `preprocessing.py`: Reproducible `ColumnTransformer` with median imputation and standardization.
  - `train_oa.py`: Evaluates baseline `LogisticRegression` against `XGBClassifier` using `GroupShuffleSplit` (grouped by student to prevent data contamination). Selects best model based on validation Macro F1 & ROC-AUC.
  - `predict.py`: Real-time inference service with cached artifacts (`backend/ml_models/`).
  - `evaluate.py`: Computes Precision, Recall, F1, Macro F1, ROC-AUC, Brier score, and Confusion Matrix.

### 6. Model Explainability with SHAP
- Located in `backend/app/services/explainability/shap_service.py`.
- Computes mathematical SHAP values from the trained model.
- Converts raw features into human-friendly student insights:
  - Top positive strengths (e.g. `+ Aptitude Assessment Score`, `+ DSA Problem-Solving`).
  - Top negative hurdles (e.g. `- Active Backlogs`, `- Prior OA Clearance Track Record`).
  - Plain-English institutional explanation summary.

### 7. Constrained Actionable Counterfactual Engine
- Located in `backend/app/services/counterfactual/counterfactual_engine.py`.
- Enforces strict separation between **immutable** records (10th, 12th marks, engineering branch, past OA history) and **actionable** competencies (aptitude, reasoning, DSA, backlogs).
- Simulates realistic, bounded improvements (e.g. Aptitude 64 → 75, Active Backlogs 1 → 0) and computes projected probability lift without guaranteeing job offers.

---

## Technology Stack

- **Frontend**: React (Vite), Tailwind CSS, Framer Motion, Recharts, Lucide Icons, Axios.
- **Backend**: FastAPI, SQLAlchemy, PostgreSQL, Pydantic v2, Python-Multipart, Pandas, OpenPyXL.
- **Machine Learning**: Scikit-Learn (1.5.2), XGBoost (3.4.1), SHAP (0.52.0), Joblib.
- **Auth & Database**: Supabase Auth (JWT role verification: `STUDENT`, `TPC_COORDINATOR`, `MENTOR`, `ADMIN`).

---

## Setup & Running Locally

### Backend Configuration

1. In `backend/.env`:
```dotenv
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anonymous-key
SUPABASE_SERVICE_KEY=your-service-role-key
DATABASE_URL=postgresql://postgres:password@host:5432/postgres
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000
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

4. Train / refresh OA machine learning model:
```powershell
python -m app.ml.train_oa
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

## Testing

Run the automated backend test suite:
```powershell
cd backend
pytest tests/ -v
```

All 44 unit and integration tests validate:
- Eligibility rules, Opportunity Lockout, and immutable recommendation logic.
- Evidence verification workflow and auditable project complexity scoring.
- Skill assessment ingestion and automatic radar updates.
- Real OA dataset construction without temporal leakage.
- Logistic Regression baseline vs XGBoost evaluation with group-aware splitting.
- SHAP explainability and constrained counterfactual simulations.
- Student ownership isolation and role-based access control (RBAC).

Run frontend production build verification:
```powershell
cd frontend
npm run build
```

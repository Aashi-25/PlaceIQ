# Sentinel

**An Explainable Early-Warning System for Student Dropout Risk**

*Every student deserves to be seen before it's too late.*

---

## Overview

Sentinel is a decision-support platform that helps teachers and mentors identify students at risk of dropping out—before it happens—using data institutions already collect: attendance, academic performance, fee status, and behavioral records.

Instead of an opaque black-box score, Sentinel provides transparent, explainable reasons for every risk flag, closes the loop by enabling educators to log interventions, and tracks whether those interventions produce positive outcomes.

**Core Philosophy:** Detection without action changes nothing. Sentinel supports the complete operational loop: **Flag -> Understand -> Act -> Track Outcome**.

---

## The Problem

Risk signals for a struggling student are typically fragmented across disparate silos:
- Attendance records in one register
- Academic marks in a separate portal
- Fee dues managed in administrative finance systems

Because these data points are rarely connected early, intervention typically occurs only after a student has already disengaged or dropped out.

---

## The Solution

Sentinel unifies these signals into a single centralized platform, computes a real-time risk level per student, and explains the contributing factors so educators can confidently take timely, targeted action.

---

## How It Works

```text
┌─────────────────┐       ┌──────────────────┐       ┌───────────────────┐
│  Data Ingestion │ ────> │   Risk Scoring   │ ────> │  Explainability   │
│ CSV: attendance,│       │  Rule-based (v1) │       │ SHAP-based reasons│
│   marks, fees   │       │  ML (v2, planned)│       │     (planned)     │
└─────────────────┘       └──────────────────┘       └───────────────────┘
         │                         │                           │
         ▼                         ▼                           ▼
┌─────────────────┐       ┌──────────────────┐       ┌───────────────────┐
│    Dashboard    │ <──── │      Alerts      │ ────> │   Interventions   │
│ Risk-coded view │       │  Notify teachers │       │ Log & track action│
└─────────────────┘       └──────────────────┘       └───────────────────┘
```

1. **Ingest:** Teachers and administrators upload CSV datasets containing attendance percentages, academic marks, and fee payment status.
2. **Clean & Validate:** Pandas validates data structure, data types, and value bounds before committing records.
3. **Score Risk:** A transparent risk engine categorizes students into Low, Medium, or High risk tiers.
4. **Explain:** Each risk flag includes clear, interpretable contributing factors rather than an isolated metric.
5. **Act:** Educators review risk profiles on a live dashboard, receive automated notifications, and record targeted interventions.
6. **Track:** Longitudinal outcome monitoring evaluates intervention effectiveness over time.

---

## Tech Stack

| Layer | Technology | Rationale |
| :--- | :--- | :--- |
| **Backend** | FastAPI (Python) | High-performance asynchronous API, auto-generated OpenAPI documentation, native integration with data science libraries. |
| **Frontend** | React + Vite | Fast build cycles, responsive client-side routing, modern component-driven state architecture. |
| **Database & Auth** | Supabase (PostgreSQL) | Managed PostgreSQL with built-in authentication, Row Level Security (RLS), and real-time capabilities. |
| **Data Processing** | Pandas | High-throughput data ingestion, validation, and transformation pipeline. |
| **Machine Learning (Planned)** | Scikit-learn, XGBoost | Probabilistic risk modeling and classification beyond rule-based thresholds. |
| **Explainability (Planned)** | SHAP | Quantifiable feature attribution for explainable AI predictions. |
| **Styling & Motion** | Tailwind CSS + Framer Motion | Fluid, responsive design system with motion transitions and responsive layout support. |

---

## Features

- **Unified Risk Dashboard:** Dynamic, risk-stratified student roster with live filtering, search, and metric breakdowns.
- **CSV Ingestion Pipeline:** Automated parsing and validation feedback reporting accepted and rejected rows with error diagnostics.
- **Explainable Risk Engine:** Transparent scoring logic linking risk classifications directly to underlying behavioral and academic indicators.
- **Automated Alerts:** Event-driven notification triggers when student risk thresholds escalate.
- **Intervention Tracking:** Structured logging for mentor sessions, counseling meetings, and financial aid tracking.
- **Role-Based Access Control:** Distinct operational permissions for teachers, counselors, and administrative staff.

---

## Planned Enhancements

- Machine learning scoring models (Logistic Regression + XGBoost)
- SHAP-based feature importance explainability layer
- Automated SMS and email alert delivery
- Fairness-aware validation and bias audit reporting

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- Supabase project credentials

---

### 1. Clone the Repository

```bash
git clone https://github.com/CodePhoenix-org/Sentinel.git
cd Sentinel
```

---

### 2. Backend Setup

```bash
cd backend
python -m venv venv

# Windows:
venv\Scripts\activate

# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Configure your environment variables in `backend/.env`:
```env
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_anon_key
SECRET_KEY=your_jwt_secret_key
```

Run the backend development server:
```bash
uvicorn app.main:app --reload
```
- API Base URL: `http://localhost:8000`
- Interactive API Docs (Swagger UI): `http://localhost:8000/docs`

---

### 3. Frontend Setup

```bash
cd ../frontend
npm install
cp .env.example .env
```

Configure your environment variables in `frontend/.env`:
```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=your_supabase_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
```

Run the frontend development server:
```bash
npm run dev
```
- Web Application: `http://localhost:5173`

---

## Project Structure

```text
sentinel/
├── backend/
│   └── app/
│       ├── main.py              # FastAPI entry point
│       ├── db.py                # Database engine & connection
│       ├── auth.py              # Auth verification
│       ├── models/              # SQLAlchemy ORM models
│       ├── schemas/             # Pydantic schemas & validations
│       ├── routers/             # API route endpoints
│       └── services/            # Risk scoring & business logic
│
└── frontend/
    └── src/
        ├── pages/               # Route page components
        ├── components/          # Reusable UI & motion components
        ├── context/             # Auth & state management
        ├── api/                 # Axios HTTP client
        └── routes/              # Route protection & layouts
```

---

## Validation Approach

To maintain strict data privacy standards without using proprietary student records during benchmarking, Sentinel's risk pipeline is evaluated using the [UCI "Predict Students' Dropout and Academic Success"](https://archive.ics.uci.edu/dataset/697) benchmark dataset (4,424 anonymized student records with verified outcomes).

Sentinel is designed for modular deployment: institutions retain full ownership of their data, and scoring models operate locally on datasets uploaded directly by each institution.

---

## Data & Privacy

- **Data Ownership:** No institutional student data is centrally stored or shared across tenants.
- **Bias Prevention:** Demographic and department fields are treated as metadata and excluded from core risk scoring logic to prevent cohort bias.
- **Compliance:** Built following data minimization principles aligned with the Digital Personal Data Protection (DPDP) Act.

---

*Sentinel — Built to support timely interventions and preserve student futures.*

# Project-Hive — Architecture

## 1. Document status
- **Verified** items are directly evidenced from the current repository state on `main`.
- **Proposed — pending approval** items describe planned enhancements (E1–E3) and are **not implemented**.

## 2. Verified current architecture

### 2.1 High-level system view
Project-Hive is a web application consisting of:
- **React SPA frontend** served separately (Vercel per repo homepage) and also buildable from `/frontend`.
- **Django backend** (`/backend`) exposing REST-style endpoints (DRF) with JWT authentication.
- **ML-based recommendation** using a TF‑IDF similarity model persisted as `project_suggestion_model.pkl` and dataset `project_dataset.csv`.
- **AI content generation** using Google Gemini (`google.generativeai`) for project detail generation.

### 2.2 Technology stack (verified)
Frontend (verified by repo contents):
- React (CRA-style): `frontend/package.json`, `src/App.js`, `public/index.html`

Backend (verified):
- Django 5.2 settings header indicates Django project
- Django REST Framework: `rest_framework` in `INSTALLED_APPS`
- SimpleJWT: `rest_framework_simplejwt` usage in settings + custom token view
- CORS headers: `corsheaders` in apps + middleware
- Email backend: console backend configured
- Database: SQLite configured in settings

AI/ML (verified):
- `google.generativeai` client configured with `GEMINI_API_KEY`
- `joblib` loads `project_suggestion_model.pkl`
- `pandas` loads `project_dataset.csv`

Deployment (verified artifact):
- `render.yaml` exists

### 2.3 Current backend components (verified)
Key modules:
- Routing: `backend/core/urls.py`
- Endpoints/logic: `backend/core/views.py`
- Data model: `backend/core/models.py` (contains `Project` model)
- Serialization: `backend/core/serializers.py`

### 2.4 Verified API surface (current)
From `backend/core/urls.py`:
- `POST /signup/` — user signup
- `POST /login/` — JWT token obtain
- `POST /suggest/` — top 5 project suggestions (JWT required)
- `POST /generate-project-details/` — Gemini-generated details (currently `csrf_exempt`)
- `POST /reset_password/` — placeholder reset that sends a dummy message
- `GET /project/<int:pk>/` — get a `Project` by primary key
- `GET /get-csrf-token/` — returns CSRF token
- Catch-all SPA route serves frontend `index.html` via `FrontendAppView`

### 2.5 Data stores & assets (verified)
- SQLite DB (default)
- Recommendation artifacts:
  - `backend/project_suggestion_model.pkl`
  - `backend/project_dataset.csv`

### 2.6 Security posture (verified)
- Authentication:
  - JWT via SimpleJWT for DRF endpoints (default authentication classes set)
- CSRF:
  - CSRF middleware present **twice** in `MIDDLEWARE` (duplication)
  - `generate_project_details` endpoint is decorated `@csrf_exempt`
- CORS:
  - `CORS_ALLOWED_ORIGINS` includes only `http://localhost:3000` (deploy origins not included)
- Secrets:
  - `SECRET_KEY` is hardcoded in settings (risk)

## 3. Architecture gaps & risks (evidence-based)

### 3.1 Functional gaps
- **No persistence for generated project details**: `generate_project_details` returns `id: 1` and does not store results.
- **Password reset is not functional**: endpoint is explicitly “Dummy response”.

### 3.2 Performance & reliability risks
- `/suggest/` loads model and dataset on **every** request (`joblib.load` + `pd.read_csv` inside request handler).
- Gemini errors are returned as raw `str(e)` in JSON response.

### 3.3 Security/configuration risks
- Hardcoded `SECRET_KEY`.
- CSRF duplication and mixed `csrf_exempt` usage.
- CORS allowlist not aligned with deployed frontend.

## 4. Proposed target architecture (E1–E3) — pending approval

### 4.1 Proposed changes overview
- **E1**: Persist generated project plans, add user-scoped history (“My Projects”).
- **E2**: Implement tokenized password reset with request + confirm endpoints and email delivery.
- **E3**: Cache recommendation model/dataset and harden AI generation; align CORS/CSRF for production.

### 4.2 Proposed component diagram (Mermaid)
```mermaid
flowchart LR
  subgraph Client
    A[Browser]
    B[React SPA]
  end

  subgraph Backend[Django + DRF]
    API[REST Endpoints]
    AUTH[JWT Auth (SimpleJWT)]
    REC[Recommendation Service\n(TF-IDF + cosine sim)]
    GEN[AI Generation Service\n(Gemini client)]
    PRJ[(Project Persistence\nSQLite/dev, managed DB/prod)]
  end

  subgraph External
    GEM[Google Gemini API]
    SMTP[Email Provider/SMTP]
  end

  A --> B
  B -->|HTTPS JSON + JWT| API
  API --> AUTH
  API --> REC
  API --> GEN
  API --> PRJ
  REC -->|loads once + caches| REC
  GEN --> GEM
  API -->|password reset email| SMTP
```

### 4.3 Proposed data flows (high level)
- Suggestion:
  1) SPA sends `/suggest/` with JWT and user inputs
  2) Backend uses cached TF-IDF model + dataset vectors
  3) Returns ranked suggestions

- Generate details + persist (E1):
  1) SPA sends `/generate-project-details/`
  2) Backend calls Gemini
  3) Backend persists generated text as a record owned by the user
  4) Response includes real `project_id`

- Password reset (E2):
  1) SPA calls `/auth/password-reset/request`
  2) Backend generates token + uid and emails link
  3) SPA submits `/auth/password-reset/confirm` with uid/token/new password

## 5. Integration points

### 5.1 Gemini (verified)
- Client: `google.generativeai`
- Model referenced: `gemini-2.0-flash` in `generate_project_details` prompt flow
- Secret: `GEMINI_API_KEY` in settings

### 5.2 Email (verified / proposed)
- Verified: console email backend (dev)
- Proposed: real email provider in production (pending decision)

## 6. Operational considerations

### 6.1 Observability (proposed)
- Add request timing logs for `/suggest/` and `/generate-project-details/`.
- Track Gemini errors without leaking raw exceptions to clients.

### 6.2 Security hardening (proposed)
- Move `SECRET_KEY` and other secrets to environment variables.
- Remove duplicated CSRF middleware.
- Align CORS allowed origins with actual deployed frontend domains.
- Rate-limit AI generation endpoints.

## 7. Assumptions & open questions

### Assumptions
- SPA uses JWT Authorization header for protected API calls.
- Persisted project history is only available to authenticated users.

### Open questions
- Should unauthorized access to another user’s project return **404** (hide existence) or **403**?
- What production DB is used (SQLite vs managed DB) on Render?
- Which email provider will be used in production?
- Does frontend rely on CSRF cookies anywhere, or purely JWT?

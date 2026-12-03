# Project-Hive — High-Level Design (HLD)

## 1. Purpose
Define the high-level system design for Project-Hive, grounded in the current repository and the approved-by-process **(Proposed — pending approval)** enhancements:
1) **E1** Persist generated plans + My Projects/history
2) **E2** Tokenized password reset
3) **E3** Performance & reliability improvements

## 2. Goals
- Provide a clear blueprint for implementing E1–E3 without disrupting existing functionality.
- Maintain secure, user-scoped data access.
- Improve system responsiveness (suggestions) and robustness (AI generation).

## 3. Constraints (verified)
- Backend is Django + DRF with SimpleJWT, SQLite default.
- Current endpoints are not namespaced under `/api/` (e.g., `/signup/`, `/suggest/`).
- Frontend is React (in `frontend/`).
- Gemini integration exists via `google.generativeai`.
- Password reset endpoint currently is a placeholder.

## 4. Users & primary journeys

### 4.1 Authenticated user — get suggestions (existing)
1) User logs in → receives JWT
2) User enters skills/interests/difficulty
3) SPA calls `POST /suggest/` with JWT
4) Backend returns top 5 suggestions

### 4.2 Authenticated user — generate details (existing) + persist (E1 proposed)
1) User selects a suggested title
2) SPA calls `POST /generate-project-details/` with title + skills
3) Backend calls Gemini
4) **Proposed — pending approval**: backend persists generated output and returns real `project_id`
5) SPA displays generated details and link to saved project

### 4.3 Authenticated user — view history (E1 proposed)
1) User navigates to “My Projects”
2) SPA calls `GET /projects/`
3) Backend returns paginated list of user-owned projects
4) User opens one item → `GET /projects/<id>/`

### 4.4 Forgot password (E2 proposed)
1) User opens “Forgot password”
2) SPA calls `POST /auth/password-reset/request` with email
3) Backend emails reset link containing token+uid
4) User clicks link → SPA reset page
5) SPA calls `POST /auth/password-reset/confirm` with uid+token+new password

## 5. System boundaries & major components

### 5.1 Frontend (React)
- Screens (verified components):
  - `Login.jsx`, `Signup.jsx`, `Skills.jsx`, `Suggestions.jsx`, `ProjectDetails.jsx`, `ForgotPassword.jsx`
- Routing (verified): `frontend/src/App.js` + `PrivateRoute.jsx`
- API base URL config: `frontend/src/config.js`

### 5.2 Backend (Django + DRF)
- Auth:
  - Signup view + custom JWT token view
- Recommendation:
  - TF‑IDF similarity over CSV dataset
- Generation:
  - Gemini call to produce project details
- Project model:
  - `Project` exists (currently only retrieved via `/project/<pk>/`)

### 5.3 External systems
- Gemini API (Google)
- Email provider (console backend in dev; production provider TBD)

## 6. Proposed API design (pending approval)

### 6.1 E1: Projects persistence APIs
- `GET /projects/` (JWT required)
  - Query: `page`, `page_size` (or DRF defaults)
  - Response: list of project summaries (id, title, created_at)
- `POST /projects/` (JWT required)
  - Body: either structured project fields or `{title, input_skills, generated_text}`
- `GET /projects/<id>/` (JWT required, owner-only)
- Optional: `PATCH /projects/<id>/`, `DELETE /projects/<id>/`

### 6.2 Update existing generation endpoint
- `POST /generate-project-details/`
  - Proposed response additions:
    - `project_id` (real)
    - `saved: true|false`

### 6.3 E2: Password reset APIs
- `POST /auth/password-reset/request`
  - Always returns 200 generic response
- `POST /auth/password-reset/confirm`
  - Validates uid+token; sets new password

## 7. Data flows

### 7.1 Suggestion flow (existing, optimized in E3)
- Inputs: skills[], interests[], difficulty
- Backend:
  - Build combined text
  - Vectorize with TF‑IDF
  - Compute cosine similarity
  - Return top N

**E3 proposed**: cache TF‑IDF model + dataset vectors in memory to avoid per-request load.

### 7.2 Generation + persistence flow (E1)
- SPA → `POST /generate-project-details/`
- Backend → Gemini → generated text
- Backend → DB create owned project record
- Backend → return `project_id` + generated text

## 8. Key sequence diagrams

### 8.1 Generate details + persist (E1)
```mermaid
sequenceDiagram
  participant U as User
  participant FE as React SPA
  participant BE as Django API
  participant AI as Gemini API
  participant DB as DB

  U->>FE: Select suggested project
  FE->>BE: POST /generate-project-details/ (JWT, title, skills[])
  BE->>AI: generate_content(prompt)
  AI-->>BE: generated_text
  BE->>DB: INSERT Project(user_id, title, input_skills, generated_text)
  DB-->>BE: project_id
  BE-->>FE: 200 {project_id, title, description/generated_text}
  FE-->>U: Show details + link to saved project
```

### 8.2 Password reset (E2)
```mermaid
sequenceDiagram
  participant U as User
  participant FE as React SPA
  participant BE as Django API
  participant EM as Email Provider

  U->>FE: Forgot password
  FE->>BE: POST /auth/password-reset/request {email}
  BE-->>FE: 200 generic message
  BE->>EM: Send reset link (uid+token)
  EM-->>U: Email delivered
  U->>FE: Open reset link
  FE->>BE: POST /auth/password-reset/confirm {uid, token, new_password}
  BE-->>FE: 200 success / 400 invalid
```

## 9. Security design

### 9.1 Authentication & authorization
- JWT via SimpleJWT for protected endpoints.
- **E1**: enforce ownership at query level (filter by user) + object permission for detail endpoints.

### 9.2 CSRF/CORS
- Verified: CORS allowlist currently only localhost; CSRF middleware duplicated.
- **E3 proposed**:
  - Align CORS allowed origins with deployed frontend.
  - For JWT Authorization header usage, avoid unnecessary CSRF coupling; remove duplicate middleware.

### 9.3 Data protection
- Do not return raw exception strings to clients (E3).
- Rate-limit AI generation to reduce abuse and cost (E3).

## 10. Dependencies
- Backend: Django/DRF/SimpleJWT/corsheaders (already present)
- AI: Google Gemini API key
- Email provider: TBD for production
- Optional caching backend (Redis) is **not required** for initial E3; in-process caching provides immediate benefit.

## 11. Risks
- Data model mismatch: existing `Project` model fields may not map 1:1 to Gemini output.
- Breaking changes: changing generation response contract could affect frontend.
- Deployment config: CORS misalignment can break deployed UI.

## 12. Acceptance criteria (summary)
- **E1**: generated projects persist, return unique IDs, and are visible in My Projects; cross-user access prevented.
- **E2**: password reset request/confirm works end-to-end with secure token validation.
- **E3**: suggestion endpoint avoids per-request model/dataset reload; AI errors are safe and consistent; CORS/CSRF settings align with production.

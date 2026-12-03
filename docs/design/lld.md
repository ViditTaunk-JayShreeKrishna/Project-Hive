# Project-Hive — Low-Level Design (LLD)

## 1. Status & scope
- **Verified**: current code paths, modules, and behaviors are explicitly marked and referenced.
- **Proposed — pending approval**: E1–E3 designs. These are not implemented yet.

## 2. Verified code map (current)

### 2.1 Backend modules
- `backend/core/views.py`
  - `SignupAPIView`
  - `CustomTokenView`
  - `SuggestionAPIView`
  - `generate_project_details` (function view, `@csrf_exempt`)
  - `ResetPasswordView` (dummy)
  - `ProjectDetailView`
  - `csrf_token_view`
- `backend/core/urls.py`
  - Wires endpoints: `/signup/`, `/login/`, `/suggest/`, `/generate-project-details/`, `/reset_password/`, `/project/<pk>/`, `/get-csrf-token/`
  - SPA catch-all routing
- `backend/core/models.py`
  - `Project` model exists (fields to be checked during implementation for mapping)
- `backend/core/serializers.py`
  - `ProjectSerializer` exists
- `backend/projecthive/settings.py`
  - SimpleJWT auth configured
  - CORS configured (localhost only)
  - CSRF middleware duplication (present twice)
  - Hardcoded `SECRET_KEY` (risk)

### 2.2 Frontend modules (verified)
- `frontend/src/App.js` routing
- `frontend/src/components/*` includes:
  - `Skills.jsx` (collects skills/interests/difficulty)
  - `Suggestions.jsx` (renders suggested projects)
  - `ProjectDetails.jsx` (renders generated details)
  - `ForgotPassword.jsx` (forgot password UI exists; backend flow currently dummy)
  - `Login.jsx`, `Signup.jsx`
- `frontend/src/config.js` defines API base URL

## 3. Proposed backend design (E1–E3)

## 3.1 E1 — Persistence + My Projects/history

### 3.1.1 Data model (Proposed — pending approval)
**Goal**: Store generated project details and allow user-scoped listing/retrieval.

#### Proposed change A: extend existing `Project` model
- Add ownership:
  - `user: ForeignKey(User)`
- Add generation storage:
  - `generated_text: TextField` (store Gemini output as-is)
  - `input_skills: JSONField` (or text JSON)
  - `source: CharField` (e.g., `gemini`)
  - `created_at`, `updated_at`

**Rationale**: current generator returns one blob (`response.text`). Storing raw text is the least risky.

**Open decision**: existing `Project` fields may already include some of these; implementation must reconcile.

### 3.1.2 Serializers (Proposed)
- `ProjectListSerializer`
  - fields: `id`, `title`, `created_at`
- `ProjectDetailSerializer`
  - fields: `id`, `title`, `generated_text`, `input_skills`, `created_at`, `updated_at`
- `ProjectCreateSerializer`
  - validates title and generated_text length caps
  - sets `user` from `request.user`

### 3.1.3 Views & permissions (Proposed)
- `ProjectsListCreateAPIView`
  - `permission_classes = [IsAuthenticated]`
  - `get_queryset`: `Project.objects.filter(user=request.user).order_by('-created_at')`
  - `post`: create project owned by user
- `ProjectRetrieveAPIView`
  - `permission_classes = [IsAuthenticated]`
  - queryset filtered by user; if not found → 404

**Ownership rule**: enforce in queryset rather than only object permission to prevent enumeration.

### 3.1.4 Update AI generation view (Proposed)
- Keep endpoint path: `POST /generate-project-details/`
- After Gemini call success:
  - persist `Project(user=request.user, title=title, input_skills=skills, generated_text=response.text)`
  - return `{project_id: <db id>, title, description: response.text}`

**Open decision**: allow anonymous generation? If yes, persist only when authenticated.

### 3.1.5 Validation & error handling
- Validate request JSON:
  - `title`: required, min len 1, max len (e.g., 120)
  - `skills`: list of strings, 1..N (cap e.g., 30)
- Return 400 with structured errors.

---

## 3.2 E2 — Tokenized password reset

### 3.2.1 Endpoints (Proposed)
- `POST /auth/password-reset/request`
  - body: `{email}`
  - response: always 200 `{message: "If the email exists, a reset link has been sent."}`
- `POST /auth/password-reset/confirm`
  - body: `{uid, token, new_password, confirm_password}`

### 3.2.2 Token mechanism (Proposed)
- Use Django `PasswordResetTokenGenerator` + `urlsafe_base64_encode(user.pk)`.

### 3.2.3 Email composition
- Link template (frontend):
  - `${FRONTEND_BASE_URL}/reset-password?uid=<uid>&token=<token>`

### 3.2.4 Validation rules
- Request:
  - validate email format
- Confirm:
  - verify uid decodes to valid user
  - verify token
  - verify password policy + match confirm_password

### 3.2.5 Security
- Do not reveal whether user exists.
- Add throttling for request endpoint and confirm endpoint (rate limits TBD).

---

## 3.3 E3 — Performance, reliability, and security alignment

### 3.3.1 Recommendation caching (Proposed)
**Current (verified)**: `SuggestionAPIView.post` does `joblib.load` and `pd.read_csv` per request.

**Proposed**:
- Create a small module-level cache provider:
  - `get_recommender()` returns singleton with:
    - `tfidf`, `model` from `project_suggestion_model.pkl`
    - `dataset_df` from `project_dataset.csv`
    - optionally `dataset_vectors` precomputed
- In `SuggestionAPIView.post`, call `get_recommender()` and reuse assets.

### 3.3.2 AI endpoint hardening (Proposed)
- Consistent error envelope:
  - `{error: {code, message, request_id}}`
- Avoid leaking raw exception messages.
- Add input validation (see E1 section).
- Add throttling (DRF throttling classes) for `/generate-project-details/`.

### 3.3.3 CORS/CSRF cleanup (Proposed)
- Remove duplicated CSRF middleware entry.
- Align `CORS_ALLOWED_ORIGINS` with deployed frontend origin(s) (Vercel URL etc.).
- Decide whether `/get-csrf-token/` is still needed for JWT-only flows.

## 4. Proposed frontend design touchpoints (E1–E3)

### 4.1 E1 UI additions (Proposed)
- Add `MyProjects.jsx`:
  - calls `GET /projects/` with Authorization header
  - list states: loading, empty, error
- Update `ProjectDetails.jsx`:
  - show “Saved” state and link to `/projects/<id>` after generation

### 4.2 E2 UI completion (Proposed)
- `ForgotPassword.jsx` currently exists (verified). Update behavior to call new request endpoint.
- Add `ResetPassword.jsx` route for token confirm.

### 4.3 E3 UI changes (Proposed)
- Better error messaging for AI failures.
- Optional: client-side throttling/debounce for generation button.

## 5. Testing plan (LLD-level)

### 5.1 Backend tests (Proposed to implement)
- E1:
  - create/list/retrieve projects; ownership isolation
- E2:
  - request returns 200 for both existent/non-existent emails
  - confirm resets password for valid uid/token
- E3:
  - caching: `joblib.load` mocked and asserted called once
  - AI error: mocked Gemini client error returns safe message

### 5.2 Frontend tests (Proposed)
- Component tests for:
  - My Projects list rendering
  - Reset password flow form validation

## 6. Requirement traceability

| Enhancement | Requirement | Proposed modules |
|---|---|---|
| E1 | Persist generated plans + unique IDs + history | backend/core/models.py, serializers.py, views.py, urls.py; frontend new MyProjects component |
| E2 | Tokenized password reset | backend/core/views.py, urls.py, settings.py; frontend ForgotPassword + ResetPassword |
| E3 | Cache recommender + harden AI + align CORS/CSRF | backend/core/views.py, (new recommender module), settings.py |

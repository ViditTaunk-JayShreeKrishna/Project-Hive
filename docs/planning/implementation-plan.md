# Project-Hive — Implementation Plan (E1–E3)

**Document Purpose**: This document sets out a practical implementation plan for the three enhancements (E1–E3), which remain Pending Approval, using the current-run Business Analysis (BA) findings from Requirement_Analyst as the source of truth.
**Important**: This is a planning document only. No code, configuration, migration, or dependency changes are performed. All GitHub work is performed exclusively by Design_Architecture.

---

## 0. Scope, Status, and Constraints

### 0.1 Enhancements in scope (preserve BA order)
- **E1 (P1)**: **Persist** generated project plans, return unique IDs, provide **My Projects/History**, and enforce **ownership/access controls**.
- **E2 (P1)**: Implement **end-to-end token-based password reset**.
- **E3 (P2)**: Improve performance and reliability.
  - **Eliminate per-request reloading** of the recommendation model and dataset.
  - Protect the AI-generation endpoint (safe errors, input validation, abuse prevention, etc.).
  - Align **CORS/CSRF** settings for production, based on verified findings.

### 0.2 Approval status
- **All enhancements are “Pending Approval”**  
  - The BA provided recommendations, but no evidence was provided that they were recorded as **Approved**.

### 0.3 Verified facts (from BA run; do not invent)
Backend:
- Uses Django + DRF + SimpleJWT + corsheaders.
- SQLite database is configured.
- Gemini integration: `google.generativeai`.
- Recommendation pipeline: `joblib` loads `project_suggestion_model.pkl` + `pandas` loads `project_dataset.csv` + TF-IDF cosine similarity.
- Password reset is a **dummy placeholder**.
- There are effectively no automated tests.

Verified file paths (backend):
- `backend/projecthive/settings.py`
- `backend/core/views.py`
- `backend/core/urls.py`
- `backend/core/models.py`
- `backend/core/serializers.py`
- `backend/core/tests.py`
- `backend/project_dataset.csv`
- `backend/project_suggestion_model.pkl`
- `backend/train_model.py`
- `render.yaml`
- `README.md`

Frontend:
- The README mentions React + Tailwind (the frontend code structure was **not verified** during this run).
- SPA catch-all serving is present: `FrontendAppView` serves `index.html`.

### 0.4 Non-goals (explicit)
- **Do not perform** application code, test, migration, or configuration changes (this phase is documentation/planning only).
- **Do not perform** GitHub branch/file/commit/PR operations (Design_Architecture performs these exclusively).
- Do not use Jira or Confluence.

---

## 1. Current State Summary (Evidence-based)

### 1.1 Existing APIs (verified)
- Auth:
  - `POST /signup/` → user registration.
  - `POST /login/` → issues JWT access/refresh tokens.
- Suggestions:
  - `POST /suggest/` (auth required) → returns five recommendations.
    - Issue: the model and CSV are loaded on every request.
- AI generation:
  - `POST /generate-project-details/` (CSRF exempt) → generates a description using Gemini, always returns the fixed **id=1**, and does not persist the result.
- Password reset:
  - `POST /reset_password/` → sends only “reset link” text through the console email backend (no actual token or password change).
- Project read:
  - `GET /project/<int:pk>/` → retrieves a single Project model record.
- CSRF helper:
  - `GET /get-csrf-token/`

### 1.2 Key risks/issues (verified)
- `SECRET_KEY` is hardcoded (security risk).
- Duplicate CSRF middleware and use of `csrf_exempt` on some endpoints result in an inconsistent security posture.
- Password reset is incomplete (inconsistent with the feature claim in the README).
- The recommendation model/dataset is loaded on every request (performance bottleneck).
- Lack of tests.

---

## 2. Implementation Approach (High-level)

### Guiding principles
- Build the plan using **verified facts only**.
- During design/implementation, prioritize ownership controls: isolate each user’s data.
- Expand APIs **incrementally**: retain existing endpoints while adding new endpoints or extending existing responses, with compatibility in mind.
- For production settings (CORS/CSRF/email provider), state only that alignment is required based on evidence in the current repository; leave specific values as **Open Decisions**.

### Cross-cutting prerequisites (all enhancements)
- (P0) **Frontend code structure, routing, and state-management approach must be verified**.
  - The frontend folder was not inspected in detail during the BA run, so paths/component files cannot be labelled as “Verified”.
- (P0) Verify the environment variables available in the deployment environment and the secrets-management approach.
- (P0) Verify the API prefix policy.
  - The current catch-all route uses `(?!api/)`, while the actual endpoints appear to use paths such as `/signup/`. A decision is needed on whether to establish an API namespace.

---

## 3. Enhancement E1 (P1) — Persist Generated Project Plans + My Projects/History

### 3.1 Scope (Pending Approval)
- Persist generated project details/plans in the database and provide a user-specific “My Projects/History” view.
- Generate a unique ID and include it in the response.
- Provide ownership-based access control so that only the owner can view, update, or delete a project.

### 3.2 Problem & business value (from BA)
- **Problem (evidence)**: `generate_project_details` always returns the fixed `id: 1` without saving the result.
  - `backend/core/views.py`
- **Value**: Improves the user experience for returning to, reviewing, and sharing projects; increases retention; and creates a foundation for future feature expansion.

### 3.3 Affected components (verified paths only)
Backend:
- Models: `backend/core/models.py`
- Serializers: `backend/core/serializers.py`
- Views: `backend/core/views.py`
- URLs: `backend/core/urls.py`
- Settings/REST auth: `backend/projecthive/settings.py`
- Tests: `backend/core/tests.py`

Frontend:
- **Unverified** (confirm before finalizing file paths).

### 3.4 Proposed data model changes (Pending Approval)
> **Verified**: The `Project` model exists, but no current create/list flow or use of ownership fields was identified.

#### Option A (likely): Reuse/extend existing `Project` model
- Add ownership field:
  - `user = ForeignKey(User, on_delete=CASCADE, related_name="projects")`
- Add generation metadata fields (minimal):
  - `source = CharField(...)` (e.g., `"gemini"`)
  - `prompt_version = CharField(...)` (optional)
  - `input_skills = JSONField` (or TextField storing JSON)
  - `generated_text = TextField` (or map to existing fields if structured)
  - timestamps (if not present): `created_at`, `updated_at`

**Open Decision**: The existing `Project` model may contain multiple separate fields (description, tech stack, etc.), so a decision is needed on where to store Gemini’s single `response.text` output.

#### Option B: Create new model (e.g., `GeneratedProjectPlan`)
- Advantage: Can store generated results as-is without disrupting the existing `Project` model.
- Disadvantage: Separating the data into two models may complicate the UI and retrieval flow.

**Assumption**: Option A (extending the existing Project model) may carry the lowest risk, but the decision must be made after inspecting the actual field structure.

### 3.5 API changes (Pending Approval)
#### New endpoints (recommended)
- `GET /projects/`  
  - Auth required (JWT)
  - Returns list of projects owned by current user (paginate)
- `POST /projects/`  
  - Auth required
  - Create a saved project entry (manual save or save generated output)
- `GET /projects/<id>/`  
  - Auth required; ownership enforced
- Optional:
  - `DELETE /projects/<id>/`
  - `PATCH /projects/<id>/` (rename/title update, notes)

#### Update existing AI generation endpoint
- `POST /generate-project-details/`
  - Change response to include actual persisted `project_id`
  - Optionally, add query/body flag: `save=true` (default true?)  
     - **Open Decision**: Automatic saving versus saving only when explicitly selected by the user.

**Compatibility note**: Since the current response always returns `id: 1`, the frontend/client may not be relying on it meaningfully. To avoid a breaking change, consider adding `project_id` while retaining `id` as a deprecated field.

### 3.6 Security & access control
- Ensure JWT auth required on list/retrieve/update/delete
- Ownership check: object-level permission
  - Only owner can access `/projects/<id>/`
- Avoid leaking project existence across users:
  - Prefer returning `404` when not owner (vs 403) to reduce enumeration (decision needed)

### 3.7 Ordered development tasks

#### Backend tasks
1. **Model review**
   - Inspect existing `Project` model fields in `backend/core/models.py`
   - Decide Option A vs B (Open Decision closure)
2. **DB migration design** (plan only)
   - Add user FK + required fields
   - Add indices on `(user_id, created_at)` for listing performance
3. **Serializers**
   - Create serializer for list/detail/create
   - Ensure read-only fields for `user`, timestamps
4. **Views**
   - Add `ProjectsListCreateAPIView`
   - Add `ProjectRetrieveAPIView` with ownership enforcement
   - (Optional) update/delete endpoints
5. **AI generation integration update**
   - In `generate_project_details`, after successful Gemini response, create persisted record
   - Return `project_id` + generated content
   - Handle failure modes (see E3 for hardened error handling)
6. **URLs**
   - Register new routes in `backend/core/urls.py`
7. **Permissions**
   - Use DRF permission classes + custom object-level permission as needed

#### Frontend tasks (paths pending verification)
1. Add “My Projects” page/route
2. Implement projects list view with pagination
3. Implement project detail page (read generated text and/or structured fields)
4. Integrate generation flow to save and link to detail page
5. Handle empty states and loading/error UI

#### Testing tasks
1. API tests for:
   - create project
   - list projects returns only owned
   - retrieve other user’s project denied/hidden
2. AI generation test:
   - mock Gemini call; verify DB record created and response includes real ID
3. Regression tests for existing endpoints (`/project/<pk>/` if it remains)

#### Documentation tasks
- Update `README.md` API section with `/projects` endpoints and response examples
- Add “Data privacy/ownership” note

### 3.8 Dependencies & prerequisites
- JWT auth already present via SimpleJWT (verified)
- DB migration mechanism (Django migrations) required
- Frontend routing framework (React Router?) needs verification

### 3.9 Milestones & deliverables
- **M1 (Backend persistence)**:
  - Models/migrations designed
  - `/projects` APIs implemented (in code phase)
  - `generate-project-details` returns real ID and persists
- **M2 (Frontend history UI)**:
  - “My Projects” list + detail navigation
- **M3 (QA + docs)**:
  - Automated tests for ownership and persistence
  - README updates

### 3.10 Risks & mitigations
- **Risk**: Existing `Project` model is structured; mapping Gemini blob text may not fit.
  - Mitigation: store raw generated text in dedicated field; later parse into structured fields.
- **Risk**: Ownership enforcement mistakes → data leakage.
  - Mitigation: object permission tests; default deny; ensure queryset filtered by user.
- **Risk**: Breaking API consumers.
  - Mitigation: additive response changes; deprecate old `id` semantics carefully.

### 3.11 Validation steps & acceptance criteria (testable)
- AC-E1-1: Auth user generates details → response contains non-constant `project_id` and DB row exists with `user_id`
- AC-E1-2: `GET /projects/` returns only current user’s projects
- AC-E1-3: Accessing another user’s project by ID returns 404/403 as decided
- AC-E1-4: Records contain original inputs (title/skills) and timestamps
- AC-E1-5: README/API docs updated

### 3.12 Missing information / open decisions
- E1-OD1: Which model: extend `Project` vs new `GeneratedProjectPlan`
- E1-OD2: Save behavior: auto-save on generation vs explicit user action
- E1-OD3: Permission response strategy: 403 vs 404 for non-owners
- E1-OD4: Pagination style (limit/offset vs page) and default page size

---

## 4. Enhancement E2 (P1) — Real Tokenized Password Reset (End-to-End)

### 4.1 Scope (Pending Approval)
- Replace or extend the dummy password-reset endpoint to provide the following:
  - Reset request (email submission).
  - Token generation (with expiration and single-use behavior).
  - Send a reset link by email.
  - Set a new password through a confirmation endpoint.

### 4.2 Problem & business value (from BA)
- **Problem (evidence)**: `ResetPasswordView` sends only a dummy message and cannot actually change the password.
  - `backend/core/views.py`
- **Value**: An essential operational feature that reduces user-support costs and improves reliability and security.

### 4.3 Affected components (verified paths)
Backend:
- `backend/core/views.py`
- `backend/core/urls.py`
- `backend/projecthive/settings.py` (email backend / domain settings)
- `backend/core/tests.py`

Frontend:
- **Unverified** (a reset UI is required).

### 4.4 Proposed API design (Pending Approval)

#### Recommended endpoints
- `POST /auth/password-reset/request`
  - Body: `{ "email": "user@example.com" }`
  - Response: always `200` with a generic message (to prevent user enumeration).
- `POST /auth/password-reset/confirm`
  - Body: `{ "uid": "...", "token": "...", "new_password": "...", "confirm_password": "..." }`
  - Response: 200 success or 400 invalid/expired

**Compatibility**: A decision is needed on whether to retain or deprecate the existing `POST /reset_password/` endpoint.

### 4.5 Token strategy (Pending Approval; decision required)
**Option A (recommended)**: Django’s built-in `PasswordResetTokenGenerator` + `uidb64`.
- Advantages: Established standard; straightforward to implement.
- Disadvantages: Requires email templates and reset-link construction.

**Option B**: Custom signed token (e.g., Django signing).
- Advantages: Allows payload customization.
- Disadvantages: Increases security-design responsibility.

### 4.6 Email delivery (verified vs open)
- Verified: The current `EMAIL_BACKEND` is the console backend (`backend/projecthive/settings.py`).
- Open decision: Select a production SMTP/email provider and configure its environment variables.

### 4.7 Security considerations
- Request endpoint: prevent account enumeration (always return 200).
- Rate limiting / throttling:
  - Decide whether to use DRF throttling (which may be possible without adding dependencies).
- Token lifetime:
  - Django’s default tokens include invalidation behavior when the password changes.
  - The token-expiration policy requires a separate decision.
- After a reset:
  - The current system does not separately manage invalidation of existing JWTs, so this is an **Open Decision**.

### 4.8 Ordered development tasks

#### Backend tasks
1. Define reset request view:
   - Validate email format
   - If user exists, generate uid+token and send email
   - Always return generic response
2. Define reset confirm view:
   - Validate token + uid
   - Validate password policy (min length etc.)
   - Set user password
3. URL wiring in `backend/core/urls.py`
4. Settings updates plan:
   - Add FRONTEND_BASE_URL / RESET_PASSWORD_URL template variables (open)
   - Configure email backend for non-dev (open)
5. Replace/deprecate old `ResetPasswordView`:
   - Keep endpoint for backward compatibility, internally call new flow, or respond with deprecation notice (decision)

#### Frontend tasks (paths pending verification)
1. “Forgot password” form → calls reset request endpoint
2. Reset password page:
   - Reads `uid` and `token` from URL query params
   - Collects new password and submits confirm endpoint
3. UX: show success and route to login

#### Testing tasks
1. Reset request:
   - For existing email, verify email sent (Django test mail outbox)
   - For non-existing email, still 200 and no user leak
2. Reset confirm:
   - Valid token resets password; login succeeds with new password
   - Invalid/expired token returns 400
3. Throttle tests (if enabled)

#### Documentation tasks
- README: password reset endpoints + flow diagram
- Dev setup: how to test with console email backend vs production provider

### 4.9 Dependencies & prerequisites
- Django auth system (built-in) available
- Email provider decision needed for production
- Frontend domain/URL composition needed for clickable reset links

### 4.10 Milestones & deliverables
- **M1 (Backend reset flow)**: request + confirm endpoints, tokens, email templates
- **M2 (Frontend reset UI)**: forgot/reset pages
- **M3 (QA + docs)**: automated tests + README updates

### 4.11 Risks & mitigations
- **Risk**: User enumeration via differing responses/timing
  - Mitigation: constant response; avoid revealing existence; consider timing equalization
- **Risk**: Email deliverability issues in production
  - Mitigation: provider selection + bounce/monitoring plan (doc)
- **Risk**: Token replay
  - Mitigation: rely on Django token semantics; ensure single-use characteristics via password change invalidation

### 4.12 Acceptance criteria (testable)
- AC-E2-1: Reset request always returns 200 generic message regardless of email existence
- AC-E2-2: Existing user triggers one email containing reset link with uid+token
- AC-E2-3: Confirm with valid token sets new password; old password fails; new password succeeds
- AC-E2-4: Invalid/expired token rejected with 400 and safe message
- AC-E2-5: README documents the flow and endpoints

### 4.13 Missing information / open decisions
- E2-OD1: Keep `/reset_password/` or replace with new endpoints?
- E2-OD2: Token method (Django built-in vs signed token)
- E2-OD3: Token lifetime policy
- E2-OD4: Production email provider + env var names
- E2-OD5: Reset completion should revoke existing JWTs?

---

## 5. Enhancement E3 (P2) — Performance & Reliability Improvements

### 5.1 Scope (Pending Approval)
- Improve the recommendation endpoint so it does not load the model/data on every request.
- Stabilize and protect the AI-generation endpoint.
- Align production CORS/CSRF settings (state only that alignment is required, based on verified findings).

### 5.2 Problem & business value (from BA)
- **Problem (evidence)**:
  - `/suggest/` executes `joblib.load` + `pd.read_csv` on every request → performance bottleneck.
    - `backend/core/views.py`
  - When a Gemini error occurs, the raw exception string is returned.
    - `backend/core/views.py`
  - Duplicate CSRF middleware and the presence of `csrf_exempt` result in an inconsistent security posture.
    - `backend/projecthive/settings.py`, `backend/core/views.py`
- **Value**: Improves response time, cost efficiency, and stability; strengthens security; and improves operational readiness.

### 5.3 Affected components (verified paths)
- `backend/core/views.py` (SuggestionAPIView, generate_project_details)
- `backend/projecthive/settings.py` (CORS/CSRF middleware)
- `backend/core/tests.py`

### 5.4 Proposed changes (Pending Approval)

#### 5.4.1 Recommendation model/dataset caching
- Load and cache:
  - `project_suggestion_model.pkl` (tfidf + model object)
  - `project_dataset.csv`
  - TF-IDF vectors of dataset (if not already stored) for quick similarity
- Strategy options:
  - **Module-level singleton** cache in `views.py` or separate module (recommended)
  - Django cache framework (requires cache backend decision; can start with local memory)
- Ensure thread-safety for WSGI workers (read-only objects typically safe)

#### 5.4.2 AI generation hardening
- Input validation:
  - title non-empty; skills list length cap; skill string length cap
- Rate limiting/throttling:
  - Apply DRF throttling or custom throttling to generation endpoint
- Error handling:
  - Return safe error message; do not leak raw exceptions
  - Consider mapping upstream failures to 502/503 style responses (decision)
- Observability:
  - Add structured logging for latency and upstream errors (implementation detail to be designed)

#### 5.4.3 CORS/CSRF alignment (based on verified findings)
- Verified: `CORS_ALLOWED_ORIGINS=['http://localhost:3000']` only; deployed domains exist in `ALLOWED_HOSTS`
- Verified: CSRF middleware duplicated; some endpoints `csrf_exempt`
- Plan:
  - Remove middleware duplication
  - Decide whether to keep CSRF for token-auth APIs (typically CSRF not required for Authorization header usage)
  - Align allowed origins with deployed frontend domain(s)

**Open Decision**: The frontend domain (for example, Vercel) and API base URL must be confirmed before the CORS allowlist can be configured accurately.

### 5.5 Ordered development tasks

#### Backend tasks
1. Create caching layer for recommendation assets:
   - Identify best location (e.g., `backend/core/recommender.py`) (file path to be created in implementation phase)
   - Implement lazy-load with memoization
2. Refactor `SuggestionAPIView` to use cached assets:
   - Remove per-request load calls
   - Keep output identical (regression-safe)
3. Harden `generate_project_details`:
   - Add validation and safe error responses
   - Add throttling if chosen
   - Add timeouts/retry policy (note: `google.generativeai` client capabilities must be verified during design)
4. Security posture cleanup:
   - Remove duplicate CSRF middleware entry
   - Re-evaluate `csrf_exempt` usage (keep only when justified)
5. CORS allowlist:
   - Add deployed frontend origin(s) (decision required)

#### Frontend tasks
- Minimal changes expected:
  - Ensure API calls include Authorization header (already likely for `/suggest/`)
  - If CSRF requirements change, align frontend behavior:
    - Use `/get-csrf-token/` only if cookie-based auth is used (currently JWT suggests not required)

#### Testing tasks
1. Caching tests:
   - Mock `joblib.load` and `pd.read_csv`; ensure called once across multiple requests in same process
2. Suggestion response regression:
   - Same inputs yield same output structure
3. AI generation tests:
   - Invalid payload returns 400
   - Upstream error returns safe response without raw exception
4. Security config sanity checks (where testable)

#### Documentation tasks
- README:
  - Rate limiting behavior (if enabled)
  - CORS/CSRF notes for deployments
- Add troubleshooting notes for Gemini failures

### 5.6 Dependencies & prerequisites
- Confirm deployment model (Render web service with multiple workers?) to choose best caching approach
- Confirm frontend origin(s) for CORS allowlist
- Confirm whether CSRF token endpoint is actually used by frontend

### 5.7 Milestones & deliverables
- **M1**: Recommendation caching + regression-safe `/suggest/`
- **M2**: AI generation hardening + throttling
- **M3**: CORS/CSRF cleanup + docs

### 5.8 Risks & mitigations
- **Risk**: In-memory caching not shared across workers → still improves but not perfect
  - Mitigation: document expected behavior; consider shared cache later (Redis) as future enhancement
- **Risk**: Tight throttling impacts legitimate users
  - Mitigation: start conservative; document limits; allow config via env var (decision)
- **Risk**: Misconfigured CORS breaks frontend
  - Mitigation: staged rollout; document allowed origins; validate in preview environment first

### 5.9 Acceptance criteria (testable)
- AC-E3-1: Multiple `/suggest/` calls do not repeatedly call `joblib.load` / `pd.read_csv` in same process (unit test)
- AC-E3-2: `/suggest/` response format unchanged
- AC-E3-3: `/generate-project-details/` returns 400 for invalid inputs with clear messages
- AC-E3-4: Upstream Gemini error returns safe error payload (no raw stack/exception string)
- AC-E3-5: Documented CORS/CSRF configuration matches deployed frontend origin(s) (post-decision)

### 5.10 Missing information / open decisions
- E3-OD1: Cache implementation location + approach (module singleton vs Django cache)
- E3-OD2: AI timeout/retry semantics supported by Gemini client
- E3-OD3: Throttling approach and rate limits
- E3-OD4: Production frontend origin(s) for CORS allowlist
- E3-OD5: CSRF strategy for JWT-auth APIs (keep CSRF middleware? which endpoints exempt?)

---

## 6. Cross-cutting Security Notes (Not part of E1–E3 but flagged by BA)

> The BA observed security issues such as a hardcoded `SECRET_KEY`, but these were not included in the “Top 3 enhancements.” This document records them as **risks** and recommends tracking them as a separate improvement item.

- Verified: `backend/projecthive/settings.py` has hardcoded `SECRET_KEY`
- Recommended follow-up (Pending Approval as separate item):
  - Move secrets to environment variables
  - Add production security settings (`SECURE_SSL_REDIRECT`, HSTS, secure cookies) based on deployment needs

---

## 7. Test Plan (Consolidated)

### 7.1 Backend automated tests (priority)
- Add DRF API tests in `backend/core/tests.py` (currently empty placeholder)
- Coverage targets:
  - Authenticated access + ownership enforcement (E1)
  - Password reset request/confirm (E2)
  - Caching behavior (E3)
  - Input validation and safe errors (E3)

### 7.2 Manual QA checklist (pre-release)
- Generate project details → appears in My Projects
- My Projects list pagination and detail view
- Password reset email link works end-to-end in staging
- Suggest endpoint response time improved (basic benchmark)
- CORS/CSRF works from deployed frontend domain

---

## 8. Build & Deployment Plan (Documentation-only; no changes executed here)

### 8.1 Build considerations (verified artifacts)
- `render.yaml` exists (deployment)
- Backend uses environment variables (e.g., `GEMINI_API_KEY` referenced in settings)

### 8.2 Deployment steps (to be executed by authorized operator during implementation)
- Apply DB migrations (E1)
- Configure email provider credentials (E2)
- Configure CORS allowed origins and any throttle rates (E3)
- Smoke test key endpoints post-deploy

**Open Decision**: production database type (SQLite vs managed DB) not verified here; impacts migration rollout and persistence durability.

---

## 9. Documentation Deliverables

### Required docs updates
- `README.md`
  - New `/projects` endpoints
  - Password reset flow + endpoints
  - Performance/caching notes and CORS/CSRF operational notes
- (Optional) Add API examples (curl) for:
  - generate + save + list + retrieve
  - password reset request + confirm

---

## 10. Summary Timeline (Proposed)

> Pending Approval. Sequencing prioritizes user value + security.

1. **Sprint 1**
   - E1 backend persistence + ownership + minimal frontend My Projects
   - Basic tests for E1
2. **Sprint 2**
   - E2 password reset backend + frontend UI + tests
3. **Sprint 3**
   - E3 caching + AI hardening + CORS/CSRF cleanup + tests

---

## 11. Handoff to Design_Architecture

This document is the complete Markdown content intended for:

- `docs/planning/implementation-plan.md`

Design_Architecture will:
- create a fresh branch `feature/project-hive-sdlc-docs`
- add this file plus architecture/HLD/LLD/wireframes docs
- commit/push and open one consolidated PR to `main`

---

## Appendix A — Verified Evidence References

- Endpoint implementations and issues:
  - `backend/core/views.py`
    - `SuggestionAPIView.post`: per-request `joblib.load` + `pd.read_csv`
    - `generate_project_details`: Gemini call, returns `id: 1`, no persistence, `@csrf_exempt`
    - `ResetPasswordView`: dummy email text
- URL routing:
  - `backend/core/urls.py`
- Models:
  - `backend/core/models.py` contains `Project`
- Settings:
  - `backend/projecthive/settings.py`
    - Hardcoded `SECRET_KEY`
    - CORS config limited to localhost origin
    - CSRF middleware appears duplicated
    - Console email backend
- Assets:
  - `backend/project_dataset.csv`
  - `backend/project_suggestion_model.pkl`
  - `backend/train_model.py`
- Deployment:
  - `render.yaml`
- Product claims:
  - `README.md` (React/Tailwind, Password Reset advertised)

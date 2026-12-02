# Project-Hive — Implementation Plan (E1–E3)

**Document 목적**: Requirement_Analyst의 “현재 런” Business Analysis(BA) 결과를 소스 오브 트루스로 삼아, 승인 전(Pending Approval) 상태의 3대 개선사항(E1–E3)에 대한 실무형 구현 계획을 정리한다.  
**중요**: 본 문서는 “계획”이며, 어떤 코드/설정/마이그레이션/의존성 변경도 수행하지 않는다. GitHub 작업은 Design_Architecture 단독 수행.

---

## 0. Scope, Status, and Constraints

### 0.1 Enhancements in scope (preserve BA order)
- **E1 (P1)**: 생성된 프로젝트 플랜 **영속 저장**, 고유 ID 반환, **My Projects/History** 제공 + **소유권/접근제어**
- **E2 (P1)**: **토큰 기반** 비밀번호 재설정(Password Reset) **엔드투엔드** 구현
- **E3 (P2)**: 성능/신뢰성 개선
  - 추천 모델/데이터셋 **요청당 재로드 제거**
  - AI 생성 endpoint 보호(안전한 에러/입력 검증/남용 방지 등)
  - **CORS/CSRF** 운영 정렬(verified findings 기반)

### 0.2 Approval status
- **All enhancements are “Pending Approval”**  
  - BA는 권고사항을 제시했으나, “승인됨(Approved)”으로 기록된 근거는 제공되지 않음.

### 0.3 Verified facts (from BA run; do not invent)
Backend:
- Django + DRF + SimpleJWT + corsheaders 사용
- SQLite DB 설정
- Gemini 연동: `google.generativeai`
- 추천: `joblib`로 `project_suggestion_model.pkl` 로드 + `pandas`로 `project_dataset.csv` 로드 + TF-IDF cosine similarity
- Password reset는 **dummy placeholder**
- 자동화 테스트는 사실상 없음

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
- README에 React + Tailwind 언급(코드 구조는 본 런에서 **미검증**)
- SPA catch-all 서빙 존재: `FrontendAppView`가 `index.html` 제공

### 0.4 Non-goals (explicit)
- 애플리케이션 코드/테스트/마이그레이션/설정 변경 **실행 금지** (본 단계는 문서/계획만)
- GitHub branch/file/commit/PR 작업 **금지** (Design_Architecture만 수행)
- Jira/Confluence 사용 금지

---

## 1. Current State Summary (Evidence-based)

### 1.1 Existing APIs (verified)
- Auth:
  - `POST /signup/` → 회원가입
  - `POST /login/` → JWT access/refresh 발급
- Suggestions:
  - `POST /suggest/` (auth required) → 추천 5개 반환  
    - 문제: 요청마다 모델+CSV 로드
- AI generation:
  - `POST /generate-project-details/` (CSRF exempt) → Gemini로 description 생성, **id=1 고정 반환**, 저장 없음
- Password reset:
  - `POST /reset_password/` → 콘솔 이메일로 “reset link” 텍스트만 전송(실제 토큰/비번 변경 없음)
- Project read:
  - `GET /project/<int:pk>/` → Project 모델 단건 조회
- CSRF helper:
  - `GET /get-csrf-token/`

### 1.2 Key risks/issues (verified)
- `SECRET_KEY` 하드코딩(보안 리스크)
- CSRF middleware 중복 및 일부 endpoint의 `csrf_exempt` 사용으로 보안 posture 혼재
- Password reset 기능 미완성(README 기능 주장과 불일치)
- 추천/데이터셋 요청당 로드(성능 병목)
- 테스트 부재

---

## 2. Implementation Approach (High-level)

### Guiding principles
- **Verified facts 기반**으로만 계획 수립.  
- 설계/구현 시 “ownership controls(소유권)”을 최우선 고려: 사용자별 데이터 격리.
- API는 **점진적 확장**: 기존 endpoint를 유지하되, 신규 endpoint를 추가하거나 기존 endpoint의 response를 확장하는 방식(호환성 고려).
- 운영환경(CORS/CSRF/Email provider)은 현재 repo 설정의 증거를 기준으로 “정렬 필요”만 명시하고, 구체 값은 **결정 사항(Open Decision)** 으로 둔다.

### Cross-cutting prerequisites (all enhancements)
- (P0) **Frontend 코드 구조/라우팅/상태관리 방식 확인 필요**  
  - BA 런에서는 frontend 폴더 상세 확인이 없어, 경로/컴포넌트 파일을 “Verified”로 명시할 수 없음.
- (P0) 배포 환경에서 사용 가능한 환경변수 목록/비밀관리 방식 확인 필요
- (P0) API prefix 정책 확인  
  - 현재 catch-all 라우팅이 `(?!api/)`로 되어 있으나, 실제 endpoint는 `/signup/` 등으로 보임. API 네임스페이스를 정할지 결정 필요.

---

## 3. Enhancement E1 (P1) — Persist Generated Project Plans + My Projects/History

### 3.1 Scope (Pending Approval)
- 생성된 프로젝트 디테일(플랜)을 DB에 저장하고, 사용자별 “My Projects/History” 조회를 제공한다.
- 고유 ID를 생성하여 응답에 포함한다.
- 소유권 기반 접근제어(본인만 조회/수정/삭제)를 제공한다.

### 3.2 Problem & business value (from BA)
- **문제(증거)**: `generate_project_details`가 저장 없이 `id: 1` 고정 반환  
  - `backend/core/views.py`
- **가치**: 재방문/회고/공유 기반 UX 개선, retention 증가, 향후 기능 확장 기반 마련

### 3.3 Affected components (verified paths only)
Backend:
- Models: `backend/core/models.py`
- Serializers: `backend/core/serializers.py`
- Views: `backend/core/views.py`
- URLs: `backend/core/urls.py`
- Settings/REST auth: `backend/projecthive/settings.py`
- Tests: `backend/core/tests.py`

Frontend:
- **미검증**(확인 후 파일 경로 확정 필요)

### 3.4 Proposed data model changes (Pending Approval)
> **Verified**: `Project` 모델이 존재하나, 현재 생성/리스트/소유권 필드 활용 흐름은 없음.

#### Option A (likely): Reuse/extend existing `Project` model
- Add ownership field:
  - `user = ForeignKey(User, on_delete=CASCADE, related_name="projects")`
- Add generation metadata fields (minimal):
  - `source = CharField(...)` (e.g., `"gemini"`)
  - `prompt_version = CharField(...)` (optional)
  - `input_skills = JSONField` (or TextField storing JSON)
  - `generated_text = TextField` (or map to existing fields if structured)
  - timestamps (if not present): `created_at`, `updated_at`

**Open Decision**: 현재 `Project` 모델 필드가 다수(설명/tech stack 등)로 분리되어 있을 가능성이 있으므로, Gemini의 단일 `response.text`를 어디에 저장할지 결정 필요.

#### Option B: Create new model (e.g., `GeneratedProjectPlan`)
- 장점: 기존 `Project`를 깨지 않고, 생성 결과를 그대로 저장 가능
- 단점: 데이터 모델이 2개로 분리되어 UI/조회가 복잡해질 수 있음

**Assumption**: 최소 리스크로는 Option A(기존 Project 확장)가 유리하나, 실제 필드 구조 확인 후 결정.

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
    - **Open Decision**: 자동 저장 vs 사용자 선택 저장

**Compatibility note**: 기존 응답의 `id`가 항상 1이므로, 프론트/클라이언트는 실제로 활용 중일 가능성이 낮지만, breaking change 방지 위해 `id`를 `project_id`로 추가하고 `id`는 deprecated로 유지하는 방안 고려.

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
- Dummy password reset endpoint를 대체/확장하여 다음을 제공:
  - Reset request (email 제출)
  - Token 생성(만료/1회성)
  - Email로 reset link 발송
  - Confirm endpoint로 새 비밀번호 설정

### 4.2 Problem & business value (from BA)
- **문제(증거)**: `ResetPasswordView`는 더미 메세지 전송만 하고 실제 변경 불가  
  - `backend/core/views.py`
- **가치**: 운영 필수 기능, 사용자 지원 비용 절감, 신뢰성/보안성 확보

### 4.3 Affected components (verified paths)
Backend:
- `backend/core/views.py`
- `backend/core/urls.py`
- `backend/projecthive/settings.py` (email backend / domain settings)
- `backend/core/tests.py`

Frontend:
- 미검증 (reset UI 필요)

### 4.4 Proposed API design (Pending Approval)

#### Recommended endpoints
- `POST /auth/password-reset/request`
  - Body: `{ "email": "user@example.com" }`
  - Response: always `200` with generic message (user enumeration 방지)
- `POST /auth/password-reset/confirm`
  - Body: `{ "uid": "...", "token": "...", "new_password": "...", "confirm_password": "..." }`
  - Response: 200 success or 400 invalid/expired

**Compatibility**: 기존 `POST /reset_password/`를 유지할지, deprecate할지 결정 필요.

### 4.5 Token strategy (Pending Approval; decision required)
**Option A (recommended)**: Django 내장 `PasswordResetTokenGenerator` + uidb64
- 장점: 검증된 표준, 구현 간단
- 단점: 이메일 템플릿/링크 구성 필요

**Option B**: 자체 signed token (e.g., Django signing)
- 장점: payload 커스터마이징
- 단점: 보안 설계 부담

### 4.6 Email delivery (verified vs open)
- Verified: 현재 `EMAIL_BACKEND`는 console backend (`backend/projecthive/settings.py`)
- Open decision: 운영용 SMTP/Email provider 선택 및 환경변수 구성

### 4.7 Security considerations
- Request endpoint: enumeration 방지 (항상 200)
- Rate limiting / throttling:
  - DRF throttling을 활용할지(의존성 추가 없이 가능) 결정 필요
- Token lifetime:
  - 기본 Django 토큰은 패스워드 변경 시 invalidation 등 포함
  - 만료 시간 정책은 별도 결정 필요
- Reset 이후:
  - 기존 JWT 무효화 정책은 현재 시스템에서 별도 관리가 없으므로 **Open Decision**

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
- 추천 endpoint에서 모델/데이터를 요청마다 로드하지 않도록 개선
- AI generation endpoint 안정화/보호
- 운영 CORS/CSRF 설정 정렬(verified findings 기반으로 “정렬 필요”만 명시)

### 5.2 Problem & business value (from BA)
- **문제(증거)**:
  - `/suggest/` 요청마다 `joblib.load` + `pd.read_csv` 수행 → 성능 병목  
    - `backend/core/views.py`
  - Gemini 에러 시 raw exception 문자열을 그대로 반환  
    - `backend/core/views.py`
  - CSRF middleware 중복 및 `csrf_exempt` 존재 → 보안 posture 혼재  
    - `backend/projecthive/settings.py`, `backend/core/views.py`
- **가치**: 응답속도/비용/안정성 개선, 보안 강화, 운영 적합성 향상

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

**Open Decision**: 프론트 도메인(예: Vercel) 및 API base URL을 확정해야 실제 CORS allowlist를 정확히 설정 가능.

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

> BA에서 `SECRET_KEY` 하드코딩 등 보안 이슈가 관찰되었으나, “Top 3 enhancements”에는 포함되지 않았음. 본 문서에서는 **리스크로 기록**하고, 별도 개선 항목으로 트래킹을 권장.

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

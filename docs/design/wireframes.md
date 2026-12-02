# Project-Hive — Wireframes (Textual)

> This document describes **existing** screens observed in the repository and **proposed — pending approval** screens/states needed for E1–E3.

## 1. Verified existing screens (from `frontend/src/components/`)

### 1.1 Login (`Login.jsx`) — existing
**Purpose**: authenticate and obtain JWT.
- Inputs:
  - Email/username (as implemented)
  - Password
- Actions:
  - Submit → calls backend login endpoint (`/login/`)
- States:
  - Loading: disable submit, show spinner/text
  - Error: invalid credentials

### 1.2 Signup (`Signup.jsx`) — existing
**Purpose**: create a new user.
- Inputs: typical registration fields (as implemented)
- Submit → `POST /signup/`
- States: loading, success redirect, error

### 1.3 Skills capture (`Skills.jsx`) — existing
**Purpose**: collect `skills[]`, `interests[]`, and `difficulty`.
- UI:
  - skills input (likely chips/tags)
  - interests input
  - difficulty selection
- Action:
  - Submit → navigates to Suggestions and calls `POST /suggest/` (JWT required)
- States:
  - Empty validation: require at least one skill/interest (implementation to confirm)
  - Loading: while calling suggest
  - Error: show API error

### 1.4 Suggestions list (`Suggestions.jsx`) — existing
**Purpose**: show top 5 recommended projects.
- UI:
  - list cards with title and summary
  - select one → navigate to Project Details generation
- States:
  - Loading
  - Empty: “No suggestions found”
  - Error: show failure

### 1.5 Project details (`ProjectDetails.jsx`) — existing
**Purpose**: display generated description for a selected project.
- Backend call:
  - `POST /generate-project-details/`
- Verified gap:
  - backend response returns `id: 1` constant and does not persist
- States:
  - Loading: while waiting for Gemini
  - Success: render generated text
  - Error: show message

### 1.6 Forgot password (`ForgotPassword.jsx`) — existing UI
**Purpose**: initiate password reset.
- Verified backend gap:
  - `POST /reset_password/` is a placeholder and does not support token confirm.

---

## 2. Proposed screens (E1–E3) — pending approval

## 2.1 E1 — My Projects/History

### 2.1.1 My Projects List (`/my-projects`) — proposed
**Wireframe**
- Header: “My Projects”
- Controls: search (optional), sort (Newest)
- List item:
  - Title
  - Created date
  - Badge: “Generated” (optional)
  - CTA: “Open”
- Pagination: Next/Prev or infinite scroll

**States**
- Loading: skeleton list
- Empty:
  - Message: “No saved projects yet.”
  - CTA: “Generate a project” → route to Skills
- Error:
  - Message: “Couldn’t load your projects.”
  - CTA: Retry

**Validation**
- None (read-only)

### 2.1.2 Project Detail (Saved) (`/projects/:id`) — proposed
**Wireframe**
- Breadcrumb: My Projects > [Title]
- Title
- Metadata: created_at, skills used
- Content:
  - Generated plan text (rendered with formatting)
- Actions:
  - Copy / Download (optional future)
  - Delete (optional)

**States**
- Loading: skeleton
- Not found:
  - “Project not found” (covers unauthorized access if backend returns 404)
  - CTA: Back to My Projects
- Error:
  - Retry

### 2.1.3 Generation success state update — proposed
On `ProjectDetails.jsx` after generating:
- Show “Saved to My Projects” with link to `/projects/:id`

---

## 2.2 E2 — Tokenized password reset

### 2.2.1 Forgot password (updated) — proposed
- Input: email
- Submit → `POST /auth/password-reset/request`
- Success state (always):
  - “If an account exists for this email, a reset link has been sent.”
- Error state:
  - Only for malformed input or server error; avoid revealing user existence

**Validation**
- Email format required

### 2.2.2 Reset password (`/reset-password?uid=...&token=...`) — proposed new page
**Wireframe**
- Title: “Reset your password”
- Inputs:
  - New password
  - Confirm password
- CTA: “Set new password”

**States**
- Loading: submitting
- Success:
  - “Password updated. Please log in.” + button → Login
- Token invalid/expired:
  - “This reset link is invalid or has expired.”
  - CTA: “Request a new link” → Forgot password
- Error:
  - “Could not reset password. Try again.”

**Validation**
- Password min length (policy TBD)
- confirm matches

---

## 2.3 E3 — Performance & reliability UX

### 2.3.1 AI generation protection UX — proposed
- Add client-side constraints:
  - Disable generate button until title present and skills list non-empty
  - Optional debounce on repeated clicks
- Error mapping:
  - If backend returns 429: “Too many requests. Please wait and try again.”
  - If backend returns 503/502: “AI service is temporarily unavailable.”

### 2.3.2 Suggest endpoint UX — proposed
- On slow response:
  - Show progress indicator and “Generating suggestions…”
- Retry on transient failure

---

## 3. Cross-screen states & recovery patterns

### 3.1 Standard async states
- **Loading**: disable primary CTA, show spinner
- **Success**: show next-step CTA (e.g., go to My Projects)
- **Empty**: provide an actionable CTA
- **Error**:
  - show user-safe message
  - log details to console only in dev
  - CTA: retry

### 3.2 Auth-related recovery
- If backend returns 401:
  - Clear stored JWT
  - Redirect to Login with message “Session expired.”

---

## 4. Notes / assumptions
- Frontend routing currently exists in `App.js`; exact route paths must be confirmed during implementation.
- “My Projects” is **not** currently implemented (no evidence in repo), and is therefore proposed.
- Password reset confirm page is **not** currently implemented (no evidence in repo), and is therefore proposed.

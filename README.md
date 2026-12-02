# 🐝 Project Hive — AI-Powered Project Recommendation & Planning Platform

**Project Hive** is a full-stack web platform built with **Django (Python)** for the backend and **React.js** for the frontend. It offers students smart, personalized project ideas based on their selected **skills** and **interests**, and uses the **Gemini (Google AI) API** to generate detailed, structured project plans.

---

## 📌 Table of Contents

- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Setup & Installation](#-setup--installation)
- [Environment Variables](#-environment-variables)
- [Project Structure](#-project-structure)
- [How it Works](#-how-it-works)
- [API Reference](#-api-reference)
- [Deployment](#-deployment)
- [Author](#-author)

---

## 🚀 Features

- 🔐 User Authentication — Sign up / Login / Password Reset
- ✅ Skill Selection — Choose from a curated list of 30+ skills & interests
- 🤖 AI Suggestions — ML model recommends tailored project titles
- 📄 Project Plan Generator — Uses Gemini AI to generate detailed plans
- ☁️ Cloud-ready — Easily deploy to Render (backend) and Netlify (frontend)

---

## 🛠 Tech Stack

| Layer        | Technology                          |
|--------------|--------------------------------------|
| Frontend     | React.js, Tailwind CSS              |
| Backend      | Django, Django REST Framework       |
| AI / ML      | Gemini API (via Google GenAI), Sklearn |
| Database     | SQLite (development)                |
| Model        | TF-IDF + Cosine Similarity          |
| Deployment   | Render (backend), Netlify (frontend)|
| Auth         | JWT-based authentication            |

---

## 🔑 Password Reset

1. `POST /api/auth/password-reset/request/` with `{"email": "..."}`. Always returns 200 with a generic message, whether or not the email exists. Throttled to 10/hour per client.
2. The user receives an email with a link: `<FRONTEND_BASE_URL>/reset-password?uid=<uid>&token=<token>` (valid for 1 hour, single use).
3. `POST /api/auth/password-reset/confirm/` with `{"uid", "token", "new_password", "confirm_password"}`. Returns 200 on success, 400 for an invalid or expired link, a weak password, or mismatched passwords.

`POST /api/reset_password/` is a deprecated alias of the request endpoint.

**Email configuration (env vars):** `EMAIL_BACKEND` (defaults to the console backend, so emails print to the server log in development), `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`, `FRONTEND_BASE_URL`. Existing JWTs are not revoked when a password is reset.

---

## 🧪 Setup & Installation

### 🐍 Backend Setup

```bash
cd backend
python -m venv env
env\Scripts\activate    # For Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

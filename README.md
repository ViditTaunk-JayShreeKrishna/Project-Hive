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

## 🧪 Setup & Installation

### 🐍 Backend Setup

```bash
cd backend
python -m venv env
env\Scripts\activate    # For Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

```

---

## 📡 API Reference

All endpoints below require `Authorization: Bearer <access token>`.

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/generate-project-details/` | Body `{"title": str, "skills": [str]}`. Generates a plan with Gemini, saves it for the current user, returns `project_id` (and `id`, kept for compatibility), `title`, `description`, `created_at`. |
| GET | `/api/projects/` | Paginated (`?page=N`, 10 per page) list of the current user's saved projects, newest first. |
| GET | `/api/projects/<id>/` | One saved project. Returns 404 if it belongs to another user. |
| GET | `/api/project/<id>/` | Legacy alias of the endpoint above. |

**Data privacy:** projects are private to the user who generated them; other users receive 404.

**Reliability notes:** the recommender model and dataset are loaded once per process (`backend/core/recommender.py`). `generate-project-details` validates input (title <= 255 chars, <= 30 skills of <= 50 chars), is throttled to 20/hour per user, and returns 502 with a generic message when the AI service fails. Set `CORS_EXTRA_ORIGINS` (comma-separated) to allow deployed frontend origins; CSRF trusted origins follow the same list.

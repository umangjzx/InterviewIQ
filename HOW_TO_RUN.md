# Running InterviewIQ

This document explains how to set up and run the InterviewIQ system locally.

## Prerequisites

- Python 3.9+ (virtual environment recommended)
- Node.js 16+ and npm/yarn
- PostgreSQL 14+ (or SQLite for simple testing)
- Redis 7+ (optional but required for background tasks)
- Git

> On Windows you can use WSL2 or the native installers for PostgreSQL/Redis.

## Backend (Django)

1. **Activate the Python environment**
   ```powershell
   cd \path\to\workspace
   python -m venv .venv           # only once
   .venv\Scripts\Activate.ps1   # on Windows
   ```

2. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure database**
   - Edit `core/settings.py` or use environment variables (`DATABASE_URL`) to point to PostgreSQL.
   - For quick testing you can continue to use the default SQLite (`db.sqlite3`).

4. **Apply migrations**
   ```powershell
   python manage.py migrate
   python manage.py createsuperuser  # optional, for admin access
   ```

5. **Run development server**
   ```powershell
   python manage.py runserver
   ```

   The API will be available at `http://127.0.0.1:8000`.

## Frontend (React + Vite)

1. **Install packages**
   ```powershell
   cd src                  # root of React app
   npm install
   ```

2. **Set environment variables**
   - Create a `.env` file based on `.env.example`.
   - Populate `VITE_API_URL` with the backend URL (e.g. `http://127.0.0.1:8000`).

3. **Start development server**
   ```powershell
   npm run dev
   ```

   The UI will be served at `http://localhost:5173` by default.

## Additional Notes

- **Redis** (if used): start with `redis-server` or via your package manager.
- **Static assets**: collected automatically by Vite; no extra step is required in development.

## Common Commands

| Purpose                | Backend                              | Frontend                 |
|------------------------|--------------------------------------|--------------------------|
| Start server           | `python manage.py runserver`         | `npm run dev`            |
| Apply migrations       | `python manage.py migrate`           | —                        |
| Run tests              | `python manage.py test`              | `npm test` (if configured)|
| Lint/format            | `black .` / `flake8`                 | `npm run lint`           |

## Production

For production deployment, containerize both services with Docker and orchestrate with Kubernetes or your chosen platform. Refer to the main `README.md` for more details.

---

This file is intentionally concise; for a full system overview see `README.md`.
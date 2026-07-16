# Zanzibar Utalii Project

Project is split into two separate working folders:

- `backend/` - Django API, database models, migrations, admin authentication, booking management.
- `frontend/` - React/Vite public website and private admin dashboard UI.

## Backend

```powershell
cd backend
python manage.py migrate
python manage.py ensure_admin --username admin --email aliyusufabass@gmail.com --password change-this-password
python manage.py runserver 8001
```

Backend API runs at `http://127.0.0.1:8001/api/`.

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite will serve the site on the first available port, usually `http://localhost:5173`.

For production builds:

```powershell
cd frontend
npm run build
```

## Team Workflow

Frontend developers should work inside `frontend/`.
Backend developers should work inside `backend/`.
Keep backend secrets in `backend/.env`, and frontend public config in `frontend/.env`.
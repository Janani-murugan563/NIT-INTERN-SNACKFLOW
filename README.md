# SnackFlow — Smart Order-to-Audit Management System

A full-stack starter implementation with a React/Vite dashboard, FastAPI API, SQLAlchemy models and PostgreSQL support. The backend defaults to SQLite for a zero-configuration first run; set `DATABASE_URL` to PostgreSQL for the production-style setup.

## Features included
- Overview dashboard with database-backed KPIs, order status distribution, top products and low-stock alerts.
- Customer and product listing, search and create forms; update and delete APIs are available.
- Order creation API with multiple line items, stock validation and stock deduction; status changes from the UI.
- Inventory movements and stock history API.
- Production batches; completing a batch adds produced quantity to inventory.
- Invoice generation with configurable GST rate (API query parameter).
- Dispatch record creation and listing.
- Audit log for core create/update/delete/order/inventory/invoice/dispatch actions.
- CSV sales export.
- Responsive dark/light dashboard shell.

## 1. Required software
- Python 3.11 or newer (3.12 recommended).
- Node.js 20 LTS or newer and npm.
- PostgreSQL 16 (optional if using the included SQLite default) or Docker Desktop.
- Git (optional).

## 2. Python installation
Install Python from https://www.python.org/downloads/ and enable **Add Python to PATH**. Verify:
```powershell
py --version
```

## 3. Node.js installation
Install Node.js LTS from https://nodejs.org/. Verify:
```powershell
node --version
npm --version
```

## 4. PostgreSQL setup
Option A — Docker:
```powershell
docker compose up -d db
```
The compose file creates database `snackflow`, user `postgres`, password `change_this_password`, port `5432`. Change the password before using outside local development.

Option B — Local PostgreSQL:
Create a database named `snackflow`, then use your own user/password in `DATABASE_URL`.

## 5. Environment variables
From the project root:
```powershell
Copy-Item .env.example .env
```
Edit `.env` and set:
`DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/snackflow`

If you want the quickest local demo, leave `DATABASE_URL` unset; the backend uses `sqlite:///./snackflow.db`.

Frontend:
```powershell
Copy-Item frontend/.env.example frontend/.env
```

## 6. Database connection and preservation
- The app uses SQLAlchemy `create_all` to create missing tables. It does not drop tables.
- Never run `backend/seed_demo.py` against a database containing records. It explicitly refuses to run when customers or products already exist.
- Before connecting to an existing database, take a backup:
```powershell
pg_dump -U postgres -h localhost -p 5432 -F c -b -v -f ".\snackflow_backup.dump" snackflow
```
Restore only into a separately verified target database:
```powershell
pg_restore -U postgres -h localhost -p 5432 -d snackflow_restore --clean --if-exists ".\snackflow_backup.dump"
```
Do not use `--clean` against your live database.
- This fresh project package does not contain your previous local database file or records. To reuse an existing database, point `DATABASE_URL` to it only after backup and schema compatibility review. No existing data has been copied into this ZIP.

## 7. Backend dependency installation
```powershell
cd .\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
pip install -r requirements.txt
cd ..
```
If PowerShell blocks activation, run:
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

## 8. Frontend dependency installation
```powershell
cd .\frontend
npm install
cd ..
```

## 9. Database schema / migrations
On first backend startup, SQLAlchemy creates missing tables. This package does not yet include versioned Alembic migrations. For production deployment, add Alembic revisions and review generated SQL before applying to any populated database. `create_all` is not a substitute for migrations when altering existing tables.

## 10. Backend startup
From project root, with the virtual environment active:
```powershell
py -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

## 11. Frontend startup
Open a second PowerShell terminal:
```powershell
cd .\frontend
npm run dev
```

## 12. Local URLs
- Frontend: http://localhost:5173
- Backend root: http://localhost:8000
- Health: http://localhost:8000/api/health
- API documentation (Swagger): http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 13. Optional demo data
Only for a brand-new empty database:
```powershell
py -m backend.seed_demo
```
The optional generator creates 80 customers, 60 products and 100 orders (with 200 order items). It is deliberately separate from application startup and refuses to run if customers or products already exist. It is synthetic demo data, not a copy of your previous database.

## 14. Common errors
- `ModuleNotFoundError: No module named 'backend'`: run Uvicorn from the project root, not from inside `backend`.
- `Connection refused` on port 5432: start PostgreSQL/Docker and verify the port.
- `password authentication failed`: correct `DATABASE_URL` credentials.
- Frontend cannot connect: ensure backend is running and `frontend/.env` has `VITE_API_URL=http://localhost:8000/api`; restart Vite after changing env.
- `npm is not recognized`: reinstall Node.js LTS and reopen PowerShell.
- PowerShell activation blocked: use the process-scoped execution policy command above.
- Port in use: change the port in the Uvicorn or Vite command.
- Existing records: do not run demo seed; back up first and review schema compatibility.

## Project structure
```text
SnackFlow_Complete_Project/
├── backend/
│   ├── database/connection.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── seed_demo.py
│   └── requirements.txt
├── frontend/
│   ├── src/App.jsx
│   ├── src/main.jsx
│   ├── src/style.css
│   ├── index.html
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

## Known limitations
- The sales chart currently shows a weekly scaffold; historical daily/weekly/monthly aggregation endpoint is not implemented yet.
- Customer/product edit and delete controls are available as API endpoints but not yet exposed in the UI.
- Invoice PDF generation, Excel export, user authentication/roles, notification centre, full date filtering, dispatch status editing and Alembic migrations are not implemented.
- GST default in the UI is 5%; confirm the applicable HSN/SAC and GST rate with a qualified accountant before issuing real invoices.
- The backend has been authored in this environment, but it has not been run against your machine's PostgreSQL instance or browser. Run the verification commands above before submission.

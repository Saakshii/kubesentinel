# Installation

## Requirements

- Python 3.12+
- Node.js 22+
- Docker Desktop (optional)

## Local Setup

Create a Python environment and install backend dependencies:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

Start the API:

```powershell
cd backend
uvicorn app.main:app --reload --port 8000
```

Start the dashboard in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

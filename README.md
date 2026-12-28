# kubesentinel
# KubeSentinel

KubeSentinel is an AI-ready Kubernetes reliability platform for monitoring simulated or real cluster health. Phase 1 provides a runnable demo backend and dashboard; real Kubernetes discovery is intentionally deferred to later phases.

## Features in Phase 1

- FastAPI health and cluster overview endpoints
- SQLite-backed application database
- Severity-based workload and node detection
- Simulated nodes, namespaces, pods, deployments, events and alerts
- Demo scenario activation API
- Responsive React and TypeScript dashboard
- Docker Compose development setup
- Read-only, demo-first architecture

## Quick Start

### Backend

```powershell
cd C:\Users\ASUS\Desktop\kubesentinel
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API documentation: http://127.0.0.1:8000/docs

### Frontend

```powershell
cd C:\Users\ASUS\Desktop\kubesentinel\frontend
npm install
npm run dev
```

Dashboard: http://localhost:5173

The backend defaults to demo mode. Set `DATA_MODE=real` only after real-cluster discovery is implemented.

## API

- `GET /api/health`
- `GET /api/cluster/overview`
- `GET /api/cluster/nodes`
- `GET /api/namespaces`
- `GET /api/pods`
- `GET /api/deployments`
- `GET /api/events`
- `GET /api/alerts`
- `GET /api/demo/scenarios`
- `POST /api/demo/scenarios/{scenario_id}`

## Docker

```powershell
docker compose up --build
```

## Development

```powershell
cd backend
pytest -q
```

## Repository Boundary

No commits or pushes are created automatically. Review changes locally and commit manually.
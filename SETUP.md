# Setup

This guide covers local development on Windows PowerShell, Docker Compose, tests, and optional real-cluster data.

## Prerequisites

- Python 3.12
- Node.js and npm (Node.js 22 is used by the frontend Docker image)
- Git
- Docker Desktop only if using Docker Compose
- `kubectl` and a configured Kubernetes cluster only if using real-cluster mode

## Run locally

### Backend

In PowerShell:

```powershell
cd C:\Users\ASUS\Desktop\kubesentinel
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item .env.example backend\.env }
Set-Location backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The example environment file sets `DATA_MODE=demo`, so the backend starts without Kubernetes credentials.

### Frontend

Open a second PowerShell terminal:

```powershell
cd C:\Users\ASUS\Desktop\kubesentinel\frontend
npm ci
npm run dev
```

Open http://localhost:5173. The backend API is at http://127.0.0.1:8000 and its interactive docs are at http://127.0.0.1:8000/docs.

## Real-cluster mode

Real mode uses the kubeconfig available to the backend process. To use the current `kubectl` context, set `DATA_MODE=real` in `backend\.env` and leave `KUBECONFIG_PATH` empty. To select a context explicitly, set `KUBE_CONTEXT` to the context name. Restart the backend after changing the file.

Check the current context and whether the Metrics API is available:

```powershell
kubectl config current-context
kubectl top nodes
kubectl top pods -A
```

KubeSentinel can still discover cluster resources when usage metrics are unavailable; CPU/memory usage will remain blank and the backend logs the Metrics API error. For Metrics Server installation, RBAC, and the local Docker Desktop certificate workaround, see [Kubernetes setup](docs/kubernetes-setup.md).

## Docker Compose

With Docker Desktop running:

```powershell
cd C:\Users\ASUS\Desktop\kubesentinel
docker compose up --build
```

The Compose configuration uses demo mode. Open http://localhost:5173. Stop the services with `Ctrl+C`, or run `docker compose down` in another terminal.

## Run tests

From PowerShell:

```powershell
cd C:\Users\ASUS\Desktop\kubesentinel\backend
..\.venv\Scripts\python.exe -m pytest -q
```

## Configuration

The backend reads `backend\.env` when started from the `backend` directory. `.env.example` lists the available settings. Keep local credentials in the ignored `.env` file; do not commit them.

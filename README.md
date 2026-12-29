# KubeSentinel

KubeSentinel is a Kubernetes reliability dashboard with demo mode and read-only discovery of a real cluster. In real mode, it can display live node and pod CPU/memory usage when the Kubernetes Metrics API is available.

## Features

- Cluster overview with nodes, namespaces, workloads, events, and alerts
- Live resource usage from `metrics.k8s.io` in real-cluster mode
- Demo mode and demo scenarios for trying the dashboard without a cluster
- Investigations, recommendations, and review/audit workflows
- FastAPI backend, React/TypeScript frontend, and SQLite application storage
- Kubernetes access is read-only; the dashboard does not apply workload changes

## Technology

- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy
- **Frontend:** React 19, TypeScript 5.8, Vite 6, Recharts
- **Cluster integration:** Kubernetes Python client; live usage through the Kubernetes Metrics API (`metrics.k8s.io`)
- **Application database:** SQLite by default
- **Development/deployment:** Docker and Docker Compose

Investigations currently use deterministic rule-based analysis. LangGraph is listed as a backend dependency, but the current workflow does not use it to generate findings.

## Getting started

See [SETUP.md](SETUP.md) for prerequisites and step-by-step instructions for local development, Docker Compose, tests, and real-cluster mode.

The backend defaults to demo mode. Real-cluster mode requires a usable kubeconfig and read permissions for the discovered Kubernetes resources. Live usage additionally requires Metrics Server (or another provider for the Kubernetes Metrics API). See [Kubernetes setup](docs/kubernetes-setup.md).

## Local URLs

- Dashboard: http://localhost:5173
- Backend API: http://127.0.0.1:8000
- Interactive API docs: http://127.0.0.1:8000/docs

Docker Compose serves the app in demo mode by default.

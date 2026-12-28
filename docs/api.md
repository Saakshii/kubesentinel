# API Reference

The FastAPI development server exposes interactive OpenAPI documentation at `/docs`.

## Core endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Application and demo-mode health |
| GET | `/api/cluster/overview` | Simulated cluster summary |
| GET | `/api/cluster/nodes` | Paginated nodes |
| GET | `/api/namespaces` | Paginated namespaces |
| GET | `/api/pods` | Filterable paginated pods |
| GET | `/api/deployments` | Paginated deployments |
| GET | `/api/events` | Paginated events |
| GET | `/api/replicasets` | Paginated replica sets |
| GET | `/api/services` | Paginated services |
| GET | `/api/alerts` | Structured monitoring detections |
| GET | `/api/resources/nodes` | Node capacity and available usage |
| GET | `/api/investigations` | Stored investigation history |
| POST | `/api/investigations` | Start an evidence-based investigation |
| GET | `/api/recommendations` | List recommendation and review status |
| POST | `/api/recommendations` | Generate a recommendation |
| POST | `/api/recommendations/{id}/review` | Record human approval or rejection |
| GET | `/api/recommendations/{id}/audit` | Retrieve recommendation audit history |
| GET | `/api/knowledge/cases` | List historical cases |
| POST | `/api/knowledge/cases` | Store a historical case |
| GET | `/api/knowledge/search?q=...` | Search for similar historical cases |
| POST | `/api/knowledge/cases/{id}/resolution` | Record resolution notes |
| GET | `/api/demo/scenarios` | Available demo scenarios |
| POST | `/api/demo/scenarios/{scenario_id}` | Activate an isolated scenario |

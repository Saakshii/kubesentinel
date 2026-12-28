# Completed: Phase 2

- Kubernetes Python client supports kubeconfig, context and in-cluster configuration
- Demo fallback handles missing configuration and read-only RBAC failures
- Namespace, node, pod, deployment, replica set, service and event discovery
- Last successful collection time is included in cluster overview
- Discovery endpoints and mocked configuration fallback tests

# Completed: Phase 3

- Structured severity-based detection alerts
- CrashLoop, Pending, frequent restart, image pull, deployment and node pressure rules
- Repeated Kubernetes event detection
- Resource usage threshold detection without fabricating missing metrics
- Demo scenario state activates simulated CPU, memory and node-pressure alerts
- `/api/alerts` and `/api/resources/nodes` endpoints

# Completed: Phase 4

- Pydantic investigation request and response schemas
- Cluster, pod, resource and deployment agent findings
- Rule-based fallback with optional LangGraph mode
- Facts, hypotheses, evidence and missing-information separation
- SQLite investigation persistence
- Investigation list and create APIs

# Completed: Phase 5

- Evidence-based recommendation engine
- Risk classification and verification steps
- Human Pending Review, Approved and Rejected states
- SQLite recommendation and audit persistence
- Recommendation list, create, review and audit APIs
- No automatic cluster mutation

# Completed: Phase 6

- SQLite historical case storage
- Basic failure, symptom and event text similarity search
- Clear historical-match versus confirmed-diagnosis disclaimer
- Resolution notes for historical cases
- Optional embeddings and Qdrant settings retained for future integration

# Completed: Phase 7

- Responsive multi-page cluster dashboard
- Workload filtering by namespace and status
- Node monitoring and unavailable metrics
- Event explorer
- AI investigation history
- Human review recommendation dashboard
- Demo scenario centre

# Next Task

## Phase 5: Recommendations

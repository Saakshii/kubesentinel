# Phase 1 Architecture

Phase 1 establishes the foundation for a modular, demo-first Kubernetes reliability platform.

```text
React Dashboard
      |
      v
FastAPI REST API
      |
      v
Demo / future cluster service
      |
      v
SQLite historical investigations and cases
```

The API routes are separated from Pydantic schemas and demo services. A later Kubernetes data collector will replace or sit beside the demo service without changing the dashboard contract. AI investigation and destructive remediation are not included in Phase 1.

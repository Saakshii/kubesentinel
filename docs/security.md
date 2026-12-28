# Security

- Demo mode never modifies infrastructure.
- Kubernetes access is planned to default to read-only.
- API input is validated through query constraints and Pydantic schemas.
- Do not store kubeconfig credentials in source code or environment files committed to Git.
- Event messages are treated as untrusted text in later analysis phases.
- No shell command execution or autonomous destructive remediation is implemented.
- Recommendations are review-only and do not modify Kubernetes resources.
- Approval and rejection actions are recorded with actor, timestamp and note.

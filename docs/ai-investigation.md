# AI Investigation

Phase 4 provides rule-based investigations with specialized agent findings and SQLite history.

The workflow:

- analyzes cluster health, pods, resources and deployments
- distinguishes facts from hypotheses
- reports missing evidence
- stores investigations through `/api/investigations`
- uses LangGraph package detection for investigation mode

External LLM providers are not contacted by default. Cluster secrets must never be included in an investigation prompt, and event messages remain untrusted input.

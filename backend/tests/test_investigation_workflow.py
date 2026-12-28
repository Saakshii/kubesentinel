from app.agents.workflow import InvestigationWorkflow
from app.schemas.cluster import Deployment, Node, Pod
from app.schemas.detection import DetectionAlert, DetectionEvidence


def test_workflow_returns_structured_agent_findings():
    alert = DetectionAlert(
        id="pod_crash_loop-pod-payment-api",
        rule="pod_crash_loop",
        severity="Critical",
        title="CrashLoopBackOff detected",
        explanation="Pod is restarting.",
        namespace="payments",
        resource_kind="Pod",
        resource_name="payment-api",
        evidence=[DetectionEvidence(source="pod_status", resource="payments/payment-api", detail="status=CrashLoopBackOff")],
        detected_at="2026-12-28T12:00:00Z",
        simulated=True,
    )
    findings, status, missing, mode = InvestigationWorkflow().investigate(
        alert,
        pods=[Pod(name="payment-api", namespace="payments", deployment="payment-api", status="CrashLoopBackOff", restart_count=8, node="node-a")],
        deployments=[Deployment(name="payment-api", namespace="payments", desired_replicas=2, ready_replicas=1, available_replicas=1, status="Unavailable")],
        nodes=[Node(name="node-a", status="Ready", role="worker", cpu_capacity="4", memory_capacity="8Gi")],
        events=[],
    )
    assert {finding.agent for finding in findings} == {
        "Cluster Health Agent",
        "Pod Investigation Agent",
        "Resource Analysis Agent",
        "Deployment Analysis Agent",
    }
    assert status in {"completed", "insufficient_evidence"}
    assert mode == "rules"

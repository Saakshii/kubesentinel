from app.detection.engine import DetectionEngine
from app.schemas.cluster import ClusterEvent, Deployment, Node, Pod


def test_crashloop_and_pending_pod_detection():
    pods = [
        Pod(name="crasher", namespace="payments", deployment="payment-api", status="CrashLoopBackOff", restart_count=8, node="node-a", simulated=True),
        Pod(name="pending", namespace="payments", deployment="worker", status="Pending", restart_count=0, node="unassigned", simulated=True),
    ]
    alerts = DetectionEngine().detect(
        pods=pods,
        deployments=[],
        nodes=[],
        events=[],
        simulated=True,
    )
    rules = {alert.rule for alert in alerts}
    assert "pod_crash_loop" in rules
    assert "pod_pending" in rules
    assert "frequent_restarts" in rules


def test_unavailable_deployment_and_node_pressure():
    deployments = [
        Deployment(name="worker", namespace="payments", desired_replicas=3, ready_replicas=1, available_replicas=1, status="Unavailable", simulated=True),
    ]
    nodes = [
        Node(name="node-a", status="NotReady", role="worker", cpu_capacity="4", memory_capacity="8Gi", conditions=["NodeHasDiskPressure"], simulated=True),
    ]
    alerts = DetectionEngine().detect(
        pods=[],
        deployments=deployments,
        nodes=nodes,
        events=[],
        simulated=True,
    )
    rules = {alert.rule for alert in alerts}
    assert "deployment_unavailable_replicas" in rules
    assert "node_resource_pressure" in rules


def test_high_resource_threshold_does_not_invent_missing_metrics():
    alerts = DetectionEngine().detect(
        pods=[],
        deployments=[],
        nodes=[
            Node(name="node-a", status="Ready", role="worker", cpu_capacity="4", memory_capacity="8Gi", cpu_usage=None, memory_usage=None, simulated=False),
            Node(name="node-b", status="Ready", role="worker", cpu_capacity="4", memory_capacity="8Gi", cpu_usage="91%", memory_usage="88%", simulated=True),
        ],
        events=[],
        simulated=True,
    )
    rules = {alert.rule for alert in alerts}
    assert "high_cpu_usage" in rules
    assert "high_memory_usage" in rules

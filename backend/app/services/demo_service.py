from datetime import datetime, timedelta, timezone

from app.schemas.cluster import (
    ClusterEvent,
    ClusterOverview,
    Deployment,
    Namespace,
    Node,
    Pod,
    ReplicaSet,
    Service,
)


class DemoService:
    def __init__(self) -> None:
        self.last_collection = datetime.now(timezone.utc)
        self.active_scenarios: set[str] = set()

    def activate_scenario(self, scenario_id: str) -> None:
        self.active_scenarios.add(scenario_id)

    def overview(self) -> ClusterOverview:
        pods = self.pods()
        return ClusterOverview(
            cluster_health="Degraded",
            total_nodes=3,
            healthy_nodes=2,
            total_namespaces=4,
            total_deployments=5,
            total_pods=len(pods),
            unhealthy_pods=sum(pod.status != "Running" for pod in pods),
            active_alerts=4,
            mode="demo",
            simulated=True,
            last_collection=self.last_collection,
        )

    def nodes(self) -> list[Node]:
        return [
            Node(name="demo-node-a", status="Ready", role="control-plane", cpu_capacity="4", memory_capacity="8Gi", cpu_usage="52%", memory_usage="61%", conditions=[]),
            Node(name="demo-node-b", status="Ready", role="worker", cpu_capacity="8", memory_capacity="16Gi", cpu_usage="71%", memory_usage="78%", conditions=[]),
            Node(name="demo-node-c", status="NotReady", role="worker", cpu_capacity="4", memory_capacity="8Gi", cpu_usage=None, memory_usage=None, conditions=["NodeHasDiskPressure"]),
        ]

    def namespaces(self) -> list[Namespace]:
        return [
            Namespace(name="default", status="Active"),
            Namespace(name="kubesentinel-demo", status="Active"),
            Namespace(name="payments", status="Active"),
            Namespace(name="observability", status="Active"),
        ]

    def pods(self, namespace: str | None = None, status: str | None = None) -> list[Pod]:
        pods = [
            Pod(name="api-gateway-7b68f", namespace="default", deployment="api-gateway", status="Running", restart_count=0, node="demo-node-a", cpu="120m", memory="256Mi"),
            Pod(name="payment-api-64d9c", namespace="payments", deployment="payment-api", status="CrashLoopBackOff", restart_count=8, node="demo-node-b", cpu="430m", memory="512Mi"),
            Pod(name="worker-queue-5c8fb", namespace="payments", deployment="worker-queue", status="Pending", restart_count=0, node="unassigned", cpu=None, memory=None),
            Pod(name="prometheus-0", namespace="observability", deployment="prometheus", status="Running", restart_count=1, node="demo-node-a", cpu="200m", memory="768Mi"),
            Pod(name="frontend-58ddf", namespace="kubesentinel-demo", deployment="frontend", status="Running", restart_count=0, node="demo-node-b", cpu="90m", memory="180Mi"),
        ]
        if namespace:
            pods = [pod for pod in pods if pod.namespace == namespace]
        if status:
            pods = [pod for pod in pods if pod.status.lower() == status.lower()]
        return pods

    def deployments(self) -> list[Deployment]:
        return [
            Deployment(name="api-gateway", namespace="default", desired_replicas=3, ready_replicas=3, available_replicas=3, status="Available"),
            Deployment(name="payment-api", namespace="payments", desired_replicas=2, ready_replicas=1, available_replicas=1, status="Progressing"),
            Deployment(name="worker-queue", namespace="payments", desired_replicas=2, ready_replicas=0, available_replicas=0, status="Unavailable"),
            Deployment(name="prometheus", namespace="observability", desired_replicas=1, ready_replicas=1, available_replicas=1, status="Available"),
            Deployment(name="frontend", namespace="kubesentinel-demo", desired_replicas=2, ready_replicas=2, available_replicas=2, status="Available"),
        ]

    def replica_sets(self) -> list[ReplicaSet]:
        return [
            ReplicaSet(name="api-gateway-7b68f", namespace="default", deployment="api-gateway", desired_replicas=3, ready_replicas=3),
            ReplicaSet(name="payment-api-64d9c", namespace="payments", deployment="payment-api", desired_replicas=2, ready_replicas=1),
            ReplicaSet(name="worker-queue-5c8fb", namespace="payments", deployment="worker-queue", desired_replicas=2, ready_replicas=0),
            ReplicaSet(name="prometheus-0", namespace="observability", deployment="prometheus", desired_replicas=1, ready_replicas=1),
            ReplicaSet(name="frontend-58ddf", namespace="kubesentinel-demo", deployment="frontend", desired_replicas=2, ready_replicas=2),
        ]

    def services(self) -> list[Service]:
        return [
            Service(name="api-gateway", namespace="default", type="ClusterIP", cluster_ip="10.96.12.10", ports=["80/TCP"], selector={"app": "api-gateway"}),
            Service(name="payment-api", namespace="payments", type="ClusterIP", cluster_ip="10.96.18.20", ports=["8080/TCP"], selector={"app": "payment-api"}),
            Service(name="worker-queue", namespace="payments", type="ClusterIP", cluster_ip="10.96.21.30", ports=["5672/TCP"], selector={"app": "worker-queue"}),
        ]

    def events(self) -> list[ClusterEvent]:
        now = datetime.now(timezone.utc)
        return [
            ClusterEvent(name="payment-api-backoff", type="Warning", reason="BackOff", resource_kind="Pod", resource_name="payment-api-64d9c", namespace="payments", message="Back-off restarting failed container payment-api", timestamp=now - timedelta(minutes=4)),
            ClusterEvent(name="worker-unschedulable", type="Warning", reason="FailedScheduling", resource_kind="Pod", resource_name="worker-queue-5c8fb", namespace="payments", message="0/3 nodes are available: insufficient cpu", timestamp=now - timedelta(minutes=12)),
            ClusterEvent(name="node-pressure", type="Warning", reason="NodeNotReady", resource_kind="Node", resource_name="demo-node-c", namespace="", message="Node demo-node-c is not ready", timestamp=now - timedelta(minutes=18)),
            ClusterEvent(name="frontend-pulled", type="Normal", reason="Pulled", resource_kind="Pod", resource_name="frontend-58ddf", namespace="kubesentinel-demo", message="Successfully pulled image", timestamp=now - timedelta(minutes=24)),
        ]


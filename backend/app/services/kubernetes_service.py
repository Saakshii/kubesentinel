import logging
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from kubernetes.client.exceptions import ApiException
from kubernetes.utils.quantity import parse_quantity

from app.kubernetes.client import KubernetesClients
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

logger = logging.getLogger(__name__)
METRICS_GROUP = "metrics.k8s.io"
METRICS_VERSION = "v1beta1"


class KubernetesDataService:
    def __init__(self, clients: KubernetesClients) -> None:
        self.clients = clients
        self.last_collection = datetime.now(timezone.utc)

    def _touch(self) -> None:
        self.last_collection = datetime.now(timezone.utc)

    def nodes(self) -> list[Node]:
        try:
            items = self.clients.core.list_node().items
        except ApiException as exc:
            raise PermissionError(self._permission_message(exc)) from exc

        metrics = self._node_metrics()
        nodes: list[Node] = []
        for item in items:
            conditions = [
                condition.type
                for condition in (item.status.conditions or [])
                if condition.status != "True" or condition.type != "Ready"
            ]
            ready = any(
                condition.type == "Ready" and condition.status == "True"
                for condition in (item.status.conditions or [])
            )
            role = "control-plane" if "node-role.kubernetes.io/control-plane" in (item.metadata.labels or {}) else "worker"
            usage = metrics.get(item.metadata.name, {})
            nodes.append(Node(
                name=item.metadata.name,
                status="Ready" if ready else "NotReady",
                role=role,
                cpu_capacity=item.status.capacity.get("cpu", "unavailable") if item.status.capacity else "unavailable",
                memory_capacity=item.status.capacity.get("memory", "unavailable") if item.status.capacity else "unavailable",
                cpu_usage=self._usage_percentage(
                    usage.get("cpu"),
                    item.status.capacity.get("cpu") if item.status.capacity else None,
                ),
                memory_usage=self._usage_percentage(
                    usage.get("memory"),
                    item.status.capacity.get("memory") if item.status.capacity else None,
                ),
                conditions=conditions,
                simulated=False,
            ))
        self._touch()
        return nodes

    def namespaces(self) -> list[Namespace]:
        try:
            items = self.clients.core.list_namespace().items
        except ApiException as exc:
            raise PermissionError(self._permission_message(exc)) from exc
        self._touch()
        return [
            Namespace(
                name=item.metadata.name,
                status=item.status.phase or "Unknown",
                simulated=False,
            )
            for item in items
        ]

    def pods(self, namespace: str | None = None, status: str | None = None) -> list[Pod]:
        try:
            pod_list = (
                self.clients.core.list_namespaced_pod(namespace=namespace)
                if namespace
                else self.clients.core.list_pod_for_all_namespaces()
            )
        except ApiException as exc:
            raise PermissionError(self._permission_message(exc)) from exc

        metrics = self._pod_metrics(namespace)
        pods: list[Pod] = []
        for item in pod_list.items:
            pod_status = item.status.phase or "Unknown"
            restart_count = 0
            waiting_reason: str | None = None
            for container_status in item.status.container_statuses or []:
                restart_count += container_status.restart_count or 0
                if container_status.state and container_status.state.waiting:
                    waiting_reason = container_status.state.waiting.reason
            if waiting_reason:
                pod_status = waiting_reason

            owner_name = ""
            owner_kind = ""
            for owner in item.metadata.owner_references or []:
                if owner.controller:
                    owner_name = owner.name
                    owner_kind = owner.kind
            deployment = ""
            if owner_kind == "ReplicaSet":
                try:
                    replica_set = self.clients.apps.read_namespaced_replica_set(owner_name, item.metadata.namespace)
                    for owner in replica_set.metadata.owner_references or []:
                        if owner.controller and owner.kind == "Deployment":
                            deployment = owner.name
                            break
                except ApiException:
                    deployment = ""
            elif owner_kind == "Deployment":
                deployment = owner_name

            metric = metrics.get((item.metadata.namespace, item.metadata.name), {})
            containers = metric.get("containers", [])
            pods.append(Pod(
                name=item.metadata.name,
                namespace=item.metadata.namespace,
                deployment=deployment,
                status=pod_status,
                restart_count=restart_count,
                node=item.spec.node_name or "unassigned",
                cpu=self._format_cpu(self._sum_container_usage(containers, "cpu")),
                memory=self._format_memory(self._sum_container_usage(containers, "memory")),
                simulated=False,
            ))

        if status:
            pods = [pod for pod in pods if pod.status.lower() == status.lower()]
        self._touch()
        return pods

    def _node_metrics(self) -> dict[str, dict[str, Any]]:
        try:
            response = self.clients.custom_objects.list_cluster_custom_object(
                group=METRICS_GROUP,
                version=METRICS_VERSION,
                plural="nodes",
            )
        except ApiException as exc:
            logger.warning(
                "Kubernetes node metrics are unavailable (status=%s): %s",
                exc.status,
                exc.reason,
            )
            return {}

        return {
            item["metadata"]["name"]: item.get("usage", {})
            for item in response.get("items", [])
            if item.get("metadata", {}).get("name")
        }

    def _pod_metrics(self, namespace: str | None) -> dict[tuple[str, str], dict[str, Any]]:
        try:
            if namespace:
                response = self.clients.custom_objects.list_namespaced_custom_object(
                    group=METRICS_GROUP,
                    version=METRICS_VERSION,
                    namespace=namespace,
                    plural="pods",
                )
            else:
                response = self.clients.custom_objects.list_cluster_custom_object(
                    group=METRICS_GROUP,
                    version=METRICS_VERSION,
                    plural="pods",
                )
        except ApiException as exc:
            logger.warning(
                "Kubernetes pod metrics are unavailable (status=%s): %s",
                exc.status,
                exc.reason,
            )
            return {}

        return {
            (item["metadata"]["namespace"], item["metadata"]["name"]): item
            for item in response.get("items", [])
            if item.get("metadata", {}).get("namespace")
            and item.get("metadata", {}).get("name")
        }

    @staticmethod
    def _usage_percentage(usage: str | None, capacity: str | None) -> str | None:
        if usage is None or capacity is None:
            return None
        try:
            usage_value = parse_quantity(usage)
            capacity_value = parse_quantity(capacity)
        except (TypeError, ValueError) as exc:
            logger.warning("Invalid Kubernetes resource quantity: %s", exc)
            return None
        if capacity_value <= 0:
            return None
        return f"{int(usage_value * 100 / capacity_value)}%"

    @staticmethod
    def _sum_container_usage(containers: list[dict[str, Any]], resource: str) -> Decimal | None:
        values: list[Decimal] = []
        for container in containers:
            usage = container.get("usage", {})
            value = usage.get(resource) if isinstance(usage, dict) else None
            if value is None:
                continue
            try:
                values.append(parse_quantity(value))
            except (TypeError, ValueError) as exc:
                logger.warning("Invalid pod %s usage quantity: %s", resource, exc)
        return sum(values, Decimal(0)) if values else None

    @staticmethod
    def _format_cpu(value: Decimal | None) -> str | None:
        if value is None:
            return None
        milli_cores = (value * 1000).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return f"{int(milli_cores)}m"

    @staticmethod
    def _format_memory(value: Decimal | None) -> str | None:
        if value is None:
            return None
        units = (
            ("Gi", Decimal(1024**3)),
            ("Mi", Decimal(1024**2)),
            ("Ki", Decimal(1024)),
        )
        for suffix, divisor in units:
            amount = value / divisor
            if amount >= 1 and amount == amount.to_integral_value():
                return f"{int(amount)}{suffix}"
        return f"{int(value)}B"

    def deployments(self) -> list[Deployment]:
        try:
            items = self.clients.apps.list_deployment_for_all_namespaces().items
        except ApiException as exc:
            raise PermissionError(self._permission_message(exc)) from exc

        deployments: list[Deployment] = []
        for item in items:
            desired = item.spec.replicas or 0
            ready = item.status.ready_replicas or 0
            available = item.status.available_replicas or 0
            status = "Available" if ready == desired and available == desired else "Unavailable"
            deployments.append(Deployment(
                name=item.metadata.name,
                namespace=item.metadata.namespace,
                desired_replicas=desired,
                ready_replicas=ready,
                available_replicas=available,
                status=status,
                simulated=False,
            ))
        self._touch()
        return deployments

    def replica_sets(self) -> list[ReplicaSet]:
        try:
            items = self.clients.apps.list_replica_set_for_all_namespaces().items
        except ApiException as exc:
            raise PermissionError(self._permission_message(exc)) from exc

        replica_sets: list[ReplicaSet] = []
        for item in items:
            deployment = None
            for owner in item.metadata.owner_references or []:
                if owner.controller and owner.kind == "Deployment":
                    deployment = owner.name
                    break
            replica_sets.append(ReplicaSet(
                name=item.metadata.name,
                namespace=item.metadata.namespace,
                deployment=deployment,
                desired_replicas=item.spec.replicas or 0,
                ready_replicas=item.status.ready_replicas or 0,
                simulated=False,
            ))
        self._touch()
        return replica_sets

    def services(self) -> list[Service]:
        try:
            items = self.clients.core.list_service_for_all_namespaces().items
        except ApiException as exc:
            raise PermissionError(self._permission_message(exc)) from exc

        services: list[Service] = []
        for item in items:
            ports = [
                f"{port.port}/{port.protocol or 'TCP'}"
                for port in (item.spec.ports or [])
            ]
            services.append(Service(
                name=item.metadata.name,
                namespace=item.metadata.namespace,
                type=item.spec.type or "ClusterIP",
                cluster_ip=item.spec.cluster_ip,
                ports=ports,
                selector=item.spec.selector or {},
                simulated=False,
            ))
        self._touch()
        return services

    def events(self) -> list[ClusterEvent]:
        try:
            items = self.clients.core.list_event_for_all_namespaces().items
        except ApiException as exc:
            raise PermissionError(self._permission_message(exc)) from exc

        events: list[ClusterEvent] = []
        for item in items:
            event_time = item.last_timestamp or item.event_time or item.metadata.creation_timestamp
            timestamp = event_time or datetime.now(timezone.utc)
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            events.append(ClusterEvent(
                name=item.metadata.name,
                type="Warning" if item.type == "Warning" else "Normal",
                reason=item.reason or "Unknown",
                resource_kind=item.involved_object.kind or "Unknown",
                resource_name=item.involved_object.name or "Unknown",
                namespace=item.metadata.namespace or item.involved_object.namespace or "",
                message=item.message or "",
                timestamp=timestamp,
                simulated=False,
            ))
        events.sort(key=lambda event: event.timestamp, reverse=True)
        self._touch()
        return events

    def overview(self) -> ClusterOverview:
        nodes = self.nodes()
        namespaces = self.namespaces()
        pods = self.pods()
        deployments = self.deployments()
        events = self.events()
        healthy_nodes = sum(node.status == "Ready" for node in nodes)
        unhealthy_pods = sum(pod.status not in {"Running", "Succeeded"} for pod in pods)
        warning_events = sum(event.type == "Warning" for event in events)
        if unhealthy_pods or warning_events:
            health = "Degraded"
        elif healthy_nodes == len(nodes) and nodes:
            health = "Healthy"
        else:
            health = "Unknown"
        return ClusterOverview(
            cluster_health=health,
            total_nodes=len(nodes),
            healthy_nodes=healthy_nodes,
            total_namespaces=len(namespaces),
            total_deployments=len(deployments),
            total_pods=len(pods),
            unhealthy_pods=unhealthy_pods,
            active_alerts=warning_events,
            mode="real",
            simulated=False,
            last_collection=self.last_collection,
        )

    @staticmethod
    def _permission_message(exc: ApiException) -> str:
        if exc.status == 403:
            return "Kubernetes API access denied. Check read-only RBAC permissions."
        return f"Kubernetes API request failed: {exc.reason or exc.status}"

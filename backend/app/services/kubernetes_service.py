from datetime import datetime, timezone
from typing import Any

from kubernetes.client.exceptions import ApiException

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
            nodes.append(Node(
                name=item.metadata.name,
                status="Ready" if ready else "NotReady",
                role=role,
                cpu_capacity=item.status.capacity.get("cpu", "unavailable") if item.status.capacity else "unavailable",
                memory_capacity=item.status.capacity.get("memory", "unavailable") if item.status.capacity else "unavailable",
                cpu_usage=None,
                memory_usage=None,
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

            pods.append(Pod(
                name=item.metadata.name,
                namespace=item.metadata.namespace,
                deployment=deployment,
                status=pod_status,
                restart_count=restart_count,
                node=item.spec.node_name or "unassigned",
                cpu=None,
                memory=None,
                simulated=False,
            ))

        if status:
            pods = [pod for pod in pods if pod.status.lower() == status.lower()]
        self._touch()
        return pods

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

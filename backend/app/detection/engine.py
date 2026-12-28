from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Iterable

from app.schemas.cluster import ClusterEvent, Deployment, Node, Pod
from app.schemas.detection import DetectionAlert, DetectionEvidence


class DetectionEngine:
    def detect(
        self,
        *,
        pods: Iterable[Pod],
        deployments: Iterable[Deployment],
        nodes: Iterable[Node],
        events: Iterable[ClusterEvent],
        simulated: bool,
        active_scenarios: set[str] | None = None,
    ) -> list[DetectionAlert]:
        now = datetime.now(timezone.utc)
        alerts: list[DetectionAlert] = []
        active_scenarios = active_scenarios or set()

        for pod in pods:
            namespace = pod.namespace
            resource = f"{namespace}/{pod.name}"
            if pod.status in {"CrashLoopBackOff", "ImagePullBackOff", "ErrImagePull"}:
                severity = "Critical" if pod.status == "CrashLoopBackOff" else "High"
                alert_rule = "container_image_pull_failure" if "Image" in pod.status or "Err" in pod.status else "pod_crash_loop"
                alerts.append(self._alert(
                    now,
                    alert_rule,
                    severity,
                    f"{pod.status} detected",
                    f"Pod is currently in {pod.status}; repeated restarts or image resolution may prevent normal startup.",
                    namespace,
                    "Pod",
                    pod.name,
                    [
                        DetectionEvidence(source="pod_status", resource=resource, detail=f"status={pod.status}"),
                        DetectionEvidence(source="pod_status", resource=resource, detail=f"restart_count={pod.restart_count}"),
                    ],
                    simulated,
                ))
            if pod.status == "Pending":
                alerts.append(self._alert(
                    now,
                    "pod_pending",
                    "High",
                    "Pod remains Pending",
                    "The pod has not been assigned or started; scheduling capacity or constraints may be blocking placement.",
                    namespace,
                    "Pod",
                    pod.name,
                    [
                        DetectionEvidence(source="pod_status", resource=resource, detail="status=Pending"),
                        DetectionEvidence(source="pod_status", resource=resource, detail="node=unassigned"),
                    ],
                    simulated,
                ))
            if pod.restart_count >= 5:
                alerts.append(self._alert(
                    now,
                    "frequent_restarts",
                    "High",
                    "Frequent container restarts",
                    "The container restart count is elevated. Restarts alone do not prove an application failure.",
                    namespace,
                    "Pod",
                    pod.name,
                    [DetectionEvidence(source="pod_status", resource=resource, detail=f"restart_count={pod.restart_count}")],
                    simulated,
                ))

        for deployment in deployments:
            unavailable = max(deployment.desired_replicas - deployment.available_replicas, 0)
            if unavailable > 0:
                alerts.append(self._alert(
                    now,
                    "deployment_unavailable_replicas",
                    "High",
                    "Deployment has unavailable replicas",
                    f"Desired={deployment.desired_replicas}, available={deployment.available_replicas}, unavailable={unavailable}.",
                    deployment.namespace,
                    "Deployment",
                    deployment.name,
                    [
                        DetectionEvidence(source="deployment_status", resource=f"{deployment.namespace}/{deployment.name}", detail=f"desired={deployment.desired_replicas}; ready={deployment.ready_replicas}; available={deployment.available_replicas}")
                    ],
                    simulated,
                ))

        for node in nodes:
            for condition in node.conditions:
                if condition in {"NodeHasDiskPressure", "NodeHasMemoryPressure", "NodeHasPIDPressure", "NetworkUnavailable"}:
                    alerts.append(self._alert(
                        now,
                        "node_resource_pressure",
                        "Critical" if condition == "NodeHasMemoryPressure" else "High",
                        f"Node condition: {condition}",
                        "The Kubernetes node reports a pressure condition that can affect scheduling and workload health.",
                        "",
                        "Node",
                        node.name,
                        [DetectionEvidence(source="node_conditions", resource=node.name, detail=condition)],
                        simulated,
                    ))

            usage_alerts = self._usage_alerts(node, now, simulated)
            alerts.extend(usage_alerts)

        repeated = Counter(
            (event.reason, event.resource_kind, event.namespace, event.resource_name)
            for event in events
        )
        for (reason, kind, namespace, name), count in repeated.items():
            if count >= 2:
                alerts.append(self._alert(
                    now,
                    "repeated_event_pattern",
                    "Medium",
                    f"Repeated {reason} events",
                    f"{count} matching events were observed for the resource.",
                    namespace,
                    kind,
                    name,
                    [DetectionEvidence(source="kubernetes_events", resource=f"{namespace}/{name}", detail=f"reason={reason}; count={count}")],
                    simulated,
                ))

        if "crashloop" in active_scenarios:
            for pod in pods:
                if pod.name.startswith("payment-api"):
                    continue
        if "high-cpu" in active_scenarios:
            alerts.append(self._alert(now, "high_cpu_usage", "High", "Simulated high CPU utilisation", "The demo scenario reports sustained CPU pressure.", "", "Cluster", "demo-cluster", [DetectionEvidence(source="demo_scenario", resource="demo-cluster", detail="high-cpu scenario active")], True))
        if "high-memory" in active_scenarios:
            alerts.append(self._alert(now, "high_memory_usage", "High", "Simulated high memory utilisation", "The demo scenario reports sustained memory pressure.", "", "Cluster", "demo-cluster", [DetectionEvidence(source="demo_scenario", resource="demo-cluster", detail="high-memory scenario active")], True))
        if "node-pressure" in active_scenarios:
            alerts.append(self._alert(now, "node_resource_pressure", "Critical", "Simulated node resource pressure", "The demo scenario reports disk pressure on a worker node.", "", "Node", "demo-node-c", [DetectionEvidence(source="demo_scenario", resource="demo-node-c", detail="disk pressure scenario active")], True))

        return self._deduplicate(alerts)

    def _usage_alerts(self, node: Node, now: datetime, simulated: bool) -> list[DetectionAlert]:
        alerts: list[DetectionAlert] = []
        if node.cpu_usage:
            percentage = self._percentage(node.cpu_usage)
            if percentage is not None and percentage >= 85:
                alerts.append(self._alert(now, "high_cpu_usage", "High", "High node CPU usage", "CPU usage exceeds the 85% threshold.", "", "Node", node.name, [DetectionEvidence(source="node_metrics", resource=node.name, detail=f"cpu_usage={node.cpu_usage}")], simulated))
        if node.memory_usage:
            percentage = self._percentage(node.memory_usage)
            if percentage is not None and percentage >= 85:
                alerts.append(self._alert(now, "high_memory_usage", "High", "High node memory usage", "Memory usage exceeds the 85% threshold.", "", "Node", node.name, [DetectionEvidence(source="node_metrics", resource=node.name, detail=f"memory_usage={node.memory_usage}")], simulated))
        return alerts

    @staticmethod
    def _percentage(value: str) -> float | None:
        stripped = value.strip()
        if stripped.endswith("%"):
            try:
                return float(stripped[:-1])
            except ValueError:
                return None
        return None

    def _deduplicate(self, alerts: list[DetectionAlert]) -> list[DetectionAlert]:
        unique: dict[tuple[str, str, str, str], DetectionAlert] = {}
        for alert in alerts:
            key = (alert.rule, alert.resource_kind, alert.namespace, alert.resource_name)
            if key not in unique:
                unique[key] = alert
        return sorted(unique.values(), key=lambda item: (item.severity != "Critical", item.severity, item.resource_name))

    @staticmethod
    def _alert(
        detected_at: datetime,
        rule: str,
        severity: str,
        title: str,
        explanation: str,
        namespace: str,
        resource_kind: str,
        resource_name: str,
        evidence: list[DetectionEvidence],
        simulated: bool,
    ) -> DetectionAlert:
        return DetectionAlert(
            id=f"{rule}-{resource_kind.lower()}-{resource_name}",
            rule=rule,
            severity=severity,
            title=title,
            explanation=explanation,
            namespace=namespace,
            resource_kind=resource_kind,
            resource_name=resource_name,
            evidence=evidence,
            detected_at=detected_at,
            simulated=simulated,
        )

from datetime import datetime, timezone
from typing import Any

from app.schemas.cluster import Deployment, Node, Pod
from app.schemas.detection import DetectionAlert
from app.schemas.investigation import AgentFinding


class InvestigationWorkflow:
    def __init__(self, *, ai_enabled: bool = False) -> None:
        self.ai_enabled = ai_enabled

    def investigate(
        self,
        alert: DetectionAlert,
        *,
        pods: list[Pod],
        deployments: list[Deployment],
        nodes: list[Node],
        events: list[Any],
    ) -> tuple[list[AgentFinding], str, list[str], str]:
        cluster_findings = self._cluster_health(nodes, deployments)
        pod_findings = self._pod_analysis(alert, pods)
        resource_findings = self._resource_analysis(alert, nodes)
        deployment_findings = self._deployment_analysis(alert, deployments)
        findings = [cluster_findings, pod_findings, resource_findings, deployment_findings]

        missing = sorted({
            item
            for finding in findings
            for item in finding.missing_information
        })
        if missing:
            status = "insufficient_evidence"
        else:
            status = "completed"

        summary = self._summary(alert, findings)
        mode = "langgraph" if self._langgraph_available() and self.ai_enabled else "rules"
        return findings, status, missing, mode

    def _cluster_health(self, nodes: list[Node], deployments: list[Deployment]) -> AgentFinding:
        unhealthy_nodes = [node.name for node in nodes if node.status != "Ready"]
        unavailable = [
            f"{deployment.namespace}/{deployment.name}"
            for deployment in deployments
            if deployment.available_replicas < deployment.desired_replicas
        ]
        facts = []
        if unhealthy_nodes:
            facts.append(f"Unhealthy nodes observed: {', '.join(unhealthy_nodes)}.")
        if unavailable:
            facts.append(f"Deployments with unavailable replicas: {', '.join(unavailable)}.")
        return AgentFinding(
            agent="Cluster Health Agent",
            status="completed" if facts else "insufficient_evidence",
            facts=facts,
            hypotheses=[],
            missing_information=[] if facts else ["No unhealthy cluster-wide conditions were observed."],
        )

    def _pod_analysis(self, alert: DetectionAlert, pods: list[Pod]) -> AgentFinding:
        matching = [
            pod for pod in pods
            if pod.name == alert.resource_name or pod.namespace == alert.namespace
        ]
        facts = [f"{pod.name}: status={pod.status}, restarts={pod.restart_count}" for pod in matching]
        hypotheses = []
        missing = []
        if alert.rule in {"pod_crash_loop", "container_image_pull_failure"}:
            hypotheses.append("Container startup or image resolution may be preventing normal operation.")
        elif alert.rule == "pod_pending":
            hypotheses.append("Scheduling constraints or insufficient cluster capacity may be preventing placement.")
        else:
            missing.append("Pod-level evidence specific to this alert.")
        if not facts:
            missing.append("Container status and restart history.")
        return AgentFinding(
            agent="Pod Investigation Agent",
            status="completed" if facts else "insufficient_evidence",
            facts=facts,
            hypotheses=hypotheses,
            evidence=alert.evidence,
            missing_information=missing,
        )

    def _resource_analysis(self, alert: DetectionAlert, nodes: list[Node]) -> AgentFinding:
        facts = []
        missing = []
        if alert.rule in {"high_cpu_usage", "high_memory_usage", "node_resource_pressure"}:
            for node in nodes:
                if node.name == alert.resource_name:
                    facts.append(f"{node.name}: CPU={node.cpu_usage or 'unavailable'}, memory={node.memory_usage or 'unavailable'}")
            if not facts:
                facts.append("The alert itself provides node pressure evidence.")
        else:
            missing.append("Current CPU and memory usage are not available for this issue.")
        return AgentFinding(
            agent="Resource Analysis Agent",
            status="completed" if facts else "insufficient_evidence",
            facts=facts,
            hypotheses=["Resource pressure may contribute to scheduling or workload instability."] if facts else [],
            missing_information=missing,
        )

    def _deployment_analysis(self, alert: DetectionAlert, deployments: list[Deployment]) -> AgentFinding:
        matching = [
            deployment for deployment in deployments
            if deployment.name == alert.resource_name or deployment.namespace == alert.namespace
        ]
        facts = [
            f"{deployment.namespace}/{deployment.name}: desired={deployment.desired_replicas}, ready={deployment.ready_replicas}, available={deployment.available_replicas}"
            for deployment in matching
        ]
        missing = []
        if alert.rule == "deployment_unavailable_replicas" and not facts:
            missing.append("Deployment replica and rollout status.")
        if alert.rule != "deployment_unavailable_replicas":
            missing.append("Deployment rollout details are not required for this alert type.")
        return AgentFinding(
            agent="Deployment Analysis Agent",
            status="completed" if facts else "insufficient_evidence",
            facts=facts,
            missing_information=missing,
        )

    @staticmethod
    def _langgraph_available() -> bool:
        try:
            import langgraph  # noqa: F401
            return True
        except ImportError:
            return False

    @staticmethod
    def _summary(alert: DetectionAlert, findings: list[AgentFinding]) -> str:
        supporting = [fact for finding in findings for fact in finding.facts]
        evidence_summary = " ".join(supporting[:3])
        if evidence_summary:
            return f"Investigation of {alert.resource_kind} {alert.resource_name}: {evidence_summary}"
        return f"Investigation of {alert.resource_kind} {alert.resource_name}: insufficient evidence was available."

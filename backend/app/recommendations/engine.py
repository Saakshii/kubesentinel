from app.schemas.detection import DetectionAlert
from app.schemas.recommendation import Recommendation


class RecommendationEngine:
    def generate(self, alert: DetectionAlert, investigation_id: int | None = None) -> dict:
        mapping = {
            "pod_crash_loop": (
                "Inspect container logs and recent application configuration",
                "Crash-loop restarts indicate repeated container startup failures.",
                "Medium",
                [
                    "Confirm logs show the container startup failure is resolved",
                    "Verify the same image and configuration are running",
                    "Do not restart until the underlying failure is understood",
                ],
                "A human operator will have a safer diagnosis and verification plan.",
            ),
            "container_image_pull_failure": (
                "Verify image name, tag, registry access and image pull credentials",
                "The pod status indicates an image pull or image resolution failure.",
                "Medium",
                [
                    "Confirm the image exists in the configured registry",
                    "Verify registry credentials and pull secrets",
                    "Check the pod events and deployment configuration",
                ],
                "Image availability or registry access problems should be identified.",
            ),
            "pod_pending": (
                "Inspect scheduling events and cluster capacity",
                "The pod is Pending and has not reached a running state.",
                "Low",
                [
                    "Review FailedScheduling events",
                    "Compare requests with node allocatable capacity",
                    "Confirm required affinity, taints and selectors",
                ],
                "An operator can identify whether capacity or placement constraints are blocking the pod.",
            ),
            "deployment_unavailable_replicas": (
                "Review the deployment rollout and recent deployment changes",
                "Desired replicas exceed available replicas.",
                "Medium",
                [
                    "Compare rollout status and deployment conditions",
                    "Review recent pod and ReplicaSet events",
                    "Confirm readiness and liveness probe behavior",
                ],
                "Rollout blockers should be visible before a controlled restart or rollback is considered.",
            ),
            "node_resource_pressure": (
                "Inspect node conditions, capacity and workload placement",
                "The node reports pressure that may affect cluster workloads.",
                "High",
                [
                    "Review node conditions and allocatable capacity",
                    "Check for disk, memory or PID pressure",
                    "Verify workloads are not consuming unexpected capacity",
                ],
                "Node pressure is identified and safe remediation can be planned by an operator.",
            ),
            "high_cpu_usage": (
                "Review workload CPU requests, limits and recent utilization",
                "CPU usage exceeds the configured monitoring threshold.",
                "Medium",
                [
                    "Confirm sustained usage instead of a short spike",
                    "Compare usage with requests and limits",
                    "Inspect throttling and autoscaling signals",
                ],
                "CPU configuration or workload behavior can be investigated without changing the cluster.",
            ),
            "high_memory_usage": (
                "Review workload memory requests, limits and recent utilization",
                "Memory usage exceeds the configured monitoring threshold.",
                "Medium",
                [
                    "Confirm sustained usage instead of a short spike",
                    "Compare usage with requests and limits",
                    "Inspect memory growth and possible application leaks",
                ],
                "Memory pressure can be diagnosed without destructive action.",
            ),
        }
        action, reason, risk, verification, outcome = mapping.get(
            alert.rule,
            (
                "Inspect the resource events and recent configuration changes",
                "The alert has evidence but no specialized safe action was identified.",
                "Low",
                [
                    "Review the original Kubernetes events",
                    "Confirm the resource state from the cluster",
                    "Document findings before any operational change",
                ],
                "Additional evidence should improve diagnosis before an operator acts.",
            ),
        )
        return {
            "alert_id": alert.id,
            "investigation_id": investigation_id,
            "action": action,
            "reason": reason,
            "evidence": alert.evidence,
            "expected_outcome": outcome,
            "risk_level": risk,
            "verification_steps": verification,
            "human_review_status": "Pending Review",
            "simulated": alert.simulated,
        }

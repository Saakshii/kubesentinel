from app.recommendations.engine import RecommendationEngine
from app.schemas.detection import DetectionAlert, DetectionEvidence


def test_recommendation_is_safe_and_structured():
    alert = DetectionAlert(
        id="pod_crash_loop-pod-payment-api",
        rule="pod_crash_loop",
        severity="Critical",
        title="CrashLoopBackOff detected",
        explanation="The pod is restarting.",
        namespace="payments",
        resource_kind="Pod",
        resource_name="payment-api",
        evidence=[
            DetectionEvidence(
                source="pod_status",
                resource="payments/payment-api",
                detail="status=CrashLoopBackOff",
            )
        ],
        detected_at="2026-12-28T12:00:00Z",
        simulated=True,
    )
    recommendation = RecommendationEngine().generate(alert)
    assert "action" in recommendation
    assert recommendation["risk_level"] == "Medium"
    assert recommendation["human_review_status"] == "Pending Review"
    assert recommendation["verification_steps"]
    assert "delete" not in recommendation["action"].lower()

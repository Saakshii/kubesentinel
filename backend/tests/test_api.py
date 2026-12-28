from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["mode"] == "demo"


def test_cluster_overview_is_explicitly_simulated():
    response = client.get("/api/cluster/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["simulated"] is True
    assert body["mode"] == "demo"
    assert body["total_pods"] > 0


def test_pod_filtering():
    response = client.get("/api/pods", params={"namespace": "payments"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert all(pod["namespace"] == "payments" for pod in body["items"])


def test_demo_scenarios_and_activation():
    scenarios = client.get("/api/demo/scenarios")
    assert scenarios.status_code == 200
    assert scenarios.json()["total"] == 7

    activated = client.post("/api/demo/scenarios/crashloop")
    assert activated.status_code == 200
    assert activated.json()["simulated"] is True
    assert activated.json()["activated"] is True


def test_unknown_demo_scenario():
    response = client.post("/api/demo/scenarios/not-a-scenario")
    assert response.status_code == 404


def test_discovery_endpoints():
    for path in ("api/namespaces", "api/cluster/nodes", "api/pods", "api/deployments", "api/replicasets", "api/services", "api/events"):
        response = client.get(f"/{path}")
        assert response.status_code == 200
        assert "items" in response.json()


def test_detection_alerts_are_structured():
    response = client.get("/api/alerts")
    assert response.status_code == 200
    body = response.json()
    assert body["simulated"] is True
    assert body["total"] >= 1
    alert = body["items"][0]
    assert {"id", "rule", "severity", "title", "evidence", "detected_at"} <= alert.keys()


def test_resource_metrics_expose_unavailable_values():
    response = client.get("/api/resources/nodes")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3


def test_create_and_list_investigation():
    alerts = client.get("/api/alerts").json()
    alert_id = alerts["items"][0]["id"] if alerts["items"] else "manual-test"
    created = client.post(
        "/api/investigations",
        json={
            "alert_id": alert_id,
            "resource_kind": "Pod",
            "resource_name": "payment-api-64d9c",
            "namespace": "payments",
        },
    )
    assert created.status_code == 200
    body = created.json()
    assert body["alert_id"] == alert_id
    assert body["investigation_mode"] in {"rules", "langgraph"}
    assert isinstance(body["findings"], list)

    listed = client.get("/api/investigations")
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1


def test_create_review_and_audit_recommendation():
    alerts = client.get("/api/alerts").json()
    assert alerts["items"]
    alert_id = alerts["items"][0]["id"]

    created = client.post(
        "/api/recommendations",
        json={"alert_id": alert_id, "investigation_id": None},
    )
    assert created.status_code == 200
    recommendation = created.json()
    assert recommendation["human_review_status"] == "Pending Review"
    assert recommendation["risk_level"] in {"Low", "Medium", "High", "Critical"}
    assert recommendation["verification_steps"]

    reviewed = client.post(
        f"/api/recommendations/{recommendation['id']}/review",
        json={"status": "Approved", "reviewer": "test-sre", "note": "Verified evidence"},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["human_review_status"] == "Approved"

    audit = client.get(f"/api/recommendations/{recommendation['id']}/audit")
    assert audit.status_code == 200
    assert audit.json()["total"] == 2


def test_historical_case_search_and_resolution():
    cases = client.get("/api/knowledge/cases")
    assert cases.status_code == 200
    assert cases.json()["total"] >= 3

    search = client.get("/api/knowledge/search", params={"q": "CrashLoopBackOff restart"})
    assert search.status_code == 200
    body = search.json()
    assert body["items"]
    assert body["disclaimer"]
    assert body["items"][0]["confirmed_for_current_failure"] is False

    case_id = body["items"][0]["case"]["id"]
    resolved = client.post(
        f"/api/knowledge/cases/{case_id}/resolution",
        json={"resolution_notes": "Validated resolution in test"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["resolution_notes"] == "Validated resolution in test"

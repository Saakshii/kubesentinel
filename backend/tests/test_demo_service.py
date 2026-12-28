from app.services.demo_service import DemoService


def test_demo_service_preserves_resource_counts():
    service = DemoService()
    assert len(service.nodes()) == 3
    assert len(service.namespaces()) == 4
    assert len(service.deployments()) == 5
    assert len(service.pods()) == 5


def test_pod_status_filter():
    service = DemoService()
    result = service.pods(status="CrashLoopBackOff")
    assert len(result) == 1
    assert result[0].restart_count == 8

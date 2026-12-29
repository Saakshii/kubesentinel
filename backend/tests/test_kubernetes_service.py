from types import SimpleNamespace
from unittest.mock import Mock

from kubernetes.client.exceptions import ApiException
from kubernetes.utils.quantity import parse_quantity

from app.services.kubernetes_service import KubernetesDataService


def test_nodes_include_live_usage_percentages():
    node = SimpleNamespace(
        metadata=SimpleNamespace(name="node-a", labels={}),
        status=SimpleNamespace(
            conditions=[SimpleNamespace(type="Ready", status="True")],
            capacity={"cpu": "8", "memory": "3927708Ki"},
        ),
    )
    clients = SimpleNamespace(
        core=SimpleNamespace(list_node=Mock(return_value=SimpleNamespace(items=[node]))),
        custom_objects=SimpleNamespace(
            list_cluster_custom_object=Mock(return_value={
                "items": [{
                    "metadata": {"name": "node-a"},
                    "usage": {"cpu": "615m", "memory": "838Mi"},
                }],
            }),
        ),
    )

    result = KubernetesDataService(clients).nodes()

    assert result[0].cpu_usage == "7%"
    assert result[0].memory_usage == "21%"


def test_pods_aggregate_container_usage():
    pod = SimpleNamespace(
        metadata=SimpleNamespace(
            name="api-0",
            namespace="default",
            owner_references=[],
        ),
        status=SimpleNamespace(phase="Running", container_statuses=[]),
        spec=SimpleNamespace(node_name="node-a"),
    )
    clients = SimpleNamespace(
        core=SimpleNamespace(
            list_pod_for_all_namespaces=Mock(return_value=SimpleNamespace(items=[pod])),
        ),
        custom_objects=SimpleNamespace(
            list_cluster_custom_object=Mock(return_value={
                "items": [{
                    "metadata": {"name": "api-0", "namespace": "default"},
                    "containers": [
                        {"usage": {"cpu": "100m", "memory": "256Mi"}},
                        {"usage": {"cpu": "50m", "memory": "768Mi"}},
                    ],
                }],
            }),
        ),
    )

    result = KubernetesDataService(clients).pods()

    assert result[0].cpu == "150m"
    assert result[0].memory == "1Gi"


def test_pod_cpu_usage_is_rounded_to_millicores():
    assert KubernetesDataService._format_cpu(parse_quantity("13972829n")) == "14m"


def test_nodes_remain_available_when_metrics_api_is_unavailable():
    node = SimpleNamespace(
        metadata=SimpleNamespace(name="node-a", labels={}),
        status=SimpleNamespace(
            conditions=[SimpleNamespace(type="Ready", status="True")],
            capacity={"cpu": "8", "memory": "32Gi"},
        ),
    )
    clients = SimpleNamespace(
        core=SimpleNamespace(list_node=Mock(return_value=SimpleNamespace(items=[node]))),
        custom_objects=SimpleNamespace(
            list_cluster_custom_object=Mock(
                side_effect=ApiException(status=503, reason="Metrics API unavailable"),
            ),
        ),
    )

    result = KubernetesDataService(clients).nodes()

    assert result[0].cpu_usage is None
    assert result[0].memory_usage is None
    assert result[0].cpu_capacity == "8"

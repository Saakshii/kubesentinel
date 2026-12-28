from unittest.mock import patch

import pytest
from kubernetes.client.exceptions import ApiException

from app.kubernetes.client import KubernetesClientError, create_kubernetes_clients
from app.services.cluster_service import ClusterDataService
from app.core.config import Settings
from app.services.demo_service import DemoService


def test_missing_kubeconfig_falls_back_to_demo():
    settings = Settings(data_mode="real", kubeconfig_path="missing-kubeconfig")
    with patch(
        "app.kubernetes.client.config.load_kube_config",
        side_effect=ApiException(status=404, reason="config not found"),
    ):
        service = ClusterDataService(settings=settings, demo=DemoService()).initialize()

    assert service.active_mode == "demo"
    assert service.fallback_reason
    assert service.demo.overview().simulated is True


def test_kubernetes_client_raises_safe_configuration_error():
    with patch(
        "app.kubernetes.client.config.load_kube_config",
        side_effect=ApiException(status=404, reason="config not found"),
    ):
        with pytest.raises(KubernetesClientError):
            create_kubernetes_clients(kubeconfig_path="missing-kubeconfig")

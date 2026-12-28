from dataclasses import dataclass

from app.core.config import Settings
from app.kubernetes.client import KubernetesClientError, create_kubernetes_clients
from app.services.demo_service import DemoService
from app.services.kubernetes_service import KubernetesDataService


@dataclass
class ClusterDataService:
    settings: Settings
    demo: DemoService
    real: KubernetesDataService | None = None
    active_mode: str = "demo"
    fallback_reason: str | None = None

    def initialize(self) -> "ClusterDataService":
        if self.settings.data_mode.lower() != "real":
            self.active_mode = "demo"
            return self

        try:
            clients = create_kubernetes_clients(
                in_cluster=self.settings.in_cluster,
                kubeconfig_path=self.settings.kubeconfig_path,
                kube_context=self.settings.kube_context,
            )
            self.real = KubernetesDataService(clients)
            self.real.nodes()
            self.active_mode = "real"
            self.fallback_reason = None
        except (KubernetesClientError, PermissionError) as exc:
            self.real = None
            self.active_mode = "demo"
            self.fallback_reason = str(exc)
        return self

    def overview(self):
        if self.active_mode == "real" and self.real:
            try:
                return self.real.overview()
            except PermissionError as exc:
                self._activate_fallback(str(exc))
        return self.demo.overview()

    def nodes(self):
        return self._call("nodes")

    def namespaces(self):
        return self._call("namespaces")

    def pods(self, namespace=None, status=None):
        return self._call("pods", namespace=namespace, status=status)

    def deployments(self):
        return self._call("deployments")

    def replica_sets(self):
        return self._call("replica_sets")

    def services(self):
        return self._call("services")

    def events(self):
        return self._call("events")

    def _call(self, method: str, **kwargs):
        if self.active_mode == "real" and self.real:
            try:
                return getattr(self.real, method)(**kwargs)
            except PermissionError as exc:
                self._activate_fallback(str(exc))
        return getattr(self.demo, method)(**kwargs)

    def _activate_fallback(self, reason: str) -> None:
        self.real = None
        self.active_mode = "demo"
        self.fallback_reason = reason

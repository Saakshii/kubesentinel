from dataclasses import dataclass

from kubernetes import client, config
from kubernetes.client.exceptions import ApiException


@dataclass
class KubernetesClients:
    core: client.CoreV1Api
    apps: client.AppsV1Api
    custom_objects: client.CustomObjectsApi


class KubernetesClientError(RuntimeError):
    pass


def create_kubernetes_clients(
    *,
    in_cluster: bool = False,
    kubeconfig_path: str | None = None,
    kube_context: str | None = None,
) -> KubernetesClients:
    try:
        if in_cluster:
            config.load_incluster_config()
        elif kubeconfig_path:
            config.load_kube_config(
                config_file=kubeconfig_path,
                context=kube_context,
            )
        else:
            config.load_kube_config(context=kube_context)
    except (config.ConfigException, ApiException, OSError) as exc:
        raise KubernetesClientError(f"Unable to configure Kubernetes client: {exc}") from exc

    api_client = client.ApiClient()
    return KubernetesClients(
        core=client.CoreV1Api(api_client),
        apps=client.AppsV1Api(api_client),
        custom_objects=client.CustomObjectsApi(api_client),
    )

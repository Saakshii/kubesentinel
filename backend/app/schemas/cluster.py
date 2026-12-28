from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class Node(BaseModel):
    name: str
    status: str
    role: str
    cpu_capacity: str
    memory_capacity: str
    cpu_usage: str | None = None
    memory_usage: str | None = None
    conditions: list[str] = []
    simulated: bool = True


class Namespace(BaseModel):
    name: str
    status: str
    simulated: bool = True


class Pod(BaseModel):
    name: str
    namespace: str
    deployment: str
    status: str
    restart_count: int
    node: str
    cpu: str | None = None
    memory: str | None = None
    simulated: bool = True


class Deployment(BaseModel):
    name: str
    namespace: str
    desired_replicas: int
    ready_replicas: int
    available_replicas: int
    status: str
    simulated: bool = True


class ReplicaSet(BaseModel):
    name: str
    namespace: str
    deployment: str | None = None
    desired_replicas: int
    ready_replicas: int
    simulated: bool = True


class Service(BaseModel):
    name: str
    namespace: str
    type: str
    cluster_ip: str | None = None
    ports: list[str] = []
    selector: dict[str, str] = {}
    simulated: bool = True


class ClusterEvent(BaseModel):
    name: str
    type: Literal["Normal", "Warning"]
    reason: str
    resource_kind: str
    resource_name: str
    namespace: str
    message: str
    timestamp: datetime
    simulated: bool = True


class ClusterOverview(BaseModel):
    cluster_health: str
    total_nodes: int
    healthy_nodes: int
    total_namespaces: int
    total_deployments: int
    total_pods: int
    unhealthy_pods: int
    active_alerts: int
    mode: str
    simulated: bool
    last_collection: datetime

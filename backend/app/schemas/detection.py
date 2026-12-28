from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


Severity = Literal["Critical", "High", "Medium", "Low", "Informational"]


class DetectionEvidence(BaseModel):
    source: str
    resource: str
    detail: str


class DetectionAlert(BaseModel):
    id: str
    rule: str
    severity: Severity
    title: str
    explanation: str
    namespace: str = ""
    resource_kind: str
    resource_name: str
    evidence: list[DetectionEvidence]
    detected_at: datetime
    simulated: bool

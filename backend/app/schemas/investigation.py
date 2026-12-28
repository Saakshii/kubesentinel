from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.detection import DetectionEvidence


class InvestigationRequest(BaseModel):
    alert_id: str = Field(min_length=1, max_length=300)
    resource_kind: str = Field(default="Unknown", max_length=100)
    resource_name: str = Field(default="Unknown", max_length=200)
    namespace: str = Field(default="", max_length=200)


class AgentFinding(BaseModel):
    agent: str
    status: Literal["completed", "insufficient_evidence", "error"]
    facts: list[str] = []
    hypotheses: list[str] = []
    evidence: list[DetectionEvidence] = []
    missing_information: list[str] = []


class InvestigationResponse(BaseModel):
    id: int
    alert_id: str
    status: Literal["completed", "insufficient_evidence"]
    investigation_mode: Literal["rules", "langgraph"]
    summary: str
    findings: list[AgentFinding]
    missing_information: list[str] = []
    simulated: bool
    created_at: datetime

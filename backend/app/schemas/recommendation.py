from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.detection import DetectionEvidence


RiskLevel = Literal["Low", "Medium", "High", "Critical"]
ReviewStatus = Literal["Pending Review", "Approved", "Rejected"]


class RecommendationCreate(BaseModel):
    alert_id: str = Field(min_length=1, max_length=300)
    investigation_id: int | None = None


class RecommendationReview(BaseModel):
    status: Literal["Approved", "Rejected"]
    reviewer: str = Field(min_length=1, max_length=200)
    note: str = Field(default="", max_length=2000)


class Recommendation(BaseModel):
    id: int
    alert_id: str
    investigation_id: int | None = None
    action: str
    reason: str
    evidence: list[DetectionEvidence]
    expected_outcome: str
    risk_level: RiskLevel
    verification_steps: list[str]
    human_review_status: ReviewStatus
    reviewed_by: str | None = None
    review_note: str | None = None
    simulated: bool
    created_at: datetime
    reviewed_at: datetime | None = None


class AuditEntry(BaseModel):
    id: int
    action: str
    recommendation_id: int
    actor: str
    detail: str
    created_at: datetime

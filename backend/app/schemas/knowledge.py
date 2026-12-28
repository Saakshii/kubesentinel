from datetime import datetime

from pydantic import BaseModel, Field


class HistoricalCaseCreate(BaseModel):
    failure_type: str = Field(min_length=1, max_length=200)
    resource_kind: str = Field(default="Unknown", max_length=100)
    resource_name: str = Field(default="Unknown", max_length=200)
    namespace: str = Field(default="", max_length=200)
    symptoms: str = Field(default="", max_length=4000)
    supporting_events: str = Field(default="", max_length=8000)
    investigation_summary: str = Field(default="", max_length=8000)
    recommendations: str = Field(default="", max_length=8000)
    resolution_notes: str = Field(default="", max_length=8000)
    simulated: bool = True


class HistoricalCase(BaseModel):
    id: int
    failure_type: str
    resource_kind: str
    resource_name: str
    namespace: str
    symptoms: str
    supporting_events: str
    investigation_summary: str
    recommendations: str
    resolution_notes: str
    simulated: bool
    created_at: datetime


class HistoricalMatch(BaseModel):
    case: HistoricalCase
    similarity_score: float
    match_basis: str
    confirmed_for_current_failure: bool = False


class ResolutionUpdate(BaseModel):
    resolution_notes: str = Field(min_length=1, max_length=8000)

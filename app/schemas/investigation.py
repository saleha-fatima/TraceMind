from typing import Literal

from pydantic import BaseModel, Field


class EvidenceClaim(BaseModel):
    claim: str
    evidence_ids: list[str] = Field(min_length=1)


class RootCauseHypothesis(BaseModel):
    description: str
    confidence: Literal["low", "medium", "high"]
    evidence_ids: list[str] = Field(min_length=1)


class RecommendedAction(BaseModel):
    action: str
    priority: Literal["low", "medium", "high"]
    evidence_ids: list[str] = Field(min_length=1)


class InvestigationReport(BaseModel):
    incident_summary: str
    evidence_status: Literal["sufficient", "partial", "insufficient"]
    severity: Literal["low", "medium", "high", "critical", "unknown"]
    observed_findings: list[EvidenceClaim]
    likely_root_cause: RootCauseHypothesis | None
    alternative_causes: list[RootCauseHypothesis]
    recommended_actions: list[RecommendedAction]
    missing_information: list[str]
    limitations: list[str]

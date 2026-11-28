from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class CoverageMetric(BaseModel):
    total_controls: int
    covered_controls: int
    in_review_controls: int
    gap_controls: int
    coverage_percentage: float


class FrameworkCoverage(BaseModel):
    framework_id: UUID
    framework_name: str
    total_controls: int
    covered_controls: int
    coverage_percentage: float


class CoverageReportResponse(BaseModel):
    organization_id: Optional[UUID] = None
    workspace_id: Optional[UUID] = None
    overall: CoverageMetric
    frameworks: list[FrameworkCoverage] = []


class GapItem(BaseModel):
    control_id: UUID
    control_code: str
    title: str
    framework_name: str
    category: Optional[str] = None
    domain: Optional[str] = None
    missing_evidence_summary: str


class GapAnalysisResponse(BaseModel):
    total_gaps: int
    gaps: list[GapItem]

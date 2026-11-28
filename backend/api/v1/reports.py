from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import Principal, get_principal, require_role
from schemas.report import CoverageReportResponse, GapAnalysisResponse
from services.audit_service import record_audit_event
from services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Compliance Reports & Analytics"])


@router.get("/coverage", response_model=CoverageReportResponse)
def get_compliance_coverage(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return ReportService.get_coverage(db, principal)


@router.get("/gaps", response_model=GapAnalysisResponse)
def get_compliance_gaps(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return ReportService.get_gap_analysis(db, principal)


@router.get("/export.md")
def export_report_markdown(
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "REVIEWER"])),
    db: Session = Depends(get_db),
):
    md_content = ReportService.generate_markdown_report(db, principal)
    record_audit_event(
        db=db,
        principal=principal,
        action="Compliance report exported (Markdown)",
        resource_type="report",
    )
    db.commit()
    return Response(
        content=md_content,
        media_type="text/markdown",
        headers={"Content-Disposition": "attachment; filename=docusentinel-compliance-report.md"},
    )


@router.get("/export.json")
def export_report_json(
    principal: Principal = Depends(require_role(["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "REVIEWER"])),
    db: Session = Depends(get_db),
):
    coverage = ReportService.get_coverage(db, principal)
    gaps = ReportService.get_gap_analysis(db, principal)
    record_audit_event(
        db=db,
        principal=principal,
        action="Compliance report exported (JSON)",
        resource_type="report",
    )
    db.commit()
    return {"coverage": coverage.model_dump(), "gaps": gaps.model_dump()}

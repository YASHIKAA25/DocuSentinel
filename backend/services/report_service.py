import logging
from typing import Any
from sqlalchemy.orm import Session

from core.security import Principal
from core.tenant import tenant_scope
from models.control import Control, Framework
from models.evidence import EvidenceMapping
from schemas.report import (
    CoverageMetric,
    CoverageReportResponse,
    FrameworkCoverage,
    GapAnalysisResponse,
    GapItem,
)

logger = logging.getLogger(__name__)


class ReportService:
    """Computes real-time compliance coverage statistics, gap analyses, and defensible audit exports from persisted database records."""

    @classmethod
    def get_coverage(cls, db: Session, principal: Principal) -> CoverageReportResponse:
        controls = db.query(Control).filter(tenant_scope(Control, principal)).all()
        frameworks = db.query(Framework).filter(tenant_scope(Framework, principal)).all()

        total = len(controls)
        if total == 0:
            return CoverageReportResponse(
                overall=CoverageMetric(
                    total_controls=0,
                    covered_controls=0,
                    in_review_controls=0,
                    gap_controls=0,
                    coverage_percentage=0.0,
                ),
                frameworks=[],
            )

        # Mappings
        mappings = db.query(EvidenceMapping).filter(tenant_scope(EvidenceMapping, principal)).all()
        approved_ctrl_ids = {m.control_id for m in mappings if m.status == "Approved"}
        pending_ctrl_ids = {m.control_id for m in mappings if m.status == "Pending Review"}

        covered_count = sum(1 for c in controls if c.id in approved_ctrl_ids)
        pending_count = sum(1 for c in controls if c.id in pending_ctrl_ids and c.id not in approved_ctrl_ids)
        gap_count = total - covered_count
        coverage_pct = round((covered_count / total) * 100, 1)

        overall = CoverageMetric(
            total_controls=total,
            covered_controls=covered_count,
            in_review_controls=pending_count,
            gap_controls=gap_count,
            coverage_percentage=coverage_pct,
        )

        # Per-framework
        fw_coverages: list[FrameworkCoverage] = []
        for fw in frameworks:
            fw_ctrls = [c for c in controls if c.framework_id == fw.id]
            fw_total = len(fw_ctrls)
            fw_covered = sum(1 for c in fw_ctrls if c.id in approved_ctrl_ids)
            fw_pct = round((fw_covered / fw_total) * 100, 1) if fw_total > 0 else 0.0

            fw_coverages.append(
                FrameworkCoverage(
                    framework_id=fw.id,
                    framework_name=fw.name,
                    total_controls=fw_total,
                    covered_controls=fw_covered,
                    coverage_percentage=fw_pct,
                )
            )

        return CoverageReportResponse(overall=overall, frameworks=fw_coverages)

    @classmethod
    def get_gap_analysis(cls, db: Session, principal: Principal) -> GapAnalysisResponse:
        controls = db.query(Control).filter(tenant_scope(Control, principal)).all()
        mappings = db.query(EvidenceMapping).filter(
            tenant_scope(EvidenceMapping, principal), EvidenceMapping.status == "Approved"
        ).all()
        approved_ctrl_ids = {m.control_id for m in mappings}

        framework_map = {
            f.id: f.name
            for f in db.query(Framework).filter(tenant_scope(Framework, principal)).all()
        }

        gaps: list[GapItem] = []
        for ctrl in controls:
            if ctrl.id not in approved_ctrl_ids:
                fw_name = framework_map.get(ctrl.framework_id, "Standard")
                gaps.append(
                    GapItem(
                        control_id=ctrl.id,
                        control_code=ctrl.control_id,
                        title=ctrl.title,
                        framework_name=fw_name,
                        category=ctrl.category,
                        domain=ctrl.domain,
                        missing_evidence_summary=f"No approved evidence mapped. Requires policy or implementation documentation verifying: {ctrl.description[:120]}...",
                    )
                )

        return GapAnalysisResponse(total_gaps=len(gaps), gaps=gaps)

    @classmethod
    def generate_markdown_report(cls, db: Session, principal: Principal) -> str:
        coverage = cls.get_coverage(db, principal)
        gaps = cls.get_gap_analysis(db, principal)
        mappings = db.query(EvidenceMapping).filter(
            tenant_scope(EvidenceMapping, principal), EvidenceMapping.status == "Approved"
        ).all()

        lines = [
            "# DocuSentinel Compliance Readiness & Evidence Report",
            "",
            f"- **Tenant / Organization**: `{principal.organization_id}`",
            f"- **Audited Workspace**: `{principal.workspace_id}`",
            f"- **Overall Coverage**: {coverage.overall.coverage_percentage}% ({coverage.overall.covered_controls}/{coverage.overall.total_controls} controls verified)",
            f"- **Outstanding Gaps**: {coverage.overall.gap_controls}",
            "",
            "## 1. Framework Coverage Breakdown",
            "",
            "| Framework | Total Controls | Approved Evidence | Coverage % |",
            "|---|---|---|---|",
        ]

        for fw in coverage.frameworks:
            lines.append(f"| {fw.framework_name} | {fw.total_controls} | {fw.covered_controls} | {fw.coverage_percentage}% |")

        lines.extend([
            "",
            "## 2. Approved Evidence Mappings",
            "",
            f"Total approved mappings on record: **{len(mappings)}**",
            "",
        ])

        for m in mappings:
            lines.append(f"- **Control ID**: `{m.control_id}` | Document: `{m.document_id}` (v{m.version_id}) | Status: **Approved**")

        lines.extend([
            "",
            "## 3. Compliance Gap Analysis",
            "",
            f"Total identified gaps: **{gaps.total_gaps}**",
            "",
        ])

        for g in gaps.gaps[:20]:
            lines.extend([
                f"### {g.control_code}: {g.title} ({g.framework_name})",
                f"- **Category / Domain**: {g.category or 'General'} / {g.domain or 'Security'}",
                f"- **Missing Requirement**: {g.missing_evidence_summary}",
                "",
            ])

        return "\n".join(lines)

"""Reusable fail-closed SQL scope for organization and workspace owned rows."""

from uuid import UUID

from sqlalchemy import and_, false, or_


def tenant_scope(model, principal):
    """Return a SQL expression limiting ``model`` to the principal's workspace.

    Rows with a null workspace are treated as legacy organization-level rows.
    Demo identifiers are never converted to UUIDs and only match an explicit
    legacy ``tenant_id`` column. Models without compatible ownership columns
    return SQL false, so callers cannot accidentally issue an unscoped query.
    """
    workspace_column = getattr(model, "workspace_id", None)
    organization_column = getattr(model, "organization_id", None)
    tenant_column = getattr(model, "tenant_id", None)

    if principal.workspace_id == "demo-workspace" or principal.organization_id == "demo-org":
        if tenant_column is not None:
            return tenant_column == principal.tenant_id
        return false()

    try:
        organization_id = UUID(str(principal.organization_id))
        workspace_id = UUID(str(principal.workspace_id))
    except (TypeError, ValueError, AttributeError):
        return false()

    clauses = []
    if workspace_column is not None:
        if organization_column is not None:
            clauses.append(and_(workspace_column == workspace_id, organization_column == organization_id))
            clauses.append(and_(workspace_column.is_(None), organization_column == organization_id))
        else:
            clauses.append(workspace_column == workspace_id)

    # Very old document rows may have only tenant_id. Restrict these to rows
    # with no workspace and no organization, so they cannot widen workspace access.
    if tenant_column is not None and workspace_column is not None:
        legacy = and_(tenant_column == str(organization_id), workspace_column.is_(None))
        if organization_column is not None:
            legacy = and_(legacy, organization_column.is_(None))
        clauses.append(legacy)

    return or_(*clauses) if clauses else false()

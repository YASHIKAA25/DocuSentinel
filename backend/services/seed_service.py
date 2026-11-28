import logging
import uuid
from sqlalchemy.orm import Session

from core.config import get_settings
from core.security import hash_password
from models.auth import Organization, OrganizationMembership, User, Workspace, WorkspaceMembership
from models.control import Control, Framework
from models.document import Policy

logger = logging.getLogger(__name__)

# Synthetic non-copyrighted compliance control summaries
SYNTHETIC_FRAMEWORKS = [
    {
        "name": "ISO 27001:2022 (Synthetic)",
        "description": "Synthetic representative controls for ISO/IEC 27001 information security management.",
        "version": "2022",
        "controls": [
            {
                "control_id": "A.5.1",
                "title": "Policies for Information Security",
                "description": "Information security policies and topic-specific policies must be defined, approved by management, published, and acknowledged by relevant personnel.",
                "category": "Organizational",
                "domain": "Governance",
            },
            {
                "control_id": "A.5.23",
                "title": "Information Security in Cloud Services",
                "description": "Processes for acquisition, use, management, and exit from cloud services must be established in accordance with organizational information security requirements.",
                "category": "Organizational",
                "domain": "Supplier Relationships",
            },
            {
                "control_id": "A.8.8",
                "title": "Management of Technical Vulnerabilities",
                "description": "Information about technical vulnerabilities of information systems must be obtained in a timely manner, organization's exposure evaluated, and appropriate measures taken.",
                "category": "Technological",
                "domain": "Operations Security",
            },
        ],
    },
    {
        "name": "SOC 2 Type II (Synthetic)",
        "description": "Synthetic representative trust services criteria for security and confidentiality.",
        "version": "2022",
        "controls": [
            {
                "control_id": "CC6.1",
                "title": "Logical Access Controls & Least Privilege",
                "description": "The entity implements logical access security software, infrastructure, and architectures over protected information assets to protect them from security events.",
                "category": "Common Criteria",
                "domain": "Logical Access",
            },
            {
                "control_id": "CC6.6",
                "title": "Boundary Protection & Network Security",
                "description": "The entity implements logical boundaries and network segmentation to restrict unauthorized traffic and external threats.",
                "category": "Common Criteria",
                "domain": "Network Security",
            },
            {
                "control_id": "CC7.2",
                "title": "Security Incident Monitoring & Response",
                "description": "The entity monitors system components and the operation of controls to identify anomalies, unauthorized actions, and security incidents.",
                "category": "Common Criteria",
                "domain": "Incident Response",
            },
        ],
    },
]


def seed_enterprise_data(db: Session) -> tuple[Organization, Workspace] | tuple[None, None]:
    settings = get_settings()
    if settings.environment.lower() != "development":
        logger.info("Skipping synthetic users and compliance data outside development")
        return None, None

    # 1. Seed or get Primary Admin User
    admin_email = settings.bootstrap_admin_email or "yashikaa2405@gmail.com"
    admin_user = db.query(User).filter(User.email == admin_email).first()
    if not admin_user:
        admin_user = User(
            tenant_id="demo-tenant",
            email=admin_email,
            password_hash=hash_password(settings.bootstrap_admin_password or "yashika"),
            full_name="Yashika (Platform Admin)",
            role="OWNER",
            is_active=True,
            is_superuser=True,
        )
        db.add(admin_user)
        db.flush()
    else:
        # In local development, the configured bootstrap credentials are the
        # source of truth. Existing prototype databases may contain an older
        # hash, which otherwise makes the advertised local admin login fail.
        admin_user.password_hash = hash_password(settings.bootstrap_admin_password or "yashika")
        admin_user.is_active = True

    # 2. Seed Demo Compliance Reviewer
    reviewer = db.query(User).filter(User.email == "elena.garcia@acme.example").first()
    if not reviewer:
        reviewer = User(
            tenant_id="demo-tenant",
            email="elena.garcia@acme.example",
            password_hash=hash_password("demo"),
            full_name="Elena Garcia (Compliance Reviewer)",
            role="REVIEWER",
            is_active=True,
        )
        db.add(reviewer)
        db.flush()
    else:
        # These synthetic accounts are intentionally reset to their documented
        # demo passwords on each development startup.
        reviewer.password_hash = hash_password("demo")
        reviewer.is_active = True

    # 3. Seed Contributor
    contributor = db.query(User).filter(User.email == "contributor@acme.example").first()
    if not contributor:
        contributor = User(
            tenant_id="demo-tenant",
            email="contributor@acme.example",
            password_hash=hash_password("demo"),
            full_name="Alex Smith (Security Contributor)",
            role="CONTRIBUTOR",
            is_active=True,
        )
        db.add(contributor)
        db.flush()
    else:
        contributor.password_hash = hash_password("demo")
        contributor.is_active = True

    # 4. Seed Organization
    org = db.query(Organization).filter(Organization.slug == "acme-corp").first()
    if not org:
        org = Organization(
            name="Acme Corporation",
            slug="acme-corp",
            primary_owner_id=admin_user.id,
        )
        db.add(org)
        db.flush()

    # 5. Seed Workspace
    ws = db.query(Workspace).filter(Workspace.organization_id == org.id, Workspace.slug == "compliance-2026").first()
    if not ws:
        ws = Workspace(
            organization_id=org.id,
            name="Compliance Audit 2026",
            slug="compliance-2026",
            description="Production compliance audit workspace for ISO 27001 and SOC 2 Type II evidence collection.",
        )
        db.add(ws)
        db.flush()

    # Memberships
    for u, r in [(admin_user, "OWNER"), (reviewer, "REVIEWER"), (contributor, "CONTRIBUTOR")]:
        if not db.query(OrganizationMembership).filter(OrganizationMembership.organization_id == org.id, OrganizationMembership.user_id == u.id).first():
            db.add(OrganizationMembership(organization_id=org.id, user_id=u.id, role=r))
        if not db.query(WorkspaceMembership).filter(WorkspaceMembership.workspace_id == ws.id, WorkspaceMembership.user_id == u.id).first():
            db.add(WorkspaceMembership(workspace_id=ws.id, user_id=u.id, role=r))

    # 6. Seed Synthetic Frameworks and Controls
    for fw_data in SYNTHETIC_FRAMEWORKS:
        fw = db.query(Framework).filter(Framework.organization_id == org.id, Framework.name == fw_data["name"]).first()
        if not fw:
            fw = Framework(
                organization_id=org.id,
                workspace_id=ws.id,
                name=fw_data["name"],
                description=fw_data["description"],
                version=fw_data["version"],
            )
            db.add(fw)
            db.flush()

        for c_data in fw_data["controls"]:
            ctrl = db.query(Control).filter(Control.framework_id == fw.id, Control.control_id == c_data["control_id"]).first()
            if not ctrl:
                ctrl = Control(
                    framework_id=fw.id,
                    organization_id=org.id,
                    workspace_id=ws.id,
                    control_id=c_data["control_id"],
                    title=c_data["title"],
                    description=c_data["description"],
                    category=c_data["category"],
                    domain=c_data["domain"],
                )
                db.add(ctrl)

    db.commit()
    return org, ws


# Backward compatible aliases
def seed_default_policies(db: Session, tenant_id: str = "demo-tenant") -> None:
    seed_enterprise_data(db)


def seed_bootstrap_admin(db: Session, tenant_id: str = "demo-tenant") -> None:
    settings = get_settings()
    email = settings.bootstrap_admin_email
    password = settings.bootstrap_admin_password
    if not email or not password:
        raise RuntimeError("BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD are required outside development")

    user = db.query(User).filter(User.email == email).first()
    if user:
        return

    organization_id = uuid.uuid4()
    user = User(
        tenant_id=str(organization_id),
        email=email,
        password_hash=hash_password(password),
        full_name="DocuSentinel Workspace Admin",
        role="OWNER",
        is_active=True,
        is_superuser=True,
    )
    db.add(user)
    db.flush()

    organization = Organization(
        id=organization_id,
        name="My Organization",
        slug=f"organization-{organization_id.hex[:10]}",
        primary_owner_id=user.id,
    )
    db.add(organization)
    db.flush()

    workspace = Workspace(
        organization_id=organization.id,
        name="Primary Workspace",
        slug="primary",
        description="Default workspace created for the bootstrap administrator.",
    )
    db.add(workspace)
    db.flush()
    db.add(OrganizationMembership(organization_id=organization.id, user_id=user.id, role="OWNER"))
    db.add(WorkspaceMembership(workspace_id=workspace.id, user_id=user.id, role="OWNER"))
    db.commit()

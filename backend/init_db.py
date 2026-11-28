from core.database import initialize_database, SessionLocal
from services.seed import seed_default_policies


if __name__ == "__main__":
    initialize_database()
    with SessionLocal() as db:
        seed_default_policies(db)
    print("DocuSentinel database initialized and default policies seeded.")

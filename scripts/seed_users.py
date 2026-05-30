from pathlib import Path
import sys

# Ensure project root is on sys.path for `backend.*` imports when running as script.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import Base, SessionLocal, engine
from backend.models import User


SEED_USERS = [
    {
        "username": "admin",
        "password": "admin123",
        "role": "admin",
        "status": "active",
    },
    {
        "username": "user1",
        "password": "123456",
        "role": "user",
        "status": "active",
    },
]


def seed_users() -> int:
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    created_count = 0
    try:
        for item in SEED_USERS:
            user = db.query(User).filter(User.username == item["username"]).first()
            if user:
                print(
                    f"[SKIP] username={user.username} already exists "
                    f"(id={user.id}, role={user.role}, status={user.status})"
                )
                continue

            new_user = User(
                username=item["username"],
                password=item["password"],
                role=item["role"],
                status=item["status"],
            )
            db.add(new_user)
            db.flush()

            print(
                f"[CREATE] username={new_user.username} "
                f"(id={new_user.id}, role={new_user.role}, status={new_user.status})"
            )
            created_count += 1

        db.commit()
        print(f"[DONE] created={created_count}, skipped={len(SEED_USERS) - created_count}")
        return 0
    except Exception as exc:
        db.rollback()
        print(f"[ERROR] seed failed: {exc}")
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(seed_users())

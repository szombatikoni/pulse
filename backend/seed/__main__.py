"""Belépési pont: `python -m seed` (a backend mappából vagy az api konténerben)."""

from app.core.config import settings
from app.core.db import SessionLocal
from seed.demo import DEMO_PASSWORD, seed_demo_data


def main() -> None:
    admin_password = settings.demo_admin_password
    with SessionLocal() as db:
        for line in seed_demo_data(db, admin_password=admin_password):
            print(line)
    if admin_password:
        # A környezetből jött jelszót nem írjuk ki (a kimenet naplóba kerülhet).
        print(
            f"Kész. Az orvos- és betegfiókok közös jelszava: {DEMO_PASSWORD}; az admin "
            "fiók jelszava a DEMO_ADMIN_PASSWORD környezeti változóból jön (csak a fiók "
            "létrehozásakor érvényes)."
        )
    else:
        print(f"Kész. A demófiókok közös jelszava: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()

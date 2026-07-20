"""Seed the database with a small synthetic dataset for offline demo.

Generates ~30 plausible properties around Tempe, AZ without calling Overpass.
Use this when you want to demo without internet.
"""
from __future__ import annotations

import random
import sys
import uuid
from pathlib import Path

# Allow running from project root or scripts/ dir
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from geoalchemy2.elements import WKTElement  # noqa: E402

from app.db.session import SessionLocal, init_db  # noqa: E402
from app.db.models.property import Property  # noqa: E402
from app.db.models.user import User  # noqa: E402
from app.utils.logging import configure_logging  # noqa: E402


def _bbox_for_tempe() -> tuple[float, float, float, float]:
    return (-111.979, 33.341, -111.899, 33.401)


def main(n: int = 30) -> None:
    configure_logging()
    print("→ Initializing schema (init_db)...")
    init_db()

    db = SessionLocal()
    try:
        # Seed admin user if missing
        if not db.query(User).filter(User.email == "admin@local.dev").first():
            db.add(User(
                email="admin@local.dev",
                full_name="Local Admin",
                password_hash="!",
                role="admin",
            ))
            db.commit()

        min_lng, min_lat, max_lng, max_lat = _bbox_for_tempe()
        rng = random.Random(42)

        existing = db.query(Property).count()
        if existing >= n:
            print(f"✓ Already have {existing} properties. Skipping demo seed.")
            return

        streets = [
            "S Mill Ave", "E Apache Blvd", "S Rural Rd", "E University Dr",
            "W Broadway Rd", "S Priest Dr", "E Baseline Rd", "S McClintock Dr",
        ]
        landuses = ["commercial", "retail", "industrial", "vacant"]
        roads = ["primary", "secondary", "tertiary", "residential"]

        for i in range(n):
            lat = rng.uniform(min_lat, max_lat)
            lng = rng.uniform(min_lng, max_lng)
            parcel = f"demo-{i:04d}-{uuid.uuid4().hex[:6]}"
            prop = Property(
                parcel_id=parcel,
                source="demo",
                address=f"{rng.randint(100, 9999)} {rng.choice(streets)}",
                city="Tempe",
                state="AZ",
                county="Maricopa County",
                zip="85281",
                acreage=round(rng.uniform(0.3, 5.5), 2),
                acreage_m2=round(rng.uniform(1200, 22000), 0),
                road_class=rng.choice(roads),
                landuse=rng.choice(landuses),
                is_corner=rng.random() < 0.25,
                is_signalized=rng.random() < 0.20,
                zoning_code=rng.choice(["C-2", "C-3", "I-1", "PUD", "R-5"]),
                geom=WKTElement(f"POINT({lng} {lat})", srid=4326),
            )
            db.add(prop)
        db.commit()
        print(f"✓ Seeded {n} demo properties.")
    finally:
        db.close()


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=30, help="number of demo properties to seed")
    args = p.parse_args()
    main(args.n)

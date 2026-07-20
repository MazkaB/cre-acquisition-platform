"""Seed rich test data: properties + scores + owners + outreach + campaign + audit logs.

Works on BOTH SQLite (test mode) and Postgres+PostGIS (production).
Detects DATABASE_URL automatically.

Usage:
    DATABASE_URL=sqlite:///./test.db python scripts/seed_test_data.py
"""
from __future__ import annotations

import os
import random
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from geoalchemy2.elements import WKTElement  # noqa: E402

from app.db.base import Base, GeometryType  # noqa: E402
from app.db.session import SessionLocal, init_db, _is_sqlite  # noqa: E402
from app.db.models.agent_run import AgentRun  # noqa: E402
from app.db.models.audit_log import AuditLog  # noqa: E402
from app.db.models.campaign import Campaign  # noqa: E402
from app.db.models.call import Call  # noqa: E402
from app.db.models.outreach import Outreach  # noqa: E402
from app.db.models.owner import Owner  # noqa: E402
from app.db.models.property import Property  # noqa: E402
from app.db.models.scoring_run import PropertyScore, ScoringRun  # noqa: E402
from app.db.models.user import User  # noqa: E402


def _point_wkt(lat: float, lng: float):
    return WKTElement(f"POINT({lng} {lat})", srid=4326)


def main(reset: bool = True) -> None:
    print(f"DATABASE_URL = {os.environ.get('DATABASE_URL', '(default)')}")
    print(f"SQLite mode: {_is_sqlite()}")
    print("→ Initializing schema...")
    init_db()

    db = SessionLocal()
    try:
        if reset:
            print("→ Wiping existing data...")
            for tbl in (
                AgentRun, AuditLog, Call, Outreach, Campaign,
                PropertyScore, ScoringRun, Owner, Property, User,
            ):
                db.query(tbl).delete()
            db.commit()

        # Seed admin user
        if not db.query(User).filter(User.email == "admin@local.dev").first():
            db.add(User(
                email="admin@local.dev",
                full_name="Local Admin",
                password_hash="!",
                role="admin",
            ))
            db.commit()

        # Default campaign
        campaign = Campaign(
            name="Default Acquisition Sequence",
            description="4-step email sequence",
            status="active",
            sequence=[
                {"day": 1, "channel": "email", "template": "initial"},
                {"day": 5, "channel": "email", "template": "followup_1"},
                {"day": 12, "channel": "email", "template": "case_study"},
                {"day": 20, "channel": "email", "template": "breakup"},
            ],
        )
        db.add(campaign)
        db.commit()

        rng = random.Random(123)
        streets = [
            "S Mill Ave", "E Apache Blvd", "S Rural Rd", "E University Dr",
            "W Broadway Rd", "S Priest Dr", "E Baseline Rd", "S McClintock Dr",
            "E Southern Ave", "S College Ave",
        ]
        landuses = ["commercial", "retail", "industrial", "vacant"]
        roads = ["primary", "secondary", "tertiary", "residential", "trunk"]
        statuses = [
            "discovered", "analyzing", "qualified", "contacted",
            "interested", "negotiating",
        ]
        # Tempe, AZ center
        center_lat, center_lng = 33.371, -111.939
        N = 24
        now = datetime.utcnow()

        print(f"→ Seeding {N} properties + scores + owners + outreach...")
        for i in range(N):
            lat = center_lat + rng.uniform(-0.025, 0.025)
            lng = center_lng + rng.uniform(-0.035, 0.035)
            status = statuses[min(i // 4, len(statuses) - 1)]
            prop = Property(
                parcel_id=f"test-{i:04d}-{uuid.uuid4().hex[:6]}",
                source="test",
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
                zoning_raw_text="Retail/commercial zoning; FAR 0.5; 25ft setback",
                status=status,
                geom=_point_wkt(lat, lng),
            )
            db.add(prop)
            db.flush()

            # Score
            acq_score = round(rng.uniform(35, 92), 1)
            sr = ScoringRun(
                name=f"test-{prop.id}",
                config={"weights": "default"},
                started_at=now - timedelta(hours=1),
                finished_at=now,
                model_version="v1",
            )
            db.add(sr)
            db.flush()
            score = PropertyScore(
                property_id=prop.id,
                scoring_run_id=sr.id,
                traffic_score=round(rng.uniform(30, 90), 1),
                visibility_score=round(rng.uniform(30, 90), 1),
                accessibility_score=round(rng.uniform(30, 90), 1),
                corner_value_score=round(rng.uniform(20, 95), 1),
                population_score=round(rng.uniform(40, 80), 1),
                income_score=round(rng.uniform(40, 80), 1),
                competition_score=round(rng.uniform(30, 70), 1),
                development_score=round(rng.uniform(20, 90), 1),
                acquisition_score=acq_score,
                confidence=round(rng.uniform(0.5, 0.9), 2),
                rationale="Test seed score (synthetic distribution).",
                evidence={"note": "test data"},
                model_version="v1",
                scored_at=now,
            )
            db.add(score)

            # Owner
            first = rng.choice(["John", "Mary", "Wei", "Carlos", "Priya", "David", "Susan"])
            last = rng.choice(["Smith", "Patel", "Chen", "Garcia", "Nguyen", "Kim", "Brown"])
            owner = Owner(
                property_id=prop.id,
                owner_name=f"{first} {last}",
                entity_name=f"{last} Holdings LLC",
                registered_agent=f"{first} {last}",
                mailing_address=f"{rng.randint(100, 9999)} {rng.choice(streets)}, Tempe, AZ 85281",
                email=f"{first.lower()}.{last.lower()}@example.com",
                phone=f"(555) {rng.randint(200, 999)}-{rng.randint(1000, 9999)}",
                source="mock",
                simulated=True,
                confidence=round(rng.uniform(0.6, 0.95), 2),
                linkedin=f"https://linkedin.com/in/{first.lower()}-{last.lower()}",
                website=f"https://example-{last.lower()}.com",
                business_size=rng.choice(["small", "mid", "large"]),
                portfolio_notes={"notes": "Test portfolio", "previous_holdings": rng.randint(1, 5)},
                dnc_listed=rng.random() < 0.30,
            )
            db.add(owner)
            db.flush()
            prop.owner_id = owner.id

            # Outreach (mixed statuses)
            if status in ("qualified", "contacted", "interested", "negotiating"):
                status_choices = ["pending_approval", "approved", "exported", "rejected"]
                for day_idx, day in enumerate([1, 5, 12]):
                    if rng.random() < 0.6:
                        o = Outreach(
                            property_id=prop.id,
                            owner_id=owner.id,
                            campaign_id=campaign.id,
                            channel="email",
                            subject=f"Interest in {prop.address}",
                            body=(
                                f"Hello {owner.owner_name},\n\n"
                                f"We noticed your property at {prop.address} and would "
                                f"love to discuss acquisition.\n\n"
                                "Best regards,\nAcquisitions Team\n\n"
                                "(Reply STOP to unsubscribe)"
                            ),
                            status=rng.choice(status_choices) if day == 1 else "pending_approval",
                            sequence_day=day,
                            sequence_index=day_idx,
                        )
                        db.add(o)

            # Audit log entry for non-discovered
            if status != "discovered":
                db.add(AuditLog(
                    user_email="admin@local.dev",
                    action="crm_transition",
                    target_type="property",
                    target_id=str(prop.id),
                    payload={"status": status},
                    note=f"Property moved to {status}",
                ))

            # Some agent runs (so console isn't empty)
            if rng.random() < 0.6:
                for agent_name in rng.sample(
                    ["search", "gis", "satellite", "traffic", "zoning", "scoring",
                     "owner_intel", "email_personalization", "crm", "reporting"], k=rng.randint(1, 4)
                ):
                    db.add(AgentRun(
                        agent_name=agent_name,
                        property_id=prop.id,
                        input={"property_id": str(prop.id)},
                        output={"acquisition_score": acq_score},
                        status="success" if rng.random() > 0.1 else "failed",
                        llm_tokens_in=rng.randint(100, 800),
                        llm_tokens_out=rng.randint(50, 400),
                        cost_usd=round(rng.uniform(0.0001, 0.005), 6),
                        latency_ms=rng.randint(200, 3000),
                        started_at=now - timedelta(minutes=rng.randint(1, 60)),
                        ended_at=now - timedelta(minutes=rng.randint(0, 1)),
                    ))

        # A simulated call for variety
        first_prop = db.query(Property).first()
        if first_prop and first_prop.owner_id:
            db.add(Call(
                property_id=first_prop.id,
                owner_id=first_prop.owner_id,
                transcript="Agent: Hello, this is X from Y. Owner: Yes?",
                summary="Simulated call - requested callback",
                disposition="callback",
                details={"motivated_to_sell": "unknown"},
                simulated=True,
            ))

        db.commit()
        print(f"✓ Seeded {N} properties with scores, owners, outreach, agent runs.")

    finally:
        db.close()


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--no-reset", action="store_true", help="don't wipe existing data first")
    args = p.parse_args()
    main(reset=not args.no_reset)

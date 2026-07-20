"""Run the full acquisition pipeline end-to-end from the CLI.

Usage:
    python scripts/run_pipeline.py --property <UUID>
    python scripts/run_pipeline.py --all --limit 10
    python scripts/run_pipeline.py --discovery --bbox -111.979,33.341,-111.899,33.401
"""
from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select  # noqa: E402

from app.agents.graph import run_discovery_pipeline, run_pipeline_for_property  # noqa: E402
from app.db.models.property import Property  # noqa: E402
from app.db.session import SessionLocal, init_db  # noqa: E402
from app.utils.logging import configure_logging, log  # noqa: E402


def parse_bbox(s: str) -> list[float]:
    parts = [float(x.strip()) for x in s.split(",")]
    if len(parts) != 4:
        raise SystemExit("bbox must have 4 comma-separated values")
    return parts


def run_one(prop_id: str) -> None:
    db = SessionLocal()
    try:
        result = run_pipeline_for_property(prop_id, db)
        scoring = result.get("scoring", {}) or {}
        print(f"  ✓ Property {prop_id}: score={scoring.get('acquisition_score')}, "
              f"errors={len(result.get('errors', []))}, "
              f"trace={len(result.get('trace', []))} agents")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--property", type=str, help="single property UUID")
    parser.add_argument("--all", action="store_true", help="run on all properties")
    parser.add_argument("--limit", type=int, default=10, help="max properties for --all")
    parser.add_argument("--discovery", action="store_true", help="run discovery (Overpass)")
    parser.add_argument("--bbox", type=str, default="-111.979,33.341,-111.899,33.401")
    args = parser.parse_args()

    configure_logging()
    print("→ Ensuring schema...")
    init_db()

    if args.discovery:
        bbox = parse_bbox(args.bbox)
        db = SessionLocal()
        try:
            result = run_discovery_pipeline(bbox, db)
            print(f"✓ Discovery: {len(result.get('candidates', []))} candidates")
        finally:
            db.close()
        return

    if args.property:
        run_one(args.property)
        return

    if args.all:
        db = SessionLocal()
        try:
            stmt = select(Property).limit(args.limit)
            props = db.execute(stmt).scalars().all()
            print(f"→ Running pipeline on {len(props)} properties...")
            for p in props:
                try:
                    run_one(str(p.id))
                except Exception as exc:
                    log.error("pipeline.property_failed", property_id=str(p.id), error=str(exc))
                    print(f"  ✗ Property {p.id} failed: {exc}")
        finally:
            db.close()
        return

    parser.print_help()


if __name__ == "__main__":
    main()

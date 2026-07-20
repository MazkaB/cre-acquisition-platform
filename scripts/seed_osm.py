"""Seed the database with REAL OpenStreetMap data via Overpass.

Usage:
    python scripts/seed_osm.py
    python scripts/seed_osm.py --bbox -111.979,33.341,-111.899,33.401

Requires a working Overpass endpoint (no API key).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.db.session import SessionLocal, init_db  # noqa: E402
from app.services.osm import fetch_candidates_overpass  # noqa: E402
from app.utils.logging import configure_logging  # noqa: E402


def parse_bbox(s: str) -> list[float]:
    parts = [float(x.strip()) for x in s.split(",")]
    if len(parts) != 4:
        raise SystemExit("bbox must have 4 comma-separated values")
    return parts


def main(bbox: list[float]) -> None:
    configure_logging()
    print("→ Initializing schema...")
    init_db()
    print(f"→ Fetching OSM data for bbox={bbox} ...")
    db = SessionLocal()
    try:
        candidates = fetch_candidates_overpass(bbox, db)
        print(f"✓ Discovered + persisted {len(candidates)} candidate properties.")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--bbox",
        type=str,
        default="-111.979,33.341,-111.899,33.401",
        help="bbox: min_lng,min_lat,max_lng,max_lat (default: Tempe AZ)",
    )
    args = parser.parse_args()
    main(parse_bbox(args.bbox))

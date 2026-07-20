"""Geo helpers around PostGIS (with SQLite fallback for tests)."""
from __future__ import annotations

import re
import uuid
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models.property import Property
from app.db.models.scoring_run import PropertyScore


def _is_sqlite() -> bool:
    return settings.database_url.startswith("sqlite")


def _parse_wkt_point(value: Any) -> tuple[float, float] | None:
    """Extract (lat, lng) from a WKT/WKTElement POINT string."""
    if value is None:
        return None
    desc = getattr(value, "desc", None) or str(value)
    m = re.search(r"POINT\s*\(\s*([-\d.]+)\s+([-\d.]+)\s*\)", desc, re.IGNORECASE)
    if not m:
        return None
    lng = float(m.group(1))
    lat = float(m.group(2))
    return lat, lng


def get_lat_lng(db: Session, property_id: uuid.UUID) -> tuple[float, float] | None:
    if _is_sqlite():
        prop = db.get(Property, property_id)
        if not prop:
            return None
        return _parse_wkt_point(prop.geom)
    row = db.execute(
        text("SELECT ST_Y(geom) lat, ST_X(geom) lng FROM properties WHERE id = :id"),
        {"id": str(property_id)},
    ).first()
    if not row:
        return None
    return float(row.lat), float(row.lng)


def latest_score(db: Session, property_id: uuid.UUID) -> PropertyScore | None:
    return (
        db.query(PropertyScore)
        .filter(PropertyScore.property_id == property_id)
        .order_by(PropertyScore.scored_at.desc())
        .first()
    )


def heatmap_geojson(db: Session, limit: int = 500) -> dict[str, Any]:
    """Return GeoJSON FeatureCollection weighted by acquisition_score."""
    if _is_sqlite():
        # Pure-Python path
        stmt = select(Property).limit(limit)
        props = db.execute(stmt).scalars().all()
        features = []
        for p in props:
            ll = _parse_wkt_point(p.geom)
            if not ll:
                continue
            lat, lng = ll
            score = latest_score(db, p.id)
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "id": str(p.id),
                    "parcel_id": p.parcel_id,
                    "address": p.address,
                    "acquisition_score": score.acquisition_score if score else None,
                    "confidence": score.confidence if score else None,
                },
            })
        # Sort by score desc, None last
        features.sort(
            key=lambda f: f["properties"]["acquisition_score"]
            if f["properties"]["acquisition_score"] is not None
            else -1,
            reverse=True,
        )
        return {"type": "FeatureCollection", "features": features}

    sql = text(
        """
        SELECT p.id, p.parcel_id, p.address, ST_Y(p.geom) lat, ST_X(p.geom) lng,
               s.acquisition_score, s.confidence
        FROM properties p
        LEFT JOIN LATERAL (
          SELECT acquisition_score, confidence
          FROM property_scores
          WHERE property_id = p.id
          ORDER BY scored_at DESC
          LIMIT 1
        ) s ON TRUE
        WHERE p.geom IS NOT NULL
        ORDER BY COALESCE(s.acquisition_score, 0) DESC
        LIMIT :limit
        """
    )
    rows = db.execute(sql, {"limit": limit}).fetchall()
    features = []
    for r in rows:
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [r.lng, r.lat]},
            "properties": {
                "id": str(r.id),
                "parcel_id": r.parcel_id,
                "address": r.address,
                "acquisition_score": float(r.acquisition_score) if r.acquisition_score is not None else None,
                "confidence": float(r.confidence) if r.confidence is not None else None,
            },
        })
    return {"type": "FeatureCollection", "features": features}

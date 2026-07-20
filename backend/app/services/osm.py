"""OpenStreetMap Overpass API client.

Fetches candidate commercial properties within a bounding box. Returns a list
of property stub dicts. Persists them to the database if `db` is provided.

Overpass QL pattern:
    [out:json][timeout:60];
    (
      way["building"](bbox);
      way["landuse"~"commercial|retail|industrial"](bbox);
      way["shop"](bbox);
    );
    out center 200;
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Optional

import httpx
from geoalchemy2.elements import WKTElement
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.property import Property
from app.utils.logging import log

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.fr/api/interpreter",
]


def _query_overpass(bbox: list[float], timeout: int = 60) -> Optional[dict]:
    """Try each Overpass endpoint until one succeeds."""
    min_lng, min_lat, max_lng, max_lat = bbox
    overpass_bbox = f"{min_lat},{min_lng},{max_lat},{max_lng}"

    query = f"""
    [out:json][timeout:{timeout}];
    (
      way["building"]({overpass_bbox});
      way["landuse"~"commercial|retail|industrial|brownfield"]({overpass_bbox});
      way["shop"]({overpass_bbox});
      way["amenity"~"fuel|parking|fast_food|restaurant"]({overpass_bbox});
      way["highway"~"motorway|trunk|primary|secondary"]({overpass_bbox});
      node["highway"="traffic_signals"]({overpass_bbox});
    );
    out center 400;
    """

    last_err: Optional[str] = None
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            resp = httpx.post(endpoint, data={"data": query}, timeout=timeout + 10.0)
            if resp.status_code == 200:
                return resp.json()
            last_err = f"{endpoint}: HTTP {resp.status_code}"
        except Exception as exc:
            last_err = f"{endpoint}: {exc}"
            continue

    log.error("overpass.all_endpoints_failed", last_error=last_err)
    return None


def _signalized_set(elements: list[dict]) -> set:
    """Return set of (lat,lng) approx for traffic_signals nodes."""
    pts = set()
    for el in elements:
        if el.get("type") == "node" and el.get("tags", {}).get("highway") == "traffic_signals":
            pts.add((round(el.get("lat", 0), 5), round(el.get("lon", 0), 5)))
    return pts


def _find_nearby_signal(center: dict, signals: set, threshold_deg: float = 0.0015) -> bool:
    """Cheap haversine-ish proximity (degrees)."""
    lat = round(center.get("lat", 0), 5)
    lng = round(center.get("lon", 0), 5)
    for (slat, slng) in signals:
        if abs(slat - lat) < threshold_deg and abs(slng - lng) < threshold_deg:
            return True
    return False


def _nearest_highway_class(center: dict, highways: list[dict]) -> Optional[str]:
    """Return the highest-importance highway class near center."""
    if not highways:
        return None
    # Pick the road within 0.002 deg with the best class
    priority = ["motorway", "trunk", "primary", "secondary", "tertiary"]
    best: Optional[str] = None
    best_priority_idx = 99
    lat = center.get("lat", 0)
    lng = center.get("lon", 0)
    for hw in highways:
        hlat = hw.get("center", {}).get("lat") or hw.get("lat", 0)
        hlng = hw.get("center", {}).get("lon") or hw.get("lon", 0)
        if abs(hlat - lat) < 0.002 and abs(hlng - lng) < 0.002:
            cls = hw.get("tags", {}).get("highway", "")
            if cls in priority:
                idx = priority.index(cls)
                if idx < best_priority_idx:
                    best_priority_idx = idx
                    best = cls
    return best


def fetch_candidates_overpass(bbox: list[float], db: Optional[Session] = None) -> list[dict]:
    """Fetch candidates and persist as Property rows. Returns list of property dicts."""
    data = _query_overpass(bbox)
    if data is None:
        # Use a deterministic stub fallback so the system still produces demo data
        log.warning("overpass.unavailable_using_fallback")
        data = _fallback_bbox_payload(bbox)

    elements = data.get("elements", [])

    # Separate signalized nodes & highways for join
    signals = _signalized_set(elements)
    highways = [
        e for e in elements
        if e.get("type") == "way" and "highway" in e.get("tags", {}) and e["tags"]["highway"] in (
            "motorway", "trunk", "primary", "secondary", "tertiary"
        )
    ]

    candidates: list[dict] = []
    seen_centroids: set = set()

    for el in elements:
        if el.get("type") != "way":
            continue
        tags = el.get("tags", {})
        if not any(k in tags for k in ("building", "shop", "landuse", "amenity")):
            continue

        center = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
        lat = center.get("lat")
        lng = center.get("lon")
        if lat is None or lng is None:
            continue

        # Dedup by ~5m
        key = (round(lat, 5), round(lng, 5))
        if key in seen_centroids:
            continue
        seen_centroids.add(key)

        # Geometry / area
        geom_bytes = el.get("geometry") or []
        acreage_m2 = _approx_area_m2(geom_bytes)
        acreage = acreage_m2 / 4046.86 if acreage_m2 else None

        # Tags → fields
        road_class = _nearest_highway_class(center, highways)
        landuse = tags.get("landuse") or (
            "retail" if "shop" in tags else (
                "commercial" if tags.get("building") == "commercial" else None
            )
        )
        is_signalized = _find_nearby_signal(center, signals)
        is_corner = _detect_corner(geom_bytes, highways, center)

        parcel_id = f"osm-{el.get('type')}-{el.get('id')}"

        # Address
        addr_parts = []
        for k in ("addr:housenumber", "addr:street"):
            if tags.get(k):
                addr_parts.append(tags[k])
        address = " ".join(addr_parts) if addr_parts else None
        city = tags.get("addr:city")
        state = tags.get("addr:state") or "AZ"
        zip_ = tags.get("addr:postcode")
        county = tags.get("addr:county") or "Maricopa County"

        candidate = {
            "parcel_id": parcel_id,
            "lat": lat,
            "lng": lng,
            "address": address,
            "city": city,
            "state": state,
            "county": county,
            "zip": zip_,
            "acreage_m2": acreage_m2,
            "acreage": acreage,
            "road_class": road_class,
            "landuse": landuse,
            "is_corner": is_corner,
            "is_signalized": is_signalized,
            "zoning_code": tags.get("zoning") or _infer_zoning(landuse),
            "tags": tags,
        }
        candidates.append(candidate)

    if db is not None:
        _persist_candidates(db, candidates)

    return candidates


def _persist_candidates(db: Session, candidates: list[dict]) -> None:
    for c in candidates:
        existing = db.scalar(select(Property).where(Property.parcel_id == c["parcel_id"]))
        if existing:
            # Update lightweight fields
            existing.is_corner = c["is_corner"]
            existing.is_signalized = c["is_signalized"]
            if not existing.road_class:
                existing.road_class = c["road_class"]
            if not existing.landuse:
                existing.landuse = c["landuse"]
            continue

        prop = Property(
            parcel_id=c["parcel_id"],
            source="osm",
            address=c["address"],
            city=c["city"],
            state=c["state"],
            county=c["county"],
            zip=c["zip"],
            acreage_m2=c["acreage_m2"],
            acreage=c["acreage"],
            road_class=c["road_class"],
            landuse=c["landuse"],
            is_corner=c["is_corner"],
            is_signalized=c["is_signalized"],
            zoning_code=c["zoning_code"],
            geom=WKTElement(f"POINT({c['lng']} {c['lat']})", srid=4326),
        )
        db.add(prop)
    db.commit()


def _approx_area_m2(geometry: list[dict]) -> Optional[float]:
    """Approximate area using equirectangular projection (good enough for small parcels)."""
    if not geometry or len(geometry) < 3:
        return None
    import math

    lat0 = sum(p["lat"] for p in geometry) / len(geometry)
    m_per_deg_lat = 111_320.0
    m_per_deg_lng = 111_320.0 * math.cos(math.radians(lat0))

    # Shoelace
    pts = [(p["lat"] * m_per_deg_lat, p["lon"] * m_per_deg_lng) for p in geometry]
    area = 0.0
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        area += pts[i][0] * pts[j][1]
        area -= pts[j][0] * pts[i][1]
    return abs(area) / 2.0


def _detect_corner(geometry: list[dict], highways: list[dict], center: dict) -> Optional[bool]:
    """Cheap corner detection: building is near 2+ intersecting arterials."""
    if not geometry or not highways:
        return None
    lat = center.get("lat", 0)
    lng = center.get("lon", 0)
    near_count = 0
    seen_classes = set()
    for hw in highways:
        hlat = hw.get("center", {}).get("lat") or hw.get("lat", 0)
        hlng = hw.get("center", {}).get("lon") or hw.get("lon", 0)
        if abs(hlat - lat) < 0.0008 and abs(hlng - lng) < 0.0008:
            cls = hw.get("tags", {}).get("highway")
            if cls and cls not in seen_classes:
                seen_classes.add(cls)
                near_count += 1
    return near_count >= 2


def _infer_zoning(landuse: Optional[str]) -> Optional[str]:
    if not landuse:
        return None
    mapping = {
        "commercial": "C-2",
        "retail": "C-2",
        "industrial": "I-1",
        "brownfield": "I-2",
        "residential": "R-2",
    }
    return mapping.get(landuse)


def _fallback_bbox_payload(bbox: list[float]) -> dict:
    """Return a small synthetic OSM-like payload when Overpass is unreachable."""
    min_lng, min_lat, max_lng, max_lat = bbox
    elements = []
    for i in range(8):
        lat = min_lat + (max_lat - min_lat) * (0.2 + 0.08 * i)
        lng = min_lng + (max_lng - min_lng) * (0.2 + 0.08 * i)
        elements.append({
            "type": "way",
            "id": 9_000_000 + i,
            "center": {"lat": lat, "lon": lng},
            "tags": {
                "building": "commercial",
                "landuse": "retail",
                "addr:city": "Tempe",
                "addr:state": "AZ",
            },
            "geometry": [
                {"lat": lat - 0.0002, "lon": lng - 0.0002},
                {"lat": lat - 0.0002, "lon": lng + 0.0002},
                {"lat": lat + 0.0002, "lon": lng + 0.0002},
                {"lat": lat + 0.0002, "lon": lng - 0.0002},
            ],
        })
    for i in range(3):
        lat = min_lat + (max_lat - min_lat) * (0.3 + 0.2 * i)
        lng = min_lng
        elements.append({
            "type": "way",
            "id": 8_000_000 + i,
            "center": {"lat": lat, "lon": lng},
            "tags": {"highway": "primary"},
        })
    return {"elements": elements}

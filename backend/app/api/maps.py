"""Maps router — heatmap GeoJSON + tile proxy."""
from __future__ import annotations

import hashlib
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.api.deps import AuthDep, DbDep
from app.config import settings
from app.services.geo import heatmap_geojson

router = APIRouter(prefix="/maps", tags=["maps"], dependencies=[AuthDep])

_CACHE_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "tile_cache"
_CACHE_DIR.mkdir(parents=True, exist_ok=True)


@router.get("/heatmap")
def get_heatmap(limit: int = 500, db: Session = DbDep):
    return heatmap_geojson(db, limit=limit)


@router.get("/tiles/{z}/{x}/{y}.png")
def get_tile(z: int, x: int, y: int):
    """Proxy to OSM tile server with on-disk caching.

    Validates slippy-map tile coordinate domain (z in [0,19], x/y in [0, 2^z))
    to prevent abuse and respect OSM tile usage policy.
    """
    if z < 0 or z > 19:
        raise HTTPException(400, "invalid z (must be 0..19)")
    max_idx = 2 ** z
    if x < 0 or x >= max_idx or y < 0 or y >= max_idx:
        raise HTTPException(400, f"invalid x/y for z={z} (must be 0..{max_idx - 1})")

    key = hashlib.md5(f"{z}/{x}/{y}".encode()).hexdigest()
    cached = _CACHE_DIR / f"{key}.png"
    if cached.exists():
        return Response(content=cached.read_bytes(), media_type="image/png")

    subdomain = "abc"[(x + y) % 3]
    url = settings.osm_tile_url.format(s=subdomain, z=z, x=x, y=y)
    try:
        resp = httpx.get(url, timeout=10.0, headers={"User-Agent": "CRE-Platform/1.0"})
        if resp.status_code != 200 or not resp.content:
            raise HTTPException(502, "Tile server error")
        cached.write_bytes(resp.content)
        return Response(content=resp.content, media_type="image/png")
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"Tile fetch failed: {exc}")

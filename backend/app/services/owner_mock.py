"""Deterministic mock owner generator.

Produces plausible owner records. Clearly `simulated=True`. Used when the LLM
is offline OR as the default source for v1.
"""
from __future__ import annotations

import hashlib
import random
from typing import Any

from app.db.models.property import Property

_FIRST_NAMES = [
    "John", "Mary", "Robert", "Patricia", "James", "Linda", "Michael", "Susan",
    "David", "Karen", "Carlos", "Maria", "Wei", "Yan", "Ahmed", "Priya",
]
_LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Chen", "Patel", "Nguyen", "Kim", "Lee", "Anderson", "Thompson",
]
_ENTITY_SUFFIX = ["Holdings LLC", "Properties LLC", "Capital LLC", "Investments LLC", "Realty LLC"]
_STREETS = ["Main St", "Highland Ave", "Central Ave", "Thomas Rd", "Indian School Rd"]
_CITIES = [("Tempe", "AZ", "85281"), ("Phoenix", "AZ", "85012"), ("Scottsdale", "AZ", "85250")]


def _seed_from(parcel_id: str) -> random.Random:
    h = hashlib.md5(parcel_id.encode("utf-8")).hexdigest()
    return random.Random(int(h[:8], 16))


def generate_mock_owner(prop: Property) -> dict[str, Any]:
    """Return a dict matching OwnerIntel agent output schema."""
    rng = _seed_from(prop.parcel_id or str(prop.id))
    first = rng.choice(_FIRST_NAMES)
    last = rng.choice(_LAST_NAMES)
    name = f"{first} {last}"
    entity = f"{last} {rng.choice(_ENTITY_SUFFIX)}"
    agent = f"{rng.choice(_FIRST_NAMES)} {rng.choice(_LAST_NAMES)}"
    city, state, zip_ = rng.choice(_CITIES)
    street_num = rng.randint(100, 9999)
    mailing = f"{street_num} {rng.choice(_STREETS)}, {city}, {state} {zip_}"
    phone = f"({rng.randint(200, 989)}) {rng.randint(200, 989)}-{rng.randint(1000, 9999)}"
    domain = entity.lower().replace(" ", "-").replace(".", "")
    email = f"{first.lower()}.{last.lower()}@{domain}.com"

    return {
        "owner_name": name,
        "entity_name": entity,
        "registered_agent": agent,
        "mailing_address": mailing,
        "email": email,
        "phone": phone,
        "confidence": round(rng.uniform(0.60, 0.92), 2),
    }

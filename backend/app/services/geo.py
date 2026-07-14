"""Coarse location helpers for Discover.

Location safety rule: never store or expose exact coordinates. Callers pass
lat/lng once (opt-in), we reduce it to a short geohash prefix (city/area level)
and a display city string, and only those coarse values are persisted. "Nearby"
compares geohash prefixes rather than computing precise distances.

A minimal, dependency-free geohash encoder is included so Discover works without
PostGIS locally; production can use PostGIS/pg_trgm for scale.
"""

from __future__ import annotations

_BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"

# ~5 chars ≈ 5km cell — deliberately coarse so it reads as "area", not a pin.
CITY_PRECISION = 5


def encode_geohash(lat: float, lng: float, precision: int = CITY_PRECISION) -> str:
    """Encode a coordinate to a geohash string of the given precision."""
    lat_range = [-90.0, 90.0]
    lng_range = [-180.0, 180.0]
    geohash: list[str] = []
    bits = 0
    bit = 0
    even = True

    while len(geohash) < precision:
        if even:
            mid = sum(lng_range) / 2
            if lng > mid:
                bits = (bits << 1) | 1
                lng_range[0] = mid
            else:
                bits <<= 1
                lng_range[1] = mid
        else:
            mid = sum(lat_range) / 2
            if lat > mid:
                bits = (bits << 1) | 1
                lat_range[0] = mid
            else:
                bits <<= 1
                lat_range[1] = mid
        even = not even
        bit += 1
        if bit == 5:
            geohash.append(_BASE32[bits])
            bit = 0
            bits = 0
    return "".join(geohash)


def neighbors_prefix(geohash: str, precision: int = CITY_PRECISION) -> str:
    """Return the coarse prefix used to match 'nearby' users."""
    return geohash[:precision]

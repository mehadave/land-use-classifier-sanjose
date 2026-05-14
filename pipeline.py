"""
Land Use Classifier — San Jose, CA
Fetches OpenStreetMap land use polygons via the Overpass API,
classifies them into 6 categories, and exports a labeled GeoJSON
suitable as AI training data.

Data © OpenStreetMap contributors, ODbL 1.0
"""

import json
import os
import sys
from collections import defaultdict

import requests
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Bounding box: San Jose, CA  (south, west, north, east)
SJ_BBOX = (37.1215, -122.0200, 37.4690, -121.5900)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data", "output")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "sanjose_landuse.geojson")

# Overpass QL — fetch all ways and relations tagged with land use,
# leisure, or aeroway keys within the San Jose bounding box.
OVERPASS_QUERY = """
[out:json][timeout:120];
(
  way["landuse"]({s},{w},{n},{e});
  relation["landuse"]["type"="multipolygon"]({s},{w},{n},{e});
  way["leisure"~"^(park|garden|golf_course|nature_reserve|recreation_ground)$"]({s},{w},{n},{e});
  relation["leisure"~"^(park|garden|golf_course|nature_reserve|recreation_ground)$"]["type"="multipolygon"]({s},{w},{n},{e});
  way["aeroway"~"^(aerodrome|runway|taxiway|apron|terminal)$"]({s},{w},{n},{e});
  relation["aeroway"~"^(aerodrome|runway|taxiway|apron|terminal)$"]["type"="multipolygon"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;
"""

# ---------------------------------------------------------------------------
# Tag → category mapping
# Each entry: (osm_key, osm_value) → (category, confidence)
# confidence 1.0 = direct authoritative tag
# confidence 0.7 = inferred / secondary tag
# ---------------------------------------------------------------------------

TAG_MAP = {
    # Residential
    ("landuse", "residential"): ("residential", 1.0),
    ("landuse", "housing"): ("residential", 0.7),
    ("landuse", "garages"): ("residential", 0.7),

    # Commercial
    ("landuse", "commercial"): ("commercial", 1.0),
    ("landuse", "retail"): ("commercial", 1.0),
    ("landuse", "office"): ("commercial", 0.7),
    ("landuse", "business_park"): ("commercial", 0.7),

    # Industrial
    ("landuse", "industrial"): ("industrial", 1.0),
    ("landuse", "port"): ("industrial", 0.7),
    ("landuse", "quarry"): ("industrial", 0.7),
    ("landuse", "landfill"): ("industrial", 0.7),
    ("landuse", "construction"): ("industrial", 0.7),

    # Green space
    ("landuse", "grass"): ("green_space", 1.0),
    ("landuse", "forest"): ("green_space", 1.0),
    ("landuse", "meadow"): ("green_space", 1.0),
    ("landuse", "orchard"): ("green_space", 1.0),
    ("landuse", "vineyard"): ("green_space", 1.0),
    ("landuse", "farmland"): ("green_space", 0.7),
    ("landuse", "cemetery"): ("green_space", 0.7),
    ("landuse", "village_green"): ("green_space", 1.0),
    ("leisure", "park"): ("green_space", 1.0),
    ("leisure", "garden"): ("green_space", 1.0),
    ("leisure", "golf_course"): ("green_space", 0.7),
    ("leisure", "nature_reserve"): ("green_space", 1.0),
    ("leisure", "recreation_ground"): ("green_space", 0.7),

    # Transportation
    ("landuse", "railway"): ("transportation", 1.0),
    ("landuse", "highway"): ("transportation", 1.0),
    ("landuse", "transportation"): ("transportation", 1.0),
    ("aeroway", "aerodrome"): ("transportation", 1.0),
    ("aeroway", "runway"): ("transportation", 1.0),
    ("aeroway", "taxiway"): ("transportation", 1.0),
    ("aeroway", "apron"): ("transportation", 1.0),
    ("aeroway", "terminal"): ("transportation", 1.0),

    # Mixed use
    ("landuse", "mixed"): ("mixed_use", 1.0),
    ("landuse", "civic_admin"): ("mixed_use", 0.7),
    ("landuse", "institutional"): ("mixed_use", 0.7),
    ("landuse", "education"): ("mixed_use", 0.7),
    ("landuse", "religious"): ("mixed_use", 0.7),
    ("landuse", "health"): ("mixed_use", 0.7),
}


# ---------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------

def fetch_osm_data() -> dict:
    """Download land use elements from the Overpass API."""
    s, w, n, e = SJ_BBOX
    query = OVERPASS_QUERY.format(s=s, w=w, n=n, e=e)

    print("Fetching data from Overpass API …")
    response = requests.post(
        OVERPASS_URL,
        data={"data": query},
        headers={"User-Agent": "land-use-classifier-sanjose/1.0 (geospatial research)"},
        timeout=180,
    )
    response.raise_for_status()
    data = response.json()
    print(f"  Retrieved {len(data['elements'])} raw elements.")
    return data


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------

def classify_feature(tags: dict) -> tuple[str, float] | None:
    """
    Return (category, confidence) for the best matching tag, or None
    if no known land use tag is present.
    Priority: higher confidence wins; among equals, first match in TAG_MAP wins.
    """
    best: tuple[str, float] | None = None
    for (key, value), (category, confidence) in TAG_MAP.items():
        if tags.get(key) == value:
            if best is None or confidence > best[1]:
                best = (category, confidence)
    return best


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def _build_node_index(elements: list[dict]) -> dict[int, tuple[float, float]]:
    """Return a dict of node_id → (lon, lat)."""
    return {
        el["id"]: (el["lon"], el["lat"])
        for el in elements
        if el["type"] == "node"
    }


def _way_coords(way: dict, node_index: dict) -> list[tuple[float, float]] | None:
    """Convert way node refs to (lon, lat) coordinate list, or None if nodes missing."""
    coords = []
    for nid in way.get("nodes", []):
        if nid not in node_index:
            return None
        coords.append(node_index[nid])
    return coords if len(coords) >= 4 else None  # need ≥4 pts for a closed ring


def _make_polygon(coords: list[tuple[float, float]]) -> Polygon | None:
    """Build a Shapely Polygon, returning None if degenerate."""
    try:
        poly = Polygon(coords)
        return poly if poly.is_valid and not poly.is_empty else None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Parse
# ---------------------------------------------------------------------------

def parse_to_geojson(osm_data: dict) -> dict:
    """
    Convert raw Overpass JSON to a GeoJSON FeatureCollection.
    Handles both simple ways and multipolygon relations.
    """
    elements = osm_data["elements"]
    node_index = _build_node_index(elements)

    # Index ways by id for relation assembly
    way_index: dict[int, dict] = {
        el["id"]: el for el in elements if el["type"] == "way"
    }

    features = []
    skipped = 0

    def _make_feature(osm_id: str, tags: dict, geometry_dict: dict) -> dict | None:
        classification = classify_feature(tags)
        if classification is None:
            return None
        category, confidence = classification

        # Compute area in m² using a local equirectangular approximation
        try:
            from shapely.geometry import shape
            geom = shape(geometry_dict)
            # Convert degrees² → m²: 1° lat ≈ 111_320 m, 1° lon ≈ 111_320 * cos(lat)
            import math
            centroid_lat = math.radians(geom.centroid.y)
            lat_m = 111_320.0
            lon_m = 111_320.0 * math.cos(centroid_lat)
            # Scale polygon to meters before computing area
            scaled = Polygon(
                [(x * lon_m, y * lat_m) for x, y in geom.exterior.coords]
            ) if geometry_dict["type"] == "Polygon" else None
            area_m2 = round(scaled.area, 1) if scaled else None
        except Exception:
            area_m2 = None

        return {
            "type": "Feature",
            "geometry": geometry_dict,
            "properties": {
                "osm_id": osm_id,
                "land_use_category": category,
                "confidence": confidence,
                "osm_tags": tags,
                "area_m2": area_m2,
                "source": "OpenStreetMap",
                "license": "ODbL-1.0",
            },
        }

    # Process simple ways
    for el in elements:
        if el["type"] != "way":
            continue
        tags = el.get("tags", {})
        if not tags:
            continue

        coords = _way_coords(el, node_index)
        if coords is None:
            skipped += 1
            continue

        # Ensure ring is closed
        if coords[0] != coords[-1]:
            coords.append(coords[0])

        poly = _make_polygon(coords)
        if poly is None:
            skipped += 1
            continue

        geometry = {"type": "Polygon", "coordinates": [list(coords)]}
        feature = _make_feature(f"way/{el['id']}", tags, geometry)
        if feature:
            features.append(feature)

    # Process multipolygon relations
    for el in elements:
        if el["type"] != "relation":
            continue
        tags = el.get("tags", {})
        if not tags:
            continue

        outer_rings = []
        inner_rings = []

        for member in el.get("members", []):
            if member["type"] != "way":
                continue
            way = way_index.get(member["ref"])
            if way is None:
                continue
            coords = _way_coords(way, node_index)
            if coords is None:
                continue
            if coords[0] != coords[-1]:
                coords.append(coords[0])
            if member.get("role") == "outer":
                outer_rings.append(coords)
            elif member.get("role") == "inner":
                inner_rings.append(coords)

        if not outer_rings:
            skipped += 1
            continue

        # Build geometry: first outer ring + holes
        rings = [outer_rings[0]] + inner_rings
        geometry = {"type": "Polygon", "coordinates": rings}
        feature = _make_feature(f"relation/{el['id']}", tags, geometry)
        if feature:
            features.append(feature)

    print(f"  Parsed {len(features)} classified features ({skipped} skipped — missing nodes or degenerate geometry).")
    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def print_summary(geojson: dict) -> None:
    counts: dict[str, int] = defaultdict(int)
    for f in geojson["features"]:
        counts[f["properties"]["land_use_category"]] += 1

    categories = [
        "residential", "commercial", "industrial",
        "green_space", "transportation", "mixed_use",
    ]
    total = sum(counts.values())

    print("\n── Land Use Summary ─────────────────────────────")
    print(f"{'Category':<20} {'Count':>8}  {'Share':>7}")
    print("─" * 40)
    for cat in categories:
        n = counts.get(cat, 0)
        pct = (n / total * 100) if total else 0
        print(f"{cat:<20} {n:>8}  {pct:>6.1f}%")
    print("─" * 40)
    print(f"{'TOTAL':<20} {total:>8}")
    print()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    try:
        osm_data = fetch_osm_data()
    except requests.RequestException as exc:
        print(f"Error fetching Overpass data: {exc}", file=sys.stderr)
        sys.exit(1)

    geojson = parse_to_geojson(osm_data)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(geojson, f, ensure_ascii=False)

    print(f"\nExported → {OUTPUT_FILE}")
    print_summary(geojson)


if __name__ == "__main__":
    main()

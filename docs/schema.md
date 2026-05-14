# Dataset Schema — San Jose Land Use Classifier

## Overview

Each feature in `data/output/sanjose_landuse.geojson` is a GeoJSON `Feature` with a `Polygon` geometry and the following properties.

---

## Coordinate Reference System

- **CRS:** EPSG:4326 (WGS 84, geographic coordinates)
- **Coordinate order:** `[longitude, latitude]` per GeoJSON spec (RFC 7946)

---

## Properties

| Field | Type | Example | Description |
|---|---|---|---|
| `osm_id` | `string` | `"way/123456"` | OpenStreetMap element identifier, prefixed with `way/` or `relation/` |
| `land_use_category` | `string` | `"residential"` | Classified land use category (see enum below) |
| `confidence` | `float` | `1.0` | Confidence score for the classification (see scale below) |
| `osm_tags` | `object` | `{"landuse": "residential"}` | Original OSM tags as a key-value map |
| `area_m2` | `float` | `14523.7` | Polygon area in square metres, computed via equirectangular approximation |
| `source` | `string` | `"OpenStreetMap"` | Data source identifier |
| `license` | `string` | `"ODbL-1.0"` | Data license — OpenStreetMap data is released under the Open Database License |

---

## `land_use_category` Enum

| Value | Description | Primary OSM Tags |
|---|---|---|
| `residential` | Areas primarily used for housing, including single-family, multi-family, and garages | `landuse=residential`, `landuse=housing` |
| `commercial` | Retail, office, and business areas | `landuse=commercial`, `landuse=retail`, `landuse=office`, `landuse=business_park` |
| `industrial` | Manufacturing, logistics, ports, quarries, landfills, and active construction sites | `landuse=industrial`, `landuse=port`, `landuse=quarry`, `landuse=landfill`, `landuse=construction` |
| `green_space` | Parks, forests, meadows, gardens, golf courses, nature reserves, cemeteries, and farmland | `landuse=grass/forest/meadow/orchard/farmland`, `leisure=park/garden/nature_reserve` |
| `transportation` | Railways, roads, airports, runways, taxiways, and aprons | `landuse=railway/highway`, `aeroway=aerodrome/runway/taxiway/apron/terminal` |
| `mixed_use` | Civic, institutional, educational, religious, and healthcare land uses that typically mix functions | `landuse=mixed`, `landuse=education/religious/health/institutional` |

---

## `confidence` Score

| Value | Meaning |
|---|---|
| `1.0` | Direct, authoritative OSM tag match (e.g., `landuse=residential`) |
| `0.7` | Inferred classification — the tag is a reasonable secondary indicator but not the canonical tag for this category |

---

## Geometry Notes

- All features have `"type": "Polygon"` geometry.
- Multipolygon OSM relations are flattened to their primary outer ring with any inner rings (holes) preserved.
- Features with missing node coordinates or degenerate rings (fewer than 4 points, self-intersecting) are excluded from the output.

---

## Example Feature

```json
{
  "type": "Feature",
  "geometry": {
    "type": "Polygon",
    "coordinates": [[
      [-121.8863, 37.3382],
      [-121.8850, 37.3382],
      [-121.8850, 37.3395],
      [-121.8863, 37.3395],
      [-121.8863, 37.3382]
    ]]
  },
  "properties": {
    "osm_id": "way/987654321",
    "land_use_category": "commercial",
    "confidence": 1.0,
    "osm_tags": {
      "landuse": "retail",
      "name": "Santana Row"
    },
    "area_m2": 48230.5,
    "source": "OpenStreetMap",
    "license": "ODbL-1.0"
  }
}
```

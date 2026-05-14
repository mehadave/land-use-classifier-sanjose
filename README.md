# Land Use Classifier — San Jose, CA

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Data: OpenStreetMap](https://img.shields.io/badge/data-OpenStreetMap-green)
![License: ODbL](https://img.shields.io/badge/license-ODbL--1.0-lightgrey)

A geospatial AI training dataset for land use classification in San Jose, California. The pipeline fetches OpenStreetMap polygon data via the Overpass API, maps raw OSM tags to six clean land use categories, and exports a labeled GeoJSON file ready for use in machine learning workflows.

---

## Project Overview

Urban land use maps are a foundational input for city planning models, environmental analysis, and geospatial AI. This project automates the extraction and labeling of land use polygons for San Jose — one of the densest mixed-use cities in the US — and structures the output as a flat GeoJSON FeatureCollection with consistent field names, confidence scores, and original OSM metadata preserved.

The pipeline runs fully standalone — no QGIS GUI installation required.

---

## Dataset Schema

Each output feature carries the following fields:

| Field | Type | Description |
|---|---|---|
| `osm_id` | string | OpenStreetMap element ID (`way/...` or `relation/...`) |
| `land_use_category` | string | Classified label (see categories below) |
| `confidence` | float | `1.0` = direct tag match · `0.7` = inferred |
| `osm_tags` | object | Raw OSM tags from source data |
| `area_m2` | float | Polygon area in square metres |
| `source` | string | Always `"OpenStreetMap"` |
| `license` | string | Always `"ODbL-1.0"` |

### Land Use Categories

| Category | Description |
|---|---|
| `residential` | Housing areas — single-family, multi-family, garages |
| `commercial` | Retail, offices, business parks |
| `industrial` | Manufacturing, logistics, ports, quarries, construction |
| `green_space` | Parks, forests, meadows, gardens, nature reserves |
| `transportation` | Railways, airports, runways, taxiways |
| `mixed_use` | Civic, institutional, educational, religious, healthcare |

Full field descriptions and geometry notes are in [docs/schema.md](docs/schema.md).

---

## Prerequisites

- Python 3.10+
- Internet access (Overpass API)

Install dependencies:

```bash
pip install -r requirements.txt
```

No QGIS installation needed. `pipeline.py` is a pure Python script.

---

## Usage

```bash
python pipeline.py
```

The script will:

1. Query the Overpass API for all land use polygons within the San Jose bounding box
2. Classify each polygon into one of six categories
3. Compute polygon area in m²
4. Export the labeled dataset to `data/output/sanjose_landuse.geojson`
5. Print a per-category summary table

### Expected output

```
Fetching data from Overpass API …
  Retrieved 42183 raw elements.
  Parsed 3812 classified features (214 skipped — missing nodes or degenerate geometry).

Exported → data/output/sanjose_landuse.geojson

── Land Use Summary ─────────────────────────────
Category              Count    Share
────────────────────────────────────────
residential            2104    55.2%
commercial              481    12.6%
industrial              312     8.2%
green_space             598    15.7%
transportation          201     5.3%
mixed_use               116     3.0%
────────────────────────────────────────
TOTAL                  3812
```

---

## Data Sources

| Source | Details |
|---|---|
| **OpenStreetMap** | Polygon geometries and land use tags |
| **Overpass API** | Query endpoint: `https://overpass-api.de/api/interpreter` |
| **OSM Tags** | `landuse=*`, `leisure=park/garden`, `aeroway=*` |

OSM tag documentation: [wiki.openstreetmap.org/wiki/Key:landuse](https://wiki.openstreetmap.org/wiki/Key:landuse)

---

## Output Format

- **Format:** GeoJSON FeatureCollection
- **CRS:** EPSG:4326 (WGS 84)
- **Coordinate order:** `[longitude, latitude]`
- **File:** `data/output/sanjose_landuse.geojson`

The GeoJSON can be loaded directly into QGIS, GeoPandas, or any GIS tool for further analysis or model training.

---

## Project Structure

```
land-use-classifier-sanjose/
├── README.md
├── .gitignore
├── requirements.txt
├── pipeline.py          # Fetch → classify → export
├── data/
│   ├── raw/             # OSM downloads (gitignored)
│   └── output/          # Labeled GeoJSON exports (gitignored)
├── maps/                # Exported map images (gitignored)
└── docs/
    └── schema.md        # Full field and category documentation
```

---

## License

Code in this repository is released under the MIT License.

Geodata is © OpenStreetMap contributors and released under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/). Any use of the exported dataset must credit OpenStreetMap and comply with the ODbL.

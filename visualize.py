"""
Generates two map outputs from the classified GeoJSON:
  maps/sanjose_landuse.html  — interactive folium map
  maps/sanjose_landuse.png   — static PNG for README / presentations
"""

import json
import os

import folium
import geopandas as gpd
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from shapely.geometry import shape

BASE_DIR = os.path.dirname(__file__)
INPUT_FILE = os.path.join(BASE_DIR, "data", "output", "sanjose_landuse.geojson")
MAPS_DIR = os.path.join(BASE_DIR, "maps")

CATEGORY_COLORS = {
    "residential":    "#E8A87C",
    "commercial":     "#C0392B",
    "industrial":     "#8E44AD",
    "green_space":    "#27AE60",
    "transportation": "#2980B9",
    "mixed_use":      "#F39C12",
}

CATEGORY_LABELS = {
    "residential":    "Residential",
    "commercial":     "Commercial",
    "industrial":     "Industrial",
    "green_space":    "Green Space",
    "transportation": "Transportation",
    "mixed_use":      "Mixed Use",
}


def load_geojson() -> dict:
    with open(INPUT_FILE, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Interactive HTML map (folium)
# ---------------------------------------------------------------------------

def build_interactive(geojson: dict) -> None:
    center = [37.3382, -121.8863]  # downtown San Jose
    m = folium.Map(location=center, zoom_start=12, tiles="CartoDB positron")

    def style_fn(feature):
        cat = feature["properties"].get("land_use_category", "")
        return {
            "fillColor": CATEGORY_COLORS.get(cat, "#999999"),
            "color": "#333333",
            "weight": 0.4,
            "fillOpacity": 0.65,
        }

    folium.GeoJson(
        geojson,
        name="Land Use",
        style_function=style_fn,
        tooltip=folium.GeoJsonTooltip(
            fields=["land_use_category", "confidence", "area_m2", "osm_id"],
            aliases=["Category", "Confidence", "Area (m²)", "OSM ID"],
            localize=True,
        ),
    ).add_to(m)

    # Legend
    legend_html = """
    <div style="position:fixed;bottom:30px;left:30px;z-index:1000;
                background:white;padding:12px 16px;border-radius:8px;
                box-shadow:0 2px 8px rgba(0,0,0,0.25);font-family:sans-serif;font-size:13px">
      <b style="font-size:14px">Land Use</b><br><br>
    """
    for cat, color in CATEGORY_COLORS.items():
        legend_html += (
            f'<span style="display:inline-block;width:14px;height:14px;'
            f'background:{color};border-radius:2px;margin-right:8px;vertical-align:middle"></span>'
            f'{CATEGORY_LABELS[cat]}<br>'
        )
    legend_html += "</div>"
    m.get_root().html.add_child(folium.Element(legend_html))

    folium.LayerControl().add_to(m)

    out = os.path.join(MAPS_DIR, "sanjose_landuse.html")
    m.save(out)
    print(f"Interactive map → {out}")


# ---------------------------------------------------------------------------
# Static PNG (matplotlib + geopandas)
# ---------------------------------------------------------------------------

def build_static(geojson: dict) -> None:
    gdf = gpd.GeoDataFrame.from_features(geojson["features"], crs="EPSG:4326")

    fig, ax = plt.subplots(figsize=(14, 11))
    fig.patch.set_facecolor("#F0F4F8")
    ax.set_facecolor("#D6E8F5")

    for cat, color in CATEGORY_COLORS.items():
        subset = gdf[gdf["land_use_category"] == cat]
        if not subset.empty:
            subset.plot(ax=ax, color=color, edgecolor="#444", linewidth=0.2, alpha=0.75)

    # Legend
    patches = [
        mpatches.Patch(facecolor=color, edgecolor="#444", label=CATEGORY_LABELS[cat])
        for cat, color in CATEGORY_COLORS.items()
    ]
    ax.legend(
        handles=patches,
        loc="lower left",
        fontsize=10,
        title="Land Use Category",
        title_fontsize=11,
        framealpha=0.9,
        edgecolor="#999",
    )

    total = len(gdf)
    ax.set_title(
        f"San Jose, CA — Land Use Classification\n{total:,} labeled polygons · OpenStreetMap",
        fontsize=15,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Longitude", fontsize=10)
    ax.set_ylabel("Latitude", fontsize=10)
    ax.tick_params(labelsize=9)

    plt.tight_layout()
    out = os.path.join(MAPS_DIR, "sanjose_landuse.png")
    plt.savefig(out, dpi=180, bbox_inches="tight")
    plt.close()
    print(f"Static PNG      → {out}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    os.makedirs(MAPS_DIR, exist_ok=True)
    geojson = load_geojson()
    print(f"Loaded {len(geojson['features']):,} features.")
    build_interactive(geojson)
    build_static(geojson)
    print("\nDone.")


if __name__ == "__main__":
    main()

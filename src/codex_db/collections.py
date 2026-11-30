"""Source and scope contracts shared by tools and the browser interface."""

FAOSTAT_SOURCE = "FAOSTAT Crops and Livestock Products, team database snapshot"
SATELLITE_SOURCE = "FAOSTAT Land Cover: satellite-derived land-cover statistics"

COLLECTIONS = {
    "country_agricultural": {
        "title": "Six-country collection",
        "source": FAOSTAT_SOURCE,
        "scope": "Original six-country view only: Argentina, Brazil, Canada, China, India and Kenya.",
        "detail": "Canada, India, China, Kenya, Brazil, and Argentina. Rankings cover this collection. Available years and measurements vary by product.",
        "notes": [
            "Yield in kg/ha is normalized by the view to t/ha.",
            "No satellite data is available through this FAOSTAT QCL view.",
        ],
    },
    "agricultural_data": {
        "title": "All FAOSTAT areas",
        "source": FAOSTAT_SOURCE,
        "scope": "All FAOSTAT areas in the team snapshot, including geographic aggregates.",
        "detail": "This source includes countries and geographic aggregates. Ask for a specific area; an unrestricted ranking can include aggregates.",
        "notes": [
            "Yield in kg/ha is normalized by the view to t/ha.",
            "This view is not a deduplicated global country ranking: composite areas and their components can overlap.",
            "No satellite data is available through this FAOSTAT QCL view.",
        ],
    },
    "normalized_agricultural": {
        "title": "Global reporting areas",
        "source": FAOSTAT_SOURCE,
        "scope": "202 current, non-overlapping FAOSTAT reporting areas matched to the reviewed registry. Geographic totals, historical composites and composite China are excluded; China, mainland and separately reported areas are retained. This is a reporting-area policy, not a sovereignty classification.",
        "detail": "Real FAOSTAT observations in relational country/item/element/fact tables. Geographic aggregates and composite China are excluded to avoid double counting. Includes Nigeria and Colombia. Geographic classification coverage is explicit; unknown areas must not be silently omitted from totals.",
        "columns": {
            "country_code": "text",
            "item_code": "text",
            "element_code": "text",
            "item_type": "text",
            "hemisphere": "text",
            "region": "text",
            "source_flag": "text",
        },
        "notes": [
            "Uses real faostat.country/item/element/observation relationships, separate from historical synthetic public tables.",
            "For global country rankings use this view rather than agricultural_data. Say reporting areas; China is represented by China, mainland and its separately reported components, not composite China.",
            "item_type values are Crop, Livestock, Aggregate and Product. Individual crop harvested-area shares must use item_type='Crop', measurement='Area harvested', unit='ha', and one country/year. Divide by the sum of recorded individual crop areas; disclose missing observations and multiple cropping, not a share of physical national land.",
            "Use hemisphere and region for grouping. Keep Both and Unknown as separate groups; never split or double-count a country's national value across hemispheres. Report unknown classification coverage rather than claiming an exact global hemisphere allocation.",
            "Resolve exact element_code and unit as well as measurement: a label such as Stocks or Yield can have several incompatible units.",
            "Yield in kg/ha is normalized once to t/ha. Source flags are retained; missing source values are not zero.",
            "Relative year ranges end at the latest common observed year for the requested series unless the user specifies another endpoint. Check missing years separately for each country/product.",
            "No satellite data is available through this FAOSTAT QCL view; select the separate satellite collection for land-cover estimates.",
        ],
    },
    "satellite_agricultural": {
        "title": "Satellite land cover",
        "source": SATELLITE_SOURCE,
        "scope": "Eight selected FAO reporting areas, WorldCover 2021, Herbaceous crops only. China retains the source composite reporting area; this is not a global ranking.",
        "detail": "WorldCover 2021 herbaceous-crop land cover for Argentina, Brazil, Canada, China, Colombia, India, Kenya and Nigeria. All eight values are published estimates (flag E). These are land-cover areas, not a named crop's production, yield, or harvested area. China follows the source composite area.",
        "notes": [
            "Every record is FAO flag E: an estimated value. WorldCover 2021 v200 is derived from Sentinel-1/2; original source 1000 ha is converted exactly to ha.",
            "Resolve the exact map product in measurement and land-cover class in product before querying.",
            "Keep map products and land-cover classes separate; they may overlap or use different methods.",
            "Land-cover area is not harvested area: multiple harvests and class definitions differ. Do not infer a named crop, production or yield.",
            "Satellite inputs are precomputed source statistics, not a new image-classification model trained by this application.",
        ],
    },
}


def configured_views(default: str, configured: str | None) -> list[str]:
    """Expose only explicitly configured, known views; never mutate process env."""
    views = list(
        dict.fromkeys(
            view.strip() for view in (configured or default).split(",") if view.strip()
        )
    )
    if not views or any(view not in COLLECTIONS for view in views):
        raise ValueError("Configure known collection names in CODEX_DB_COLLECTIONS.")
    return views

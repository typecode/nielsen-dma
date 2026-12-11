# /// script
# requires-python = ">=3.10"
# dependencies = ["geopandas>=1.0", "shapely>=2.0", "pyogrio", "pandas"]
# ///
"""List the counties whose DMA differs between the 2008-era and 2020-era files.

Each county is placed in a DMA by a point guaranteed to lie inside it, using county
shapes from plotly's public dataset (Census-based, downloaded once into src/.cache/).
A handful of differences can come from the older file's coarser edges rather than a
real reassignment, especially for small counties on a DMA border.

Writes ../county_changes_2008_to_2020.csv and prints a summary.

Run:  uv run compare_eras.py          (or: pip install geopandas && python compare_eras.py)
"""
from pathlib import Path
import urllib.request
import warnings

import geopandas as gpd

warnings.filterwarnings("ignore")
SRC = Path(__file__).resolve().parent
ERA = SRC.parent
ROOT = ERA.parent
COUNTIES_URL = "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json"
CACHE = SRC / ".cache" / "counties-fips.geojson"


def counties() -> gpd.GeoDataFrame:
    if not CACHE.exists():
        CACHE.parent.mkdir(exist_ok=True)
        print(f"Downloading county shapes to {CACHE.relative_to(ROOT)} ...")
        urllib.request.urlretrieve(COUNTIES_URL, CACHE)
    c = gpd.read_file(CACHE).rename(columns={"id": "fips", "NAME": "county", "STATE": "state_fips"})
    c["geometry"] = c.geometry.representative_point()
    return c[["fips", "county", "state_fips", "geometry"]]


def assign(points, dmas, code_col, name_col, suffix):
    d = dmas[[code_col, name_col, "geometry"]].rename(
        columns={code_col: f"dma_code_{suffix}", name_col: f"dma_name_{suffix}"})
    j = gpd.sjoin(points, d, how="left", predicate="within").drop(columns="index_right")
    return j.drop_duplicates("fips")


def main():
    old = gpd.read_file(ROOT / "2008-era" / "nielsen-dma-boundaries.2008.geojson")
    new = gpd.read_file(ERA / "nielsen-dma-boundaries.2020.geojson")
    old["DMA"] = old["DMA"].astype(int)

    c = assign(counties(), old, "DMA", "NAME", "2008")
    c = assign(c, new, "dma_code", "dma_name", "2020")
    both = c[c.dma_code_2008.notna() & c.dma_code_2020.notna()]
    changed = both[both.dma_code_2008.astype(int) != both.dma_code_2020.astype(int)]

    out = ERA / "county_changes_2008_to_2020.csv"
    cols = ["fips", "county", "state_fips", "dma_code_2008", "dma_name_2008", "dma_code_2020", "dma_name_2020"]
    changed[cols].astype({"dma_code_2008": int, "dma_code_2020": int}).sort_values("fips").to_csv(out, index=False)
    print(f"Compared {len(both):,} lower-48 counties; {len(changed)} are in a different DMA.")
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

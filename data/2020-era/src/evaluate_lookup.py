# /// script
# requires-python = ">=3.10"
# dependencies = ["geopandas>=1.0", "shapely>=2.0", "pyogrio", "numpy"]
# ///
"""How accurately does each simplified DMA layer answer "which DMA is this lat/lng in?"

Uses the full-resolution NatDMA shapefile as ground truth and compares:
  - DataBlends' own 1-mile generalized shapefile (src/one-mile-generalized)
  - ../nielsen-dma-boundaries.simplified.2020.geojson  (built by build_geojson.sh)
  - ../nielsen-dma-boundaries.2020.geojson             (built by build_geojson.sh)

Reports, for random points across the lower 48 and for points within 5 km of a DMA
boundary: right DMA / wrong DMA / no DMA / 2+ DMAs, the same with a nearest-DMA
fallback for points that hit nothing, and gap/overlap area between neighbouring DMAs.

Run:  uv run evaluate_lookup.py          (or: pip install geopandas && python evaluate_lookup.py)
Takes a few minutes; most of it is loading the 78 MB shapefile.
"""
from pathlib import Path
import warnings

import geopandas as gpd
import numpy as np
import shapely
from shapely import STRtree

warnings.filterwarnings("ignore")
SRC = Path(__file__).resolve().parent
ERA = SRC.parent
N_POINTS = 100_000
BORDER_KM = 5
rng = np.random.default_rng(42)


def load(path: Path, key: str) -> gpd.GeoDataFrame:
    g = gpd.read_file(path)
    if key == "Key":
        g = g[g.Key != "000"]  # DataBlends' whole-US polygon
    g["code"] = g[key].astype(int)
    g["geometry"] = shapely.make_valid(g.geometry.values)
    return g[["code", "geometry"]].reset_index(drop=True)


def lookup(g: gpd.GeoDataFrame, pts):
    """Return (dma code or -1, number of DMAs hit) for each point."""
    pi, gi = STRtree(g.geometry.values).query(pts, predicate="intersects")
    counts = np.bincount(pi, minlength=len(pts))
    code = np.full(len(pts), -1)
    code[pi] = g.code.values[gi]
    return code, counts


def with_nearest_fallback(g, pts, code, counts):
    code = code.copy()
    miss = np.where(counts == 0)[0]
    if len(miss):
        _, gi = STRtree(g.geometry.values).query_nearest(pts[miss], all_matches=False)
        code[miss] = g.code.values[gi]
    return code


def uniform_points(full, n):
    tree = STRtree(full.geometry.values)
    out = []
    while sum(map(len, out)) < n:
        p = shapely.points(rng.uniform(-125, -66.5, n), rng.uniform(24, 49.5, n))  # lower 48 box
        hit, _ = tree.query(p, predicate="intersects")
        out.append(p[np.unique(hit)])
    return np.concatenate(out)[:n]


def border_points(layer, n, max_km):
    """Points scattered within max_km of any DMA boundary (shared borders and coast)."""
    lines = shapely.get_parts(shapely.union_all(layer.geometry.boundary.values))
    lens = shapely.length(lines)
    idx = rng.choice(len(lines), n, p=lens / lens.sum())
    xy = shapely.get_coordinates(
        shapely.line_interpolate_point(lines[idx], rng.uniform(0, 1, n), normalized=True))
    d, ang = rng.uniform(0, max_km, n) / 111.0, rng.uniform(0, 2 * np.pi, n)
    xy[:, 0] += d * np.cos(ang) / np.cos(np.radians(xy[:, 1]))
    xy[:, 1] += d * np.sin(ang)
    return shapely.points(xy)


def main():
    print("Loading layers...")
    full = load(SRC / "detailed" / "NatDMA.shp", "Key")
    layers = {
        "DataBlends 1-mile": load(SRC / "one-mile-generalized" / "NatDMA1.shp", "Key"),
        "simplified.2020": load(ERA / "nielsen-dma-boundaries.simplified.2020.geojson", "dma_code"),
        "2020 (detailed)": load(ERA / "nielsen-dma-boundaries.2020.geojson", "dma_code"),
    }

    samples = {
        "random points, lower 48": uniform_points(full, N_POINTS),
        f"points within {BORDER_KM} km of a boundary": border_points(
            layers["2020 (detailed)"], N_POINTS, BORDER_KM),
    }
    for label, pts in samples.items():
        truth, tc = lookup(full, pts)
        pts, truth = pts[tc == 1], truth[tc == 1]  # keep points the full-res file assigns
        print(f"\n== {label}: {len(pts):,} points ==")
        print(f"{'layer':20s} {'right':>8s} {'wrong':>8s} {'no DMA':>8s} {'2+ DMAs':>8s}"
              f" {'right w/ nearest fallback':>27s}")
        for name, g in layers.items():
            code, cnt = lookup(g, pts)
            right = ((cnt == 1) & (code == truth)).mean()
            wrong = ((cnt == 1) & (code != truth)).mean()
            fb = (with_nearest_fallback(g, pts, code, cnt) == truth).mean()
            print(f"{name:20s} {right:8.2%} {wrong:8.2%} {(cnt == 0).mean():8.2%}"
                  f" {(cnt > 1).mean():8.2%} {fb:27.2%}")

    print("\n== gaps and overlaps between neighbouring DMAs (km², equal-area projection) ==")
    def holes(u):
        return [shapely.polygons(shapely.get_interior_ring(p, i))
                for p in shapely.get_parts(u) for i in range(shapely.get_num_interior_rings(p))]
    full_holes = sum(map(shapely.area, holes(shapely.union_all(full.to_crs(5070).geometry.values))))
    for name, g in layers.items():
        gg = g.to_crs(5070)
        u = shapely.union_all(gg.geometry.values)
        h = holes(u)
        gap = max(0.0, (sum(map(shapely.area, h)) - full_holes) / 1e6)
        overlap = max(0.0, (gg.geometry.area.sum() - u.area) / 1e6)
        print(f"{name:20s} gaps between DMAs: {gap:7.1f}   overlaps: {overlap:6.1f}")


if __name__ == "__main__":
    main()

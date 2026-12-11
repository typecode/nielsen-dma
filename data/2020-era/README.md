# Nielsen DMA boundaries — 2020-era

All 210 Nielsen DMAs (the current count as of December 2026), including Hawaii and the
parts of Alaska Nielsen measures, with Google Ads metro IDs attached.

| File | Size | Use it for |
|---|---|---|
| `nielsen-dma-boundaries.2020.geojson` | ~17 MB | Server-side lat/lng → DMA lookups; anything that needs accurate borders |
| `nielsen-dma-boundaries.simplified.2020.geojson` | ~2.4 MB | Browser maps and client-side lookups |
| `county_changes_2008_to_2020.csv` | | Counties whose DMA differs from the [2008-era](../2008-era/) file |
| `src/` | | Source shapefiles and the scripts that build/check everything above |

## Source

- DataBlends, "A Useful DMA Shapefile For #Tableau and #Alteryx" (Jan 14, 2021):
  https://datablends.us/2021/01/14/a-useful-dma-shapefile-for-tableau-and-alteryx/
- The post links two shapefiles on Google Drive, both kept in `src/`:
  - `src/detailed/NatDMA.*` — full resolution (~78 MB). **Both GeoJSON files are built from this.**
  - `src/one-mile-generalized/NatDMA1.*` — DataBlends' own 1-mile simplification (~1.6 MB).
    Kept for comparison only; see [Accuracy](#accuracy) for why we don't use it.
- Both shapefiles include an extra whole-US polygon (`Key = 000`) the author added for
  national totals. It's dropped from the GeoJSON.

## How current is it?

- **About the 2020–21 season.** The shapefiles are dated December 2020 and use
  Census boundary-file conventions (`AFFGEOID`). Neither the post nor the files state
  which Nielsen season the DMA definitions come from.
- **Probably still very close to current.** Nielsen builds DMAs from whole counties
  and rarely moves them. As a spot check, the Philadelphia DMA matches an Esri export of
  later (likely ~2024) data: same 18 counties, 98.3% area overlap.
- **Not guaranteed current.** If a lookup has to match a live Nielsen or Google Ads
  buy exactly, check counties on the edges of the markets that matter. The only
  current-season sources are paid: Nielsen's DMA shapefile, Precisely, or Esri Business
  Analyst.

## Properties

Every feature has:

| Field | Example | Notes |
|---|---|---|
| `dma_code` | `501` | Nielsen DMA code (integer) |
| `dma_name` | `"New York NY"` | Nielsen-style name |
| `google_ads_criteria_id` | `200501` | Google Ads "DMA Region" geo target ID = 200000 + `dma_code` |

Google's downloadable geotargets CSV doesn't include DMA regions, so the
200000 + code rule is the way to join Google Ads metro reports to these shapes.

## Accuracy

Simplification in both GeoJSON files is topology-aware (mapshaper): neighbouring DMAs
keep identical shared borders, so there are **no gaps or overlaps between DMAs**. The
only thing that moves is the coastline, which pulls slightly inland.

Results from `src/evaluate_lookup.py`, using the full-resolution shapefile as ground truth.
Points within 5 km of a DMA boundary:

| Layer | Right DMA | Wrong DMA | No DMA | Right, with nearest-DMA fallback | Gaps between DMAs |
|---|---|---|---|---|---|
| `nielsen-dma-boundaries.2020.geojson` | 99.64% | 0.04% | 0.32% | 99.96% | none |
| `nielsen-dma-boundaries.simplified.2020.geojson` | 97.23% | 0.51% | 2.26% | 99.48% | none |
| DataBlends 1-mile (`src/one-mile-generalized`) | 90.41% | 3.74% | 5.85% | 96.24% | 541 km² in 69 slivers |

For random points anywhere in the lower 48, all three are ≥ 99.7% right; the simplified
file is 99.95% and the detailed file is effectively 100%.

## Looking up a lat/lng

1. Find the DMA polygon that contains the point.
2. **If none does, use the nearest DMA.** Almost all misses are just offshore or on the
   simplified coastline (beaches, piers, harbours). Even the full-resolution shapefile
   misses points on the water, because its edges follow the shoreline.
3. Use the detailed file server-side; use the simplified file only where download size
   matters.

## Rebuilding and checking

All paths in the scripts are relative to `src/`, so the parent folder can be moved.

| Script | What it does | Needs |
|---|---|---|
| `src/build_geojson.sh` | Rebuilds both GeoJSON files from `src/detailed/NatDMA.shp` (drops `Key 000`, adds the three properties, sorts by code, simplifies to 15% / 2% of vertices) | Node.js — runs mapshaper 0.8.21 via `npx` |
| `src/evaluate_lookup.py` | Prints the accuracy table above | Python 3.10+ with geopandas (`uv run src/evaluate_lookup.py`, or `pip install geopandas`) |
| `src/compare_eras.py` | Writes `county_changes_2008_to_2020.csv`. Downloads public county shapes once into `src/.cache/` | Same as above |

```sh
./src/build_geojson.sh            # ~1 min
uv run src/evaluate_lookup.py     # ~2 min
uv run src/compare_eras.py        # ~30 s
```

The build is deterministic: rerunning it reproduces the same geometry and properties
as the GeoJSON files here.

## Differences from the 2008-era file

83 lower-48 counties are in a different DMA here than in the [2008-era](../2008-era/)
file (whose boundaries actually date from 2004 or earlier). See
`county_changes_2008_to_2020.csv`. A few may be edge artifacts of the older file's
coarser outlines rather than real reassignments.

## Licensing

DMA boundaries are Nielsen's proprietary data; these files are a third party's
redistribution. Fine for internal analysis and mapping; check with legal before shipping
the boundaries themselves in a public product.

# Nielsen DMA boundaries — 2008-era (boundaries ~2004 or earlier)

`nielsen-dma-boundaries.2008.geojson` — 206 DMA polygons, lower 48 states only.

**Use the [2020-era](../2020-era/) files instead** unless you specifically need this
vintage. This one is kept for reference.

## Source

- Downloaded from:
  https://raw.githubusercontent.com/helenakristina/geopoints_to_markets/refs/heads/master/input/nielsen-dma-markets.geo.json
- Originally GeoCommons overlay #998, "TVB Research Central, U.S. TV Household Estimates
  Designated", published 2008-05-12 (the file's own top-level metadata says so).
  GeoCommons is long gone; this is the same dataset most old D3 DMA maps
  (e.g. `simzou/nielsen-dma`) were built from.
- The attribute data was scraped from TVB's website
  (`tvb.org/rcentral/markettrack/US_HH_by_DMA.asp`) and joined to a DMA shapefile
  whose origin isn't documented.

## How old is it?

The **attributes** and the **boundaries** are different ages.

- **Attributes: 2007–08 season.** The TV-household counts match Nielsen's 2007–08
  estimates (e.g. New York = 7,391,940 TV homes, rank 1). The metadata also says 2007–2008.
- **Boundaries: 2003–04 season or earlier.** Franklin County, PA is drawn inside the
  Washington, DC DMA. Nielsen moved Franklin County to Harrisburg-Lancaster-Lebanon-York
  in its 2004–05 DMA list (released ~Sept 20, 2004, per an FCC filing), so the shapes
  predate that. Nothing in the file pins down how much older they are.

So "2008" is the publication date, not the boundary date.

## Contents

| | |
|---|---|
| Features | 206 (one per DMA, unique codes) |
| Coverage | Lower 48 only — no Anchorage (743), Fairbanks (745), Juneau (747) or Honolulu (744) |
| Size | ~17 MB, ~322k vertices |
| CRS | WGS 84 lon/lat |

Feature properties:

| Field | Example | Notes |
|---|---|---|
| `DMA` | `"500"` | Nielsen DMA code, **stored as a string** |
| `NAME` | `"PORTLAND-AUBURN"` | Upper-case, abbreviated names (e.g. `HARRISBURG-LNCSTR-LEB-YORK`) |
| `Rank` | `76` | 2007–08 market rank (1–210; the 4 missing AK/HI markets keep their ranks) |
| `HHTV` | `407560` | 2007–08 TV households |
| `PUSA` | `0.361` | % of US TV households |
| `id` | `"a624vxtyff6o"` | GeoCommons feature id, meaningless now |

The file also carries GeoCommons metadata keys (`title`, `stats`, `author`, …) at the
top level of the FeatureCollection; most GeoJSON readers ignore them.

## Differences from the 2020-era files

83 lower-48 counties fall in a different DMA in the 2020-era file. They're listed in
[`../2020-era/county_changes_2008_to_2020.csv`](../2020-era/county_changes_2008_to_2020.csv)
(regenerate with `../2020-era/src/compare_eras.py`). A few may be edge artifacts from
this file's coarser outlines rather than real reassignments, but most are real moves —
Franklin County, PA is one of them.

DMAs change slowly — whole counties occasionally move between markets — so this file is
fine for a rough national map, but not for assigning points or counties to DMAs.

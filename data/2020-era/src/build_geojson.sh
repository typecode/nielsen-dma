#!/usr/bin/env bash
# Build the two 2020-era DMA GeoJSON files from the full-resolution NatDMA shapefile.
#
#   ../nielsen-dma-boundaries.2020.geojson             detailed (15% of vertices kept, ~17 MB)
#   ../nielsen-dma-boundaries.simplified.2020.geojson  simplified (2% of vertices kept, ~2.4 MB)
#
# Requires Node.js (npx downloads mapshaper on first run).
# Usage: ./build_geojson.sh        (run from anywhere; paths are relative to this script)
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="$(dirname "$SRC_DIR")"
SHP="$SRC_DIR/detailed/NatDMA.shp"
MAPSHAPER="npx --yes mapshaper@0.8.21"

# mapshaper looks for lower-case sidecar files (.dbf/.shx/.prj). The originals use
# upper-case extensions, which only resolves on case-insensitive filesystems (macOS
# default), so make lower-case copies in a temp dir to be safe everywhere.
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
for ext in shp shx dbf prj; do
  for f in "$SRC_DIR"/detailed/NatDMA.*; do
    [ "$(printf '%s' "${f##*.}" | tr '[:upper:]' '[:lower:]')" = "$ext" ] && cp "$f" "$TMP/NatDMA.$ext"
  done
done

build() {  # $1 = percentage of vertices to keep, $2 = output path, $3 = coordinate precision
  $MAPSHAPER -i "$TMP/NatDMA.shp" \
    -filter "Key !== '000'" \
    -each "dma_code = +Key, dma_name = NAME, google_ads_criteria_id = 200000 + (+Key)" \
    -filter-fields dma_code,dma_name,google_ads_criteria_id \
    -sort dma_code \
    -clean \
    -simplify "$1" keep-shapes \
    -o "$2" format=geojson precision="$3" force
}

# Key '000' is a whole-US polygon the DataBlends author added; it is dropped above.
# Simplification is topology-aware: neighbouring DMAs keep identical shared borders,
# so there are no gaps or overlaps between them. Only the coastline moves slightly.
build 15% "$OUT_DIR/nielsen-dma-boundaries.2020.geojson" 0.00001
build 2%  "$OUT_DIR/nielsen-dma-boundaries.simplified.2020.geojson" 0.0001

echo "Wrote:"
ls -lh "$OUT_DIR"/nielsen-dma-boundaries*.2020.geojson

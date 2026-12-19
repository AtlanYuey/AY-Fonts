#!/usr/bin/env bash
# One region, one weight: gothic static, then the rounded static made from it.
# Usage: scripts/build_one.sh REGION STYLE WGHT
set -euo pipefail
cd "$(dirname "$0")/.."
region=$1 style=$2 w=$3
out=build/fonts/$region
mkdir -p "$out"
inter_w=$(python3 -I -c "import json,sys; print(json.load(open('build/intermediate/weight_map.json'))[sys.argv[1]])" "$w")
hei="$out/$(python3 -I scripts/naming.py psname "$region" "$style").ttf"
yuan="$out/$(python3 -I scripts/naming.py psname "$region" "$style" rounded).ttf"
python3 -I scripts/build_static.py "sources/download/NotoSans$region-VF.ttf" \
  build/intermediate/Inter-baked-VF.ttf "$w" "$inter_w" "$style" "$hei" --region "$region" 2>&1 \
  | grep -v "kept CJK\|WARNING" | sed "s/^/[$region] /"
python3 -I scripts/round_corners.py "$hei" "$yuan" "$region" "$style" 2>&1 | grep -v WARNING | sed "s/^/[$region $style] /"

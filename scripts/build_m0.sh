#!/usr/bin/env bash
# M0 prototype: ProtoSans SC Regular + Bold, rounded test subset, specimen page.
set -euo pipefail
cd "$(dirname "$0")/.."

scripts/fetch_sources.sh
mkdir -p build/intermediate build/fonts build/rounded-test specimen/out

CJK=sources/download/NotoSansSC-VF.ttf
INTER=build/intermediate/Inter-baked-VF.ttf

python3 -I scripts/bake_inter.py sources/download/inter/InterVariable.ttf "$INTER"
python3 -I scripts/match_weights.py "$CJK" "$INTER" > build/intermediate/weight_map.json

# CJK wght -> Inter wght, from weight_map.json (400 -> 408, 700 -> 697)
read -r W400 W700 < <(python3 -I -c "import json; m=json.load(open('build/intermediate/weight_map.json')); print(m['400'], m['700'])")
python3 -I scripts/build_static.py "$CJK" "$INTER" 400 "$W400" Regular build/fonts/ProtoSansSC-Regular.ttf
python3 -I scripts/build_static.py "$CJK" "$INTER" 700 "$W700" Bold build/fonts/ProtoSansSC-Bold.ttf

CHARS=$(python3 specimen/sample_text.py)
for style in Regular Bold; do
  python3 -I scripts/round_corners.py "build/fonts/ProtoSansSC-$style.ttf" \
    "build/rounded-test/ProtoSansRoundedSCTest-$style.ttf" "$CHARS"
done

python3 specimen/make_specimen.py
node specimen/render.js specimen/m0.html docs/m0-specimen.png 1760 2
echo "done: build/fonts, build/rounded-test, docs/m0-specimen.png"

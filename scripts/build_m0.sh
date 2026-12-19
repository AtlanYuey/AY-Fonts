#!/usr/bin/env bash
# M0 prototype: AtlanYuey-Sans SC and AtlanYuey-Sans Rounded SC
# in Regular / Medium / SemiBold / Bold, plus the specimen page.
set -euo pipefail
cd "$(dirname "$0")/.."

scripts/fetch_sources.sh
mkdir -p build/intermediate build/fonts specimen/out

CJK=sources/download/NotoSansSC-VF.ttf
INTER=build/intermediate/Inter-baked-VF.ttf
STYLES="Regular:400 Medium:500 SemiBold:600 Bold:700"

python3 -I scripts/bake_inter.py sources/download/inter/InterVariable.ttf "$INTER"
python3 -I scripts/match_weights.py "$CJK" "$INTER" > build/intermediate/weight_map.json

inter_wght() {   # CJK wght -> Inter wght with the same stem thickness
  python3 -I -c "import json,sys; print(json.load(open('build/intermediate/weight_map.json'))[sys.argv[1]])" "$1"
}

# Gothic (黑体) statics, then the rounded version of each, built from the gothic.
for sw in $STYLES; do
  style=${sw%%:*}; w=${sw##*:}
  (
    python3 -I scripts/build_static.py "$CJK" "$INTER" "$w" "$(inter_wght "$w")" "$style" \
      "build/fonts/AtlanYueySansSC-$style.ttf"
    python3 -I scripts/round_corners.py "build/fonts/AtlanYueySansSC-$style.ttf" \
      "build/fonts/AtlanYueySansRoundedSC-$style.ttf" SC "$style"
  ) &
done
wait

python3 specimen/make_specimen.py
node specimen/render.js specimen/m0.html docs/m0-specimen.png 1760 2
echo "done: build/fonts, docs/m0-specimen.png"

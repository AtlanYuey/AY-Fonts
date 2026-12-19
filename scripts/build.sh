#!/usr/bin/env bash
# Full build: AtlanYuey-Sans (gothic) and AtlanYuey-Sans-R (rounded) for SC TC HK JP KR,
# 9 static weights each, variable fonts, Latin hints for the statics, and the specimen page.
#   JOBS=4 scripts/build.sh            everything
#   REGIONS="SC" scripts/build.sh      one region
#   SPECIMEN=0 scripts/build.sh        skip the specimen (needs Node and Playwright)
# VF_JOBS variable fonts are built at once (default 3; the rounded ones need a few GB each).
set -euo pipefail
cd "$(dirname "$0")/.."
JOBS=${JOBS:-4}
VF_JOBS=${VF_JOBS:-3}
SPECIMEN=${SPECIMEN:-1}
REGIONS=${REGIONS:-"SC TC HK JP KR"}
WEIGHTS="Thin:100 ExtraLight:200 Light:300 Regular:400 Medium:500 SemiBold:600 Bold:700 ExtraBold:800 Black:900"

scripts/fetch_sources.sh
mkdir -p build/intermediate build/fonts specimen/out
INTER=build/intermediate/Inter-baked-VF.ttf
python3 -I scripts/bake_inter.py sources/download/inter/InterVariable.ttf "$INTER"
python3 -I scripts/match_weights.py sources/download/NotoSansSC-VF.ttf "$INTER" > build/intermediate/weight_map.json

for r in $REGIONS; do for sw in $WEIGHTS; do echo "$r ${sw%%:*} ${sw##*:}"; done; done \
  | xargs -P "$JOBS" -L 1 scripts/build_one.sh

# rounded first: they take the longest
{ for r in $REGIONS; do echo "$r --rounded"; done; for r in $REGIONS; do echo "$r"; done; } \
  | xargs -P "$VF_JOBS" -L 1 python3 -I scripts/build_vf.py

# Latin hints for the static fonts, after the variable fonts (built unhinted)
for r in $REGIONS; do ls build/fonts/"$r"/*.ttf; done | grep -v "Variable\.ttf$" \
  | xargs -P "$JOBS" -n 1 python3 -I scripts/hint_latin.py

if [ "$SPECIMEN" != 0 ]; then
  python3 specimen/make_specimen.py
  node specimen/render.js specimen/specimen.html docs/specimen.png 1760 2
fi
echo "done: build/fonts/<region>/"

#!/usr/bin/env bash
# Make the bundles from the per-region zips that package.sh put in dist/:
#   dist/AtlanYuey-Sans-All-<ver>.zip        黑体，SC TC HK JP KR
#   dist/AtlanYuey-Sans-R-All-<ver>.zip      圆体，SC TC HK JP KR
#   dist/AtlanYuey-Sans-Complete-<ver>.zip   黑体和圆体，全部地区
# Each bundle keeps one folder per region package (static/ and variable/ inside)
# and puts install.bat at the top: it asks which regions, families and whether to
# add the variable fonts, then installs only those.
set -euo pipefail
cd "$(dirname "$0")/.."
ver=$(python3 -I -c "import sys; sys.path.insert(0, 'scripts'); from naming import VERSION; print(f'{VERSION:.1f}')")
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT

for z in dist/AtlanYuey-Sans-*-"$ver".zip; do
  case "$z" in *-All-*|*-Complete-*) continue ;; esac
  unzip -q "$z" -d "$stage/x"
done
first=$(ls -d "$stage"/x/*/ | head -n 1)

bundle() {  # bundle NAME PACKAGE...
  local name=$1; shift
  local dir="$stage/$name"
  mkdir -p "$dir"
  cp "$first"/OFL.txt "$first"/README.txt "$first"/*.bat "$first"/*.ps1 "$dir/"
  for pkg in "$@"; do
    mkdir -p "$dir/$pkg"
    cp -l -r "$stage/x/$pkg-$ver/static" "$stage/x/$pkg-$ver/variable" "$dir/$pkg/"
  done
  (cd "$stage" && zip -q -r -9 "$OLDPWD/dist/$name.zip" "$name")
  echo "dist/$name.zip $(du -h "dist/$name.zip" | cut -f1): $# packages," \
       "$(find "$dir" -path '*/static/*.ttf' | wc -l) static, $(find "$dir" -path '*/variable/*.ttf' | wc -l) variable"
}

sans=() rounded=()
for region in SC TC HK JP KR; do
  sans+=("AtlanYuey-Sans-$region")
  rounded+=("AtlanYuey-Sans-R-$region")
done
for p in "${sans[@]}" "${rounded[@]}"; do
  [ -d "$stage/x/$p-$ver" ] || { echo "missing dist/$p-$ver.zip" >&2; exit 1; }
done
bundle "AtlanYuey-Sans-All-$ver" "${sans[@]}" &
bundle "AtlanYuey-Sans-R-All-$ver" "${rounded[@]}" &
bundle "AtlanYuey-Sans-Complete-$ver" "${sans[@]}" "${rounded[@]}" &
fail=0
for job in $(jobs -p); do wait "$job" || fail=1; done
exit $fail

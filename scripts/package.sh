#!/usr/bin/env bash
# Zip the built fonts for distribution, one archive per region and family:
#   dist/AtlanYuey-Sans-<ver>.zip, dist/AtlanYuey-Sans-Rounded-<ver>.zip   (简体中文)
#   dist/AtlanYuey-Sans-TC-<ver>.zip, dist/AtlanYuey-Sans-Rounded-TC-<ver>.zip, ...
#   dist/AtlanYuey-Windows-Tools-<ver>.zip                                 (scripts only)
# Each font archive holds static/ (9 weights), variable/, OFL.txt and the Windows scripts.
set -euo pipefail
cd "$(dirname "$0")/.."
REGIONS=${REGIONS:-"SC TC HK JP KR"}
ver=$(python3 -I -c "import sys; sys.path.insert(0, 'scripts'); from naming import VERSION; print(f'{VERSION:.1f}')")
rm -rf dist && mkdir -p dist
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT

copy_tools() {
  cp tools/windows/*.bat tools/windows/*.ps1 "$1/"
  cp tools/windows/README.txt "$1/"
}

for region in $REGIONS; do
  for rounded in "" rounded; do
    fam=$(python3 -I -c "import sys; sys.path.insert(0, 'scripts'); from naming import family_name; print(family_name(sys.argv[1], sys.argv[2] == 'rounded'))" "$region" "$rounded")
    name="${fam// /-}-$ver"
    dir="$stage/$name"
    mkdir -p "$dir/static" "$dir/variable"
    for style in Thin ExtraLight Light Regular Medium SemiBold Bold ExtraBold Black; do
      cp "build/fonts/$region/$(python3 -I scripts/naming.py psname "$region" "$style" $rounded).ttf" "$dir/static/"
    done
    vf=$(python3 -I -c "import sys; sys.path.insert(0, 'scripts'); from naming import ps_family; print(ps_family(sys.argv[1], sys.argv[2] == 'rounded', variable=True))" "$region" "$rounded")
    cp "build/fonts/$region/$vf.ttf" "$dir/variable/"
    cp OFL.txt "$dir/"
    copy_tools "$dir"
    (cd "$stage" && zip -q -r -9 "$OLDPWD/dist/$name.zip" "$name")
    echo "dist/$name.zip $(du -h "dist/$name.zip" | cut -f1)"
  done
done

tools="$stage/AtlanYuey-Windows-Tools-$ver"
mkdir -p "$tools"
copy_tools "$tools"
(cd "$stage" && zip -q -r -9 "$OLDPWD/dist/AtlanYuey-Windows-Tools-$ver.zip" "AtlanYuey-Windows-Tools-$ver")
echo "dist/AtlanYuey-Windows-Tools-$ver.zip"

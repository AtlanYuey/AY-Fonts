#!/usr/bin/env bash
# Download the pinned upstream fonts into sources/download/ and verify checksums.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p sources/download
cd sources/download

NOTO_BASE="https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/Sans/Variable/TTF/Subset"
NOTO_LICENSE_URL="https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/Sans/LICENSE"
INTER_URL="https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"

for r in SC TC HK JP KR; do
  [ -f "NotoSans$r-VF.ttf" ] || curl -fsSL -o "NotoSans$r-VF.ttf" "$NOTO_BASE/NotoSans$r-VF.ttf"
done
[ -f LICENSE-noto-cjk.txt ] || curl -fsSL -o LICENSE-noto-cjk.txt "$NOTO_LICENSE_URL"
[ -f inter.zip ] || curl -fsSL -o inter.zip "$INTER_URL"

sha256sum -c - <<'EOF'
d68bafcb48a2707749396aa12bbbd833cb70401f3a9a689fd2902c7e0d295964  NotoSansSC-VF.ttf
ac091cc8cd19e848202afc8fe6d3809b4526c8fdbdb4be82da20c4f785949591  NotoSansTC-VF.ttf
70172afd2cf0e045182787219b949e7798253982a36e364114757c09efd55477  NotoSansHK-VF.ttf
f4b373b226668ee33a6e54b02823dcd2d1209f17159f777421ae8c2275160369  NotoSansJP-VF.ttf
9e1d729e7e2b36f9ef439da102f8c134c10aabe46f1c843bf0aca5c043b86f76  NotoSansKR-VF.ttf
9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e  inter.zip
EOF

unzip -o -q inter.zip InterVariable.ttf LICENSE.txt -d inter
echo "sources ready"

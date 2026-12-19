#!/usr/bin/env bash
# Download the pinned upstream fonts into sources/download/ and verify checksums.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p sources/download
cd sources/download

NOTO_URL="https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/Sans/Variable/TTF/Subset/NotoSansSC-VF.ttf"
NOTO_LICENSE_URL="https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/Sans/LICENSE"
INTER_URL="https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"

[ -f NotoSansSC-VF.ttf ] || curl -fsSL -o NotoSansSC-VF.ttf "$NOTO_URL"
[ -f LICENSE-noto-cjk.txt ] || curl -fsSL -o LICENSE-noto-cjk.txt "$NOTO_LICENSE_URL"
[ -f inter.zip ] || curl -fsSL -o inter.zip "$INTER_URL"

sha256sum -c - <<'EOF'
d68bafcb48a2707749396aa12bbbd833cb70401f3a9a689fd2902c7e0d295964  NotoSansSC-VF.ttf
9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e  inter.zip
EOF

unzip -o -q inter.zip InterVariable.ttf LICENSE.txt -d inter
echo "sources ready"

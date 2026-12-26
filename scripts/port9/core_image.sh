#!/usr/bin/env bash
# Private system data only. Never writes to a phone.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd)
R=$(realpath "${1:?analysis root}")
out=$(realpath -m "${2:?new output folder}")
mkdir -- "$out"
export TMPDIR="$out" PYTHONDONTWRITEBYTECODE=1
export JAVA_TOOL_OPTIONS="-XX:-UsePerfData -Djava.io.tmpdir=\"$out\""
python3 -B "$P/core_image.py" tar "$R" "$out" |
    "$R/erofs-wide/mkfs/mkfs.erofs" --tar -zlz4 -U61c9740e-5c91-46ee-a8c3-109829630d32 -T 1640995200 --quiet "$out/system.partial"
"$R/erofs/bin/fsck.erofs" --extract "$out/system.partial"
"$R/oem-trial-1/inventory" "$out/system.partial" > "$out/system.rebuilt"
python3 -B "$P/core_image.py" verify "$R" "$out"
(cd "$out" && mv system.partial system.img && sha256sum system.img > SHA256SUMS && cat SHA256SUMS)

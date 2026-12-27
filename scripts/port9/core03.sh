#!/usr/bin/env bash
# Fresh private candidate only. No recovery or device operations.
set -euo pipefail
p=$(cd "$(dirname "$0")" && pwd)
r=$(realpath -e "${1:?analysis root}")
prior=$(realpath -e "${2:?Core02 folder}")
out=$(realpath -m "${3:?new output folder}")
key=$(realpath -e "${4:?private trial key}")
mkdir -- "$out"
export TMPDIR="$out" PYTHONDONTWRITEBYTECODE=1
"$r/oem-trial-1/inventory" "$r/m14-lp/product.img" > "$out/product.source"
python3 -B "$p/core_product.py" tar "$r" "$out" |
    "$r/erofs-wide/mkfs/mkfs.erofs" --tar -zlz4 -U70d34f56-80b2-5552-a217-3556a29482f1 \
        -T 1640995200 --quiet "$out/product.partial"
"$r/erofs/bin/fsck.erofs" --extract "$out/product.partial"
"$r/oem-trial-1/inventory" "$out/product.partial" > "$out/product.rebuilt"
exec python3 -B "$p/core03.py" "$r" "$prior" "$out" "$key"

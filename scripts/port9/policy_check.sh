#!/usr/bin/env bash
# Offline strict policy comparison. Never emit installable policy.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd)
cd "${1:?analysis root}"
case "${2:?stock14, stock17, mixed or trial}" in
    stock14) n=m14-tree; vendor=m14-tree ;;
    stock17) n=m17-fixed; vendor=m17-fixed ;;
    mixed|trial|target-raw|target-trial|target-usb) n=m17-fixed; vendor=m14-tree ;;
    *) exit 2 ;;
esac
s=$n/system/system/etc/selinux
e=$n/system/system/system_ext/etc/selinux
product=$n
if [[ $2 == target-* ]]; then product=$vendor; fi
test -d "$product/product/etc"
p=$product/product/etc/selinux
v=$vendor/vendor/etc/selinux
test "$(cat "$v/plat_sepolicy_vers.txt")" = 33.0
mapping=$e/mapping/33.0.cil
policy=$v/vendor_sepolicy.cil
plat=$s/plat_sepolicy.cil
if [[ $2 == trial || $2 == target-trial || $2 == target-usb ]]; then
    tmp=$(mktemp -d)
    trap 'rm -rf -- "$tmp"' EXIT
    python3 -B "$P/core_policy.py" "$PWD" "$tmp/overlay" "$2"
    mapping="$tmp/overlay/system/system/system_ext/etc/selinux/mapping/33.0.cil"
    if [[ $2 == target-* ]]; then
        plat="$tmp/overlay/system/system/etc/selinux/plat_sepolicy.cil"
    fi
    if [[ $2 != target-trial ]]; then
        policy="$tmp/overlay/vendor/etc/selinux/vendor_sepolicy.cil"
    fi
fi
files=("$plat" "$s/mapping/33.0.cil" "$s/mapping/33.0.compat.cil"
       "$e/system_ext_sepolicy.cil" "$mapping" "$e/mapping/33.0.compat.cil")
for x in "$p/product_sepolicy.cil" "$p/mapping/33.0.cil"; do
    if test -f "$x"; then files+=("$x"); fi
done
files+=("$v/plat_pub_versioned.cil" "$policy")
case "${3:-strict}" in
    strict) ./policy-tools/secilc39 -m -M true -G -c 30 -o /dev/null -f /dev/null "${files[@]}" ;;
    members) ./policy-tools/cil_members "${files[@]}" ;;
    init-probe)
        # AOSP android-17.0.0_r1 init/selinux.cpp, OpenSplitPolicy.
        # Separate from the strict build gate. Discard the policy immediately.
        RECORE_PRODUCT_ROOT="$product" python3 -B "$P/policy_probe.py" "$n" "$vendor" "${files[@]}"
        ;;
    *) exit 2 ;;
esac

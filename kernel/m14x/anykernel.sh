### AnyKernel3 by osm0sis @ xda-developers
# Nexus Kernel. Manual recovery installation only.
properties() { '
kernel.string=Nexus Kernel M14x - BakaSU v4.2.0-rc3 development
do.devicecheck=1
do.modules=0
do.systemless=0
do.cleanup=1
do.cleanuponabort=1
device.name1=m14x
supported.versions=
supported.patchlevels=
supported.vendorpatchlevels=
'; }

boot_attributes() { :; }
BLOCK=/dev/block/by-name/boot
IS_SLOT_DEVICE=0
RAMDISK_COMPRESSION=auto
PATCH_VBMETA_FLAG=0
. tools/ak3-core.sh || exit 1

stop_install() {
    abort "$1"
    exit 1
}

check_digest() {
    actual=$(sha256sum "$1") || stop_install "Cannot read $1"
    [ "${actual%% *}" = "$2" ] || stop_install "Unexpected contents of $1"
}

[ "$(getprop ro.product.vendor.model)" = SM-M146B ] || stop_install "Requires SM-M146B"
[ "$(getprop ro.product.vendor.device)" = m14x ] || stop_install "Requires m14x"
[ "$(getprop ro.boot.bootloader)" = M146BXXSFDZI1 ] || stop_install "Requires stock DZI1 bootloader"
[ "$(getprop ro.boot.flash.locked)" = 0 ] || stop_install "Requires confirmed unlocked bootloader"
[ "$BLOCK" = /dev/block/by-name/boot ] || stop_install "Unexpected boot partition"
for part in boot vendor_boot dtbo init_boot; do
    [ -b "/dev/block/by-name/$part" ] || stop_install "Missing $part"
done
check_digest /dev/block/by-name/vendor_boot 17e7b5ab8d5b4ec7698f680b83309ae22be4fc8bd0df4ee2f58a02bfa3aae6c2
check_digest /dev/block/by-name/dtbo f04861880ec6556da692476a3891e9b4af2f4f107ada7c07e089ff1c48b18857
check_digest /dev/block/by-name/init_boot fb64d7e5fdabb2ad120e0568fb50a3665ed52387b9359a7851829ffebcd704c3
check_digest "$AKHOME/Image" @IMAGE_SHA256@
split_boot || stop_install "Boot extraction failed"
check_digest "$BOOTIMG" c273ebc54038e9eb6cec23fd7d8c155dcd2579659fe6fa5ab5c5435a503ea865
flash_boot || stop_install "Boot write failed"
ui_print "Boot write finished. Boot and manager operation are unverified."

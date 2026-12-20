#!/bin/bash
set -euo pipefail
cd "${1:?Path to dedicated build directory containing samsung and bakasu}"
test "$(git -C samsung rev-parse HEAD)" = 906601a25962356b037817ed5deaa483b44b9233
test "$(git -C bakasu rev-parse HEAD)" = 239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb
test "$(git -C bakasu rev-parse --is-shallow-repository)" = false
git -C bakasu diff --quiet
git -C samsung diff --quiet HEAD -- . ":(exclude)drivers/Kconfig" ":(exclude)drivers/Makefile"
if ! test -e samsung/drivers/kernelsu; then
  ln -s ../../bakasu/kernel samsung/drivers/kernelsu
fi
test "$(realpath samsung/drivers/kernelsu)" = "$PWD/bakasu/kernel"
grep -qF 'source "drivers/kernelsu/Kconfig"' samsung/drivers/Kconfig || sed -i '/^endmenu/i source "drivers/kernelsu/Kconfig"' samsung/drivers/Kconfig
grep -qF 'obj-$(CONFIG_KSU) += kernelsu/' samsung/drivers/Makefile || printf '\nobj-$(CONFIG_KSU) += kernelsu/\n' >> samsung/drivers/Makefile
test "$(git -C samsung diff --no-color --abbrev=9 HEAD -- drivers/Kconfig drivers/Makefile | sha256sum | cut -d" " -f1)" = d01a8a2700ef07bae4631cff3a77d9f6a38a0a0064bc5581ea8c3afcee8be904
export PATH=/usr/lib/llvm-23/bin:$PATH
export KBUILD_BUILD_USER=jaf1887 KBUILD_BUILD_HOST=m14x
export CCACHE_DIR="${CCACHE_DIR:-$PWD/cache}"
export ARCH=arm64 LLVM=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabihf-
build() { make -C samsung O="$PWD/out" CC="ccache clang" -j8 "$@"; }
profile=${M14X_TCP_PROFILE:-standard}
case "$profile" in
  standard|bbr) ;;
  *) echo "M14X_TCP_PROFILE must be standard or bbr" >&2; exit 2 ;;
esac
if [[ ! -f out/.configured-rc3 || ! -f out/.config || "$(cat out/.configured-rc3)" != "$profile" ]]; then
  build m14x_defconfig
  samsung/scripts/config --file out/.config --disable LOCALVERSION_AUTO --set-str LOCALVERSION '@jaf1887' --enable KSU --enable KSU_TRACEPOINT_HOOK --disable KSU_SUSFS --disable KSU_DISABLE_POLICY --disable KSU_DEBUG --disable KSU_MULTI_MANAGER_SUPPORT --enable SECURITY_SELINUX
  if [[ "$profile" == bbr ]]; then
    samsung/scripts/config --file out/.config --enable TCP_CONG_ADVANCED --enable TCP_CONG_CUBIC --enable TCP_CONG_BBR --enable DEFAULT_CUBIC
  fi
  build olddefconfig
  for item in CONFIG_ARM64 CONFIG_MODULES CONFIG_MODVERSIONS CONFIG_KSU CONFIG_KSU_TRACEPOINT_HOOK CONFIG_CFI_CLANG CONFIG_SECURITY_SELINUX; do
    grep -Fx "$item=y" out/.config
  done
  echo "$profile" > out/.configured-rc3
fi
if [[ "$profile" == bbr ]]; then
  grep -Fx 'CONFIG_TCP_CONG_BBR=y' out/.config
  grep -Fx 'CONFIG_DEFAULT_TCP_CONG="cubic"' out/.config
  grep -Fx 'CONFIG_NET_SCH_FQ=y' out/.config
fi
build Image modules dtbs

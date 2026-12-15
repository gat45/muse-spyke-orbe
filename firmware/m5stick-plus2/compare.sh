#!/usr/bin/env bash
# Build exactly one M5StickC Plus2 experiment. No serial access.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
variant=${1:-A}
case "$variant" in
 A|B|C|D|E|F|G|H|I|J|K|L|M1|M2) ;;
 *) echo 'Usage: bash compare.sh A|B|C|D|E|F|G|H|I|J|K|L|M1|M2' >&2; exit 2 ;;
esac
idf.py --version | grep -F 'v6.0.3'
work=$(mktemp -d)
echo "Workspace $work"
rev=5e011153dca517d7f75ac530ab868f083f38880d
curl -fsSL "https://codeload.github.com/facebookincubator/muse-gadget-sdk/tar.gz/$rev" |
    tar xz -C "$work" --strip-components=1
cd "$work/esp32"
test ! -e components/muse/avatar
bash "$here/prepare.sh" "$variant"
b=build-$variant
idf.py -B "$b" -DIDF_TARGET=esp32 -DSDKCONFIG="$b/sdkconfig" \
    '-DSDKCONFIG_DEFAULTS=sdkconfig.defaults;devices/sdkconfig.muse;devices/sdkconfig.muse-m5stack-stickc-plus2' build
grep -E '^CONFIG_(ESP_WIFI_STATIC_TX_BUFFER_NUM|SPIRAM_MALLOC_ALWAYSINTERNAL|HOMEHUB_SETUP_TASKS_IN_PSRAM)=' "$b/sdkconfig"
if [[ "$variant" =~ ^([FGHIJKL]|M[1-2])$ ]]; then
    grep -qx 'CONFIG_MUSE_HATCH_COMPACT_BUFFERS=y' "$b/sdkconfig"
fi
if [[ "$variant" =~ ^([KL]|M[1-2])$ ]]; then
    grep -qx 'CONFIG_MUSE_REALTIME_VOICE=y' "$b/sdkconfig"
    grep -qx 'CONFIG_MUSE_REALTIME_VOICE_GREETING=y' "$b/sdkconfig"
fi
sha256sum "$b/muse-gadget.bin"

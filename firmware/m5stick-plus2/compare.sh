#!/usr/bin/env bash
# Build exactly one M5StickC Plus2 experiment. No serial access.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
variant=${1:-A}
case "$variant" in
 A|B|C|D|E|F|G|H|I) ;;
 *) echo 'Usage: bash compare.sh A|B|C|D|E|F|G|H|I' >&2; exit 2 ;;
esac
idf.py --version | grep -F 'v6.0.3'
work=$(mktemp -d)
echo "Workspace $work"
rev=5e011153dca517d7f75ac530ab868f083f38880d
curl -fsSL "https://codeload.github.com/facebookincubator/muse-gadget-sdk/tar.gz/$rev" |
    tar xz -C "$work" --strip-components=1
cd "$work/esp32"
test ! -e components/muse/avatar
if [[ "$variant" != A ]]; then
    python3 "$here/../esp32s3/integrate.py" "$PWD"
    # The classic ESP32 cannot relocate setup stacks with the S3 XIP options.
    cat >> devices/sdkconfig.muse-m5stack-stickc-plus2 <<'EOF'

CONFIG_ESP_WIFI_STATIC_TX_BUFFER_NUM=8
CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL=1024
EOF
fi
if [[ "$variant" =~ ^[CDEFGHI]$ ]]; then
    python3 "$here/patch_sdk.py" "$PWD"
    python3 "$here/diagnostic_overlay.py" "$PWD" --long-scan
fi
if [[ "$variant" == D ]]; then
    cp "$here/radio_test.h" main/
    grep -qx 'void app_main(void) {' main/main.c
    sed -i '/^void app_main(void) {/i #include "radio_test.h"' main/main.c
    sed -i '/^void app_main(void) {/a\    radio_test(); return;' main/main.c
fi
if [[ "$variant" =~ ^[EFGHI]$ ]]; then
    python3 "$here/protect_scan.py" "$PWD"
fi
if [[ "$variant" =~ ^[FGHI]$ ]]; then
    printf '\nCONFIG_MUSE_HATCH_COMPACT_BUFFERS=y\n' >> devices/sdkconfig.muse-m5stack-stickc-plus2
fi
if [[ "$variant" =~ ^[GHI]$ ]]; then
    python3 "$here/plus2_audio.py" "$PWD"
fi
if [[ "$variant" =~ ^[HI]$ ]]; then
    python3 "$here/plus2_dsp.py" "$PWD"
fi
if [[ "$variant" == I ]]; then
    python3 "$here/plus2_ram.py" "$PWD"
fi
b=build-$variant
idf.py -B "$b" -DIDF_TARGET=esp32 -DSDKCONFIG="$b/sdkconfig" \
    '-DSDKCONFIG_DEFAULTS=sdkconfig.defaults;devices/sdkconfig.muse;devices/sdkconfig.muse-m5stack-stickc-plus2' build
grep -E '^CONFIG_(ESP_WIFI_STATIC_TX_BUFFER_NUM|SPIRAM_MALLOC_ALWAYSINTERNAL|HOMEHUB_SETUP_TASKS_IN_PSRAM)=' "$b/sdkconfig"
if [[ "$variant" =~ ^[FGHI]$ ]]; then
    grep -qx 'CONFIG_MUSE_HATCH_COMPACT_BUFFERS=y' "$b/sdkconfig"
fi
sha256sum "$b/muse-gadget.bin"

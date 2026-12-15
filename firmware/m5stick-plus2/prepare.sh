#!/usr/bin/env bash
# Apply one profile inside a fresh, disposable, pinned SDK esp32 directory.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
variant=${1:?profile}
[[ "$variant" =~ ^[A-J]$ ]] || { echo "Unknown Plus2 profile" >&2; exit 2; }
test -f main/main.c
test ! -e components/muse/avatar
if [[ "$variant" != A ]]; then
    python3 "$here/../esp32s3/integrate.py" "$PWD"
    # The classic ESP32 cannot relocate setup stacks with the S3 XIP options.
    cat >> devices/sdkconfig.muse-m5stack-stickc-plus2 <<'EOF'

CONFIG_ESP_WIFI_STATIC_TX_BUFFER_NUM=8
CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL=1024
EOF
fi
if [[ "$variant" =~ ^[CDEFGHIJ]$ ]]; then
    python3 "$here/patch_sdk.py" "$PWD"
    python3 "$here/diagnostic_overlay.py" "$PWD" --long-scan
fi
if [[ "$variant" == D ]]; then
    cp "$here/radio_test.h" main/
    grep -qx 'void app_main(void) {' main/main.c
    sed -i '/^void app_main(void) {/i #include "radio_test.h"' main/main.c
    sed -i '/^void app_main(void) {/a\    radio_test(); return;' main/main.c
fi
if [[ "$variant" =~ ^[EFGHIJ]$ ]]; then
    python3 "$here/protect_scan.py" "$PWD"
fi
if [[ "$variant" =~ ^[FGHIJ]$ ]]; then
    printf '\nCONFIG_MUSE_HATCH_COMPACT_BUFFERS=y\n' >> devices/sdkconfig.muse-m5stack-stickc-plus2
fi
if [[ "$variant" =~ ^[GHIJ]$ ]]; then
    python3 "$here/plus2_audio.py" "$PWD"
fi
if [[ "$variant" =~ ^[HIJ]$ ]]; then
    python3 "$here/plus2_dsp.py" "$PWD"
fi
if [[ "$variant" =~ ^[IJ]$ ]]; then
    python3 "$here/plus2_ram.py" "$PWD"
fi
if [[ "$variant" == J ]]; then
    python3 "$here/plus2_mp3.py" "$PWD"
fi

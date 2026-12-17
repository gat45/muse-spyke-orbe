#!/usr/bin/env bash
# Host-only upstream BLE suites. No build, flash or serial access.
set -euo pipefail
sdk=$(cd "${1:?Usage: bash test_ble_sdk_host.sh /path/to/sdk/esp32}" && pwd)
cd "$sdk"
for test in test_mg_ble.py test_mg_codecs.py test_mg_play.py test_mg_linkpol.py test_muse_call_backstop.py test_mg_session.py; do
    echo "=== $test ==="
    python3 "tests/$test"
done

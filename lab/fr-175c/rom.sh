#!/usr/bin/env bash
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
for n in 16 32; do
  truncate -s "${n}M" "$d/empty.bin"
  timeout 2 qemu-system-xtensa -machine esp32s3 -m 8M -nographic -nic none -drive "file=$d/empty.bin,if=mtd,format=raw" >"$d/log" 2>&1 || true
  echo "$n MiB"
  head -n 6 "$d/log" | tr -d '\r'
  if [ "$n" = 16 ]; then grep -q 'invalid header' "$d/log"; else grep -q 'Drive size error' "$d/log"; fi
done

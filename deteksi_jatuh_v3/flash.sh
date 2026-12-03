#!/usr/bin/env bash
# Compile v3 di GitHub Actions, unduh hasilnya, lalu flash ke ESP32.
#
#   ./flash.sh                 # compile baru + flash ke /dev/ttyUSB0
#   ./flash.sh /dev/ttyUSB1    # port lain
#   NO_BUILD=1 ./flash.sh      # pakai hasil compile terakhir saja
#   BAUD=460800 ./flash.sh     # flash lebih cepat (kalau kabel/USB stabil)
#
# Butuh: gh (sudah login), esptool (sudo pacman -S esptool)
# Kalibrasi yang tersimpan di ESP32 (NVS) TIDAK terhapus.
set -euo pipefail

PORT="${1:-/dev/ttyUSB0}"
WORKFLOW="firmware-v3.yml"
DIR="$(mktemp -d)"
trap 'rm -rf "$DIR"' EXIT
cd "$(dirname "$0")"

command -v esptool >/dev/null || { echo "esptool belum ada: sudo pacman -S esptool"; exit 1; }

if [[ -z "${NO_BUILD:-}" ]]; then
  echo ">> Memulai compile di GitHub..."
  gh workflow run "$WORKFLOW" --ref main
  sleep 5
fi

RUN_ID="$(gh run list --workflow "$WORKFLOW" --limit 1 --json databaseId --jq '.[0].databaseId')"
echo ">> Menunggu run $RUN_ID selesai..."
gh run watch "$RUN_ID" --exit-status

echo ">> Mengunduh firmware..."
gh run download "$RUN_ID" --name firmware-v3 --dir "$DIR"

echo ">> Flash ke $PORT (tutup picocom/Serial Monitor dulu)..."
esptool --chip esp32 --port "$PORT" --baud "${BAUD:-115200}" write-flash \
  --flash-mode dio --flash-freq 80m --flash-size detect \
  0x1000  "$DIR/bootloader.bin" \
  0x8000  "$DIR/partitions.bin" \
  0xe000  "$DIR/boot_app0.bin" \
  0x10000 "$DIR/app.bin"

echo ">> Selesai. Lihat log: picocom -b 115200 $PORT"

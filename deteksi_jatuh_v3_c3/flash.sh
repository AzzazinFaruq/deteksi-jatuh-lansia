#!/usr/bin/env bash
# Compile v3 di laptop (memakai config.h), lalu flash ke ESP32-C3 Super Mini (versi ESP32 biasa: ../deteksi_jatuh_v3/flash.sh).
#
#   ./flash.sh                 # compile baru + flash ke /dev/ttyACM0
#   ./flash.sh /dev/ttyACM1    # port lain
#   Gagal tersambung? Tahan tombol BOOT sambil colok USB, lalu ulangi.
#   NO_BUILD=1 ./flash.sh      # pakai hasil compile terakhir saja
#   BAUD=460800 ./flash.sh     # flash lebih cepat (kalau kabel/USB stabil)
#
#   ONLY_BUILD=1 ./flash.sh    # compile saja, tidak flash
#
# Butuh: arduino-cli + core esp32:esp32, esptool (sudo pacman -S esptool)
# Folder build/ memuat password WiFi: jangan dibagikan (sudah di .gitignore).
# Kalibrasi yang tersimpan di ESP32 (NVS) TIDAK terhapus.
set -euo pipefail

PORT="${1:-/dev/ttyACM0}"
FQBN="esp32:esp32:esp32c3:CDCOnBoot=cdc"
cd "$(dirname "$0")"
DIR="build/esp32.esp32.esp32c3"
APP="$DIR/deteksi_jatuh_v3_c3.ino"

[[ -f config.h ]] || { echo "config.h belum ada: salin dari config.example.h lalu isi"; exit 1; }

if [[ -z "${NO_BUILD:-}" ]]; then
  echo ">> Compile..."
  arduino-cli compile --fqbn "$FQBN" --export-binaries .
fi
[[ -z "${ONLY_BUILD:-}" ]] || exit 0

command -v esptool >/dev/null || { echo "esptool belum ada: sudo pacman -S esptool"; exit 1; }

echo ">> Flash ke $PORT (tutup picocom/Serial Monitor dulu)..."
esptool --chip esp32c3 --port "$PORT" --baud "${BAUD:-115200}" write-flash \
  --flash-mode dio --flash-freq 80m --flash-size detect \
  0x0     "$APP.bootloader.bin" \
  0x8000  "$APP.partitions.bin" \
  0xe000  "$DIR/boot_app0.bin" \
  0x10000 "$APP.bin"

echo ">> Selesai. Lihat log: picocom -b 115200 $PORT"

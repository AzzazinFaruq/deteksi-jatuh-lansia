#!/usr/bin/env bash
# Hotspot "JatuhLab" (2.4 GHz) di laptop SAMBIL tetap tersambung eduroam.
# Syarat: eduroam di 2.4 GHz (nmcli con mod eduroam 802-11-wireless.band bg).
#   sudo ./hotspot.sh        # nyalakan (Ctrl+C untuk mematikan)
# ESP32: SSID JatuhLab / jatuh12345, server http://10.42.0.1:8000
set -euo pipefail
SSID=JatuhLab PASS=jatuh12345 IP=10.42.0.1

[[ $EUID -eq 0 ]] || { echo "jalankan dengan sudo"; exit 1; }
command -v hostapd >/dev/null || pacman -S --needed --noconfirm hostapd

CH=$(iw dev wlan0 info | awk '/channel/{print $2}')
[[ -n "$CH" && "$CH" -le 14 ]] || { echo "wlan0 harus di 2.4 GHz (sekarang channel ${CH:-?})"; exit 1; }

iw dev ap0 del 2>/dev/null || true
iw dev wlan0 interface add ap0 type __ap
nmcli dev set ap0 managed no 2>/dev/null || true
ip addr add $IP/24 dev ap0

TMP=$(mktemp -d)
cat >"$TMP/hostapd.conf" <<EOF
interface=ap0
ssid=$SSID
hw_mode=g
channel=$CH
wpa=2
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
wpa_passphrase=$PASS
EOF

cleanup() {
  kill "${DNS_PID:-}" 2>/dev/null || true
  iw dev ap0 del 2>/dev/null || true
  rm -rf "$TMP"
  echo ">> hotspot mati"
}
trap cleanup EXIT

dnsmasq --no-daemon --interface=ap0 --bind-interfaces --port=0 \
  --dhcp-range=10.42.0.10,10.42.0.50,12h &
DNS_PID=$!

echo ">> Hotspot $SSID di channel $CH, IP laptop $IP. Ctrl+C untuk berhenti."
hostapd "$TMP/hostapd.conf"

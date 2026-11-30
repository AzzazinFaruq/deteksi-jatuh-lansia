# Deteksi Jatuh Lansia

Alat deteksi jatuh (ESP32 + MPU6050, dipasang di sabuk) dengan dashboard web untuk keluarga.

```
ESP32 ──HTTP──▶ server Go (Gin + GORM) ──▶ MariaDB
                     │
                     └──SSE──▶ dashboard (HTML/JS)
```

| Folder | Isi |
|---|---|
| `deteksi_jatuh_v2/` | Prototipe deteksi jatuh (offline, buzzer) — **versi stabil** |
| `deteksi_jatuh_v3/` | v2 + kirim heartbeat & status kejadian ke server lewat WiFi |
| `server/` | API + dashboard, siap Docker |
| `baca_mpu*`, `i2c_scanner`, `fall_detector` | Sketch percobaan awal |

## Deploy server (homeserver, Docker)

```bash
git clone https://github.com/AzzazinFaruq/deteksi-jatuh-lansia.git
cd deteksi-jatuh-lansia/server
cp .env.example .env && chmod 600 .env     # isi API_KEY, DB_USER, DB_PASSWORD
sudo mkdir -p /data/appdata/deteksi-jatuh/mysql
docker compose up -d --build
```

Dashboard: `http://IP-HOMESERVER:8094`

Update:

```bash
git pull && docker compose up -d --build
```

## Menjalankan lokal (tanpa Docker)

```bash
cd server
cp .env.example .env                       # DB_HOST=127.0.0.1
mariadb -uroot -e "CREATE DATABASE db_deteksi_jatuh"
go run .                                   # http://localhost:8000
```

## ESP32 (v3)

1. Salin `deteksi_jatuh_v3/config.example.h` menjadi `config.h`.
2. Isi WiFi (2.4 GHz), `SERVER_URL` (mis. `http://IP-HOMESERVER:8094`), `API_KEY` (sama dengan `.env`), `DEVICE_ID`.
3. Upload lewat Arduino IDE, cek Serial Monitor (115200): harus muncul `[NET] WiFi tersambung`.

## API

| Method | Path | Dari | Keterangan |
|---|---|---|---|
| POST | `/api/heartbeat` | ESP32 | Header `X-API-Key`. `{"perangkat","rssi"}` |
| POST | `/api/kejadian` | ESP32 | Header `X-API-Key`. `{"kode","perangkat","status":"alarm\|dibatalkan\|darurat","puncak_g","puncak_dps","tilt"}` |
| GET | `/api/perangkat` | Dashboard | Daftar alat + online/offline |
| PATCH | `/api/perangkat/:kode` | Dashboard | `{"nama"}` |
| GET | `/api/kejadian` | Dashboard | Riwayat (`?perangkat=`, `?limit=`) |
| PATCH | `/api/kejadian/:id/tangani` | Dashboard | Tandai sudah ditangani |
| GET | `/api/stream` | Dashboard | Server-Sent Events real-time |

> Dashboard belum memakai login: buka hanya lewat LAN/Tailscale, jangan dipublikasikan ke internet.

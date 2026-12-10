# Deteksi Jatuh Lansia

Alat deteksi jatuh (ESP32 + MPU6050, dipasang di sabuk) dengan dashboard web untuk keluarga.

```
ESP32 ──HTTP──▶ server Go (Gin + GORM) ──▶ MariaDB
                     │
                     └──SSE──▶ dashboard (React, ter-embed di binary Go)
```

| Folder | Isi |
|---|---|
| `deteksi_jatuh_v3/` | Firmware ESP32: deteksi jatuh, buzzer, kirim data ke server lewat WiFi |
| `server/` | API + dashboard, siap Docker |

## Deploy server (homeserver, Docker)

```bash
git clone https://github.com/AzzazinFaruq/deteksi-jatuh-lansia.git
cd deteksi-jatuh-lansia/server
cp .env.example .env && chmod 600 .env     # isi API_KEY, ADMIN_*, SESSION_SECRET, DB_*
sudo mkdir -p /data/appdata/deteksi-jatuh/mysql
docker compose up -d --build
```

Dashboard: `http://IP-HOMESERVER:8094`

Update:

```bash
git pull && docker compose up -d --build
```

### Cloudflare Tunnel

1. Zero Trust → Networks → Tunnels: buat tunnel, salin token ke `TUNNEL_TOKEN` di `.env`.
2. Public hostname → service `http://deteksi-jatuh:8000`.
3. `docker compose --profile tunnel up -d --build`

Sudah punya `cloudflared` di host? Lewati profil itu dan arahkan ke `http://localhost:8094`.
ESP32 tetap memakai alamat LAN (`http://IP-HOMESERVER:8094`), tidak lewat tunnel.

## Menjalankan lokal (tanpa Docker)

```bash
cd server
cp .env.example .env                       # DB_HOST=127.0.0.1
mariadb -uroot -e "CREATE DATABASE db_deteksi_jatuh"
(cd frontend && npm ci && npm run build)
go run .                                   # http://localhost:8000
# Ubah tampilan: cd frontend && npm run dev  (API diteruskan ke :8000)
```

## ESP32 (v3)

1. Salin `deteksi_jatuh_v3/config.example.h` menjadi `config.h`.
2. Isi WiFi (2.4 GHz), `SERVER_URL` (mis. `http://IP-HOMESERVER:8094`), `API_KEY` (sama dengan `.env`), `DEVICE_ID`.
3. Upload lewat Arduino IDE atau `deteksi_jatuh_v3/flash.sh` (compile di laptop), cek Serial Monitor (115200): harus muncul `[NET] WiFi tersambung`.

### Rangkaian (ESP32-C3 Super Mini)

![Rangkaian SafeBelt ESP32-C3 Super Mini](pcb_lubang/rangkaian.png)

Gambar dibuat dengan `pcb_lubang/rangkaian.py`; daftar sambungan ada di `pcb_lubang/sambungan.txt`.

## API

| Method | Path | Dari | Keterangan |
|---|---|---|---|
| POST | `/api/heartbeat` | ESP32 | Header `X-API-Key`. `{"perangkat","rssi","baterai"?}` |
| POST | `/api/telemetri` | ESP32 | Header `X-API-Key`. `{"perangkat","ax","ay","az","gyro","tilt"}`, hanya di memori |
| POST | `/api/login`, `/api/logout` | Dashboard | Cookie sesi HttpOnly |
| GET | `/api/sesi` | Dashboard | Cek login |
| GET | `/api/telemetri` | Dashboard | `?perangkat=`, 300 data terakhir |
| POST | `/api/kejadian` | ESP32 | Header `X-API-Key`. `{"kode","perangkat","status":"alarm\|dibatalkan\|darurat","puncak_g","puncak_dps","tilt"}` |
| GET | `/api/perangkat` | Dashboard | Daftar alat + online/offline |
| PATCH | `/api/perangkat/:kode` | Dashboard | `{"nama","kontak_nama","kontak_telepon"}` |
| GET | `/api/kejadian` | Dashboard | Riwayat (`?perangkat=`, `?limit=`) |
| PATCH | `/api/kejadian/:id/tangani` | Dashboard | Tandai sudah ditangani (= perintah matikan buzzer, tercatat di riwayat perintah) |
| GET | `/api/perintah` | ESP32 | Header `X-API-Key`. `?perangkat=[&siap=1]` → `{"matikan":"<kode>","kalibrasi":"sensor\|postur\|"}` |
| POST | `/api/kalibrasi` | ESP32 | Header `X-API-Key`. `{"perangkat","jenis":"sensor\|postur","status":"mulai\|berhasil\|gagal"}` |
| POST | `/api/perangkat/:kode/kalibrasi` | Dashboard | `{"jenis":"sensor\|postur"}`, berlaku 30 dtk |
| GET | `/api/riwayat-perintah` | Dashboard | Riwayat perintah ke alat (`?perangkat=`, `?jenis=matikan_alarm\|kal_sensor\|kal_postur`, `?limit=`) |
| GET | `/api/stream` | Dashboard | Server-Sent Events real-time |

### Riwayat perintah (tabel `perintah`)

Setiap perintah ke alat dicatat satu baris dan statusnya diperbarui sampai selesai. Tampil di dashboard: Riwayat → "Perintah ke alat".

| Jenis | Asal | Alur status |
|---|---|---|
| `matikan_alarm` | dashboard ("Konfirmasi aman") | `dikirim` → `diambil` → `berhasil` (alat lapor `alarm_mati`) |
| `kal_sensor`, `kal_postur` | dashboard atau tombol alat | `dikirim` → `diambil` → `berjalan` → `berhasil` / `gagal` |

Status akhir lain: `batal` (diganti perintah baru, atau buzzer dimatikan lewat tombol alat), `kedaluwarsa` (tidak diambil alat:
30 dtk untuk kalibrasi, 24 jam untuk matikan), `tanpa_hasil` (alat menerima tetapi hasilnya tidak sampai: 60 dtk untuk kalibrasi).
Perintah tanpa kabar ditutup pengawas server tiap 5 dtk. Firmware tidak perlu diubah.

> Semua endpoint dashboard wajib login (satu akun dari `.env`, 5 percobaan per 15 menit per IP).

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, Preformatted, KeepTogether, CondPageBreak)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
import sys

F = '/usr/share/fonts/noto/'
pdfmetrics.registerFont(TTFont('S', F + 'NotoSans-Regular.ttf'))
pdfmetrics.registerFont(TTFont('SB', F + 'NotoSans-Bold.ttf'))
pdfmetrics.registerFont(TTFont('SI', F + 'NotoSans-Italic.ttf'))
pdfmetrics.registerFont(TTFont('M', F + 'NotoSansMono-Regular.ttf'))
pdfmetrics.registerFont(TTFont('MB', F + 'NotoSansMono-Bold.ttf'))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily('S', normal='S', bold='SB', italic='SI', boldItalic='SB')

BIRU = colors.HexColor('#1d4ed8'); GELAP = colors.HexColor('#0f172a'); ABU = colors.HexColor('#64748b')
MUDA = colors.HexColor('#eff6ff'); GARIS = colors.HexColor('#cbd5e1'); KODE = colors.HexColor('#f1f5f9')

st = {
    'judul': ParagraphStyle('judul', fontName='SB', fontSize=26, leading=32, textColor=GELAP),
    'sub': ParagraphStyle('sub', fontName='S', fontSize=13, leading=18, textColor=ABU),
    'h1': ParagraphStyle('h1', fontName='SB', fontSize=16, leading=21, textColor=BIRU, spaceBefore=6, spaceAfter=6, keepWithNext=1),
    'h2': ParagraphStyle('h2', fontName='SB', fontSize=12, leading=16, textColor=GELAP, spaceBefore=8, spaceAfter=3, keepWithNext=1),
    'p': ParagraphStyle('p', fontName='S', fontSize=9.5, leading=14, spaceAfter=5),
    'li': ParagraphStyle('li', fontName='S', fontSize=9.5, leading=13.5, leftIndent=12, bulletIndent=2, spaceAfter=2),
    'kode': ParagraphStyle('kode', fontName='M', fontSize=7.8, leading=10.2, backColor=KODE, borderPadding=6,
                           leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=8),
    'sel': ParagraphStyle('sel', fontName='S', fontSize=8.2, leading=10.8),
    'selm': ParagraphStyle('selm', fontName='M', fontSize=7.6, leading=10),
    'selh': ParagraphStyle('selh', fontName='SB', fontSize=8.2, leading=10.8, textColor=colors.white),
    'cat': ParagraphStyle('cat', fontName='SI', fontSize=8.5, leading=12, textColor=ABU, spaceAfter=6),
}

S = []
def h1(t): S.append(CondPageBreak(60 * mm)); S.append(Paragraph(t, st['h1']))
def h2(t): S.append(Paragraph(t, st['h2']))
def p(t): S.append(Paragraph(t, st['p']))
def cat(t): S.append(Paragraph(t, st['cat']))
def li(*xs):
    for x in xs: S.append(Paragraph(x, st['li'], bulletText='•'))
def kode(t): S.append(Preformatted(t.strip('\n'), st['kode']))

def tabel(head, rows, w, mono=()):
    data = [[Paragraph(h, st['selh']) for h in head]]
    for r in rows:
        data.append([Paragraph(str(c), st['selm'] if i in mono else st['sel']) for i, c in enumerate(r)])
    t = Table(data, colWidths=[x * mm for x in w], repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BIRU),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, MUDA]),
        ('GRID', (0, 0), (-1, -1), 0.4, GARIS),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    S.append(t); S.append(Spacer(1, 7))

# ---------- gambar ----------
def kotak(d, x, y, w, h, judul, isi='', warna=MUDA, tepi=BIRU):
    d.add(Rect(x, y, w, h, rx=5, ry=5, fillColor=warna, strokeColor=tepi, strokeWidth=1))
    d.add(String(x + w / 2, y + h - 14, judul, fontName='SB', fontSize=9, textAnchor='middle', fillColor=GELAP))
    for i, baris in enumerate(isi.split('\n') if isi else []):
        d.add(String(x + w / 2, y + h - 27 - i * 10, baris, fontName='S', fontSize=7, textAnchor='middle', fillColor=ABU))

def panah(d, x1, y1, x2, y2, teks='', dy=4, warna=GELAP):
    d.add(Line(x1, y1, x2, y2, strokeColor=warna, strokeWidth=1))
    import math
    a = math.atan2(y2 - y1, x2 - x1); L = 6
    d.add(Polygon([x2, y2, x2 - L * math.cos(a - .4), y2 - L * math.sin(a - .4),
                   x2 - L * math.cos(a + .4), y2 - L * math.sin(a + .4)], fillColor=warna, strokeColor=warna))
    if teks:
        d.add(String((x1 + x2) / 2, (y1 + y2) / 2 + dy, teks, fontName='S', fontSize=6.8, textAnchor='middle', fillColor=BIRU))

def arsitektur():
    d = Drawing(170 * mm, 92 * mm)
    kotak(d, 0, 150, 120, 95, 'Alat (ESP32-C3)', 'MPU6050 + buzzer + tombol\nfirmware C++ (Arduino)\ndeteksi jatuh 100 Hz\nnetTask FreeRTOS', colors.HexColor('#fef3c7'), colors.HexColor('#d97706'))
    kotak(d, 190, 60, 130, 195, 'Server Go', 'Gin (HTTP router)\nGORM (ORM)\nSSE hub (real-time)\nPengawas alarm\nTelemetri & antrian\nkalibrasi (memori)\nReact build ter-embed')
    kotak(d, 380, 185, 100, 70, 'MariaDB 11', 'tabel perangkat\ntabel kejadian', colors.HexColor('#dcfce7'), colors.HexColor('#16a34a'))
    kotak(d, 380, 55, 100, 95, 'Browser keluarga', 'Dashboard React\nEventSource (SSE)\ncookie sesi\nlewat LAN atau\nCloudflare Tunnel', colors.HexColor('#fce7f3'), colors.HexColor('#db2777'))
    panah(d, 120, 215, 190, 215, 'HTTP + X-API-Key')
    panah(d, 190, 175, 120, 175, 'JSON (perintah)', dy=-10)
    panah(d, 320, 220, 380, 220, 'SQL (GORM)')
    panah(d, 320, 125, 380, 125, 'SSE real-time')
    panah(d, 380, 85, 320, 85, 'REST /api', dy=-10)
    return d

def siklus():
    d = Drawing(170 * mm, 72 * mm)
    y = 95
    kotak(d, 0, y, 95, 50, 'alarm', 'buzzer bunyi', colors.HexColor('#fef3c7'), colors.HexColor('#d97706'))
    kotak(d, 160, y + 55, 100, 40, 'dibatalkan', 'tombol di alat', colors.HexColor('#f1f5f9'), ABU)
    kotak(d, 160, y - 60, 100, 50, 'darurat', '30 dtk tanpa batal\n(alat) / 45 dtk (server)', colors.HexColor('#fee2e2'), colors.HexColor('#dc2626'))
    kotak(d, 340, y, 110, 50, 'ditangani', 'tombol "aman" di\ndashboard', colors.HexColor('#dcfce7'), colors.HexColor('#16a34a'))
    panah(d, 95, 130, 160, 170, '')
    d.add(String(100, 165, 'tekan tombol', fontName='S', fontSize=6.8, fillColor=BIRU))
    panah(d, 95, 110, 160, 70, '')
    d.add(String(70, 78, 'tidak dibatalkan', fontName='S', fontSize=6.8, fillColor=BIRU))
    panah(d, 260, 60, 340, 110, '')
    d.add(String(300, 60, 'keluarga konfirmasi', fontName='S', fontSize=6.8, fillColor=BIRU))
    panah(d, 95, 125, 340, 125, '', warna=ABU)
    d.add(String(220, 128, 'atau langsung dari dashboard', fontName='S', fontSize=6.8, textAnchor='middle', fillColor=ABU))
    d.add(String(395, 82, 'alarm_mati_pada diisi saat', fontName='S', fontSize=6.8, textAnchor='middle', fillColor=ABU))
    d.add(String(395, 73, 'alat konfirmasi buzzer mati', fontName='S', fontSize=6.8, textAnchor='middle', fillColor=ABU))
    return d

# ================= ISI =================
S.append(Spacer(1, 40 * mm))
S.append(Paragraph('Dokumentasi Sistem', st['sub']))
S.append(Paragraph('Deteksi Jatuh Lansia', st['judul']))
S.append(Spacer(1, 4))
S.append(Paragraph('Server, dashboard web, database, dan alur komunikasi alat ESP32', st['sub']))
S.append(Spacer(1, 14 * mm))
tabel(['Bagian', 'Teknologi'], [
    ['Alat', 'ESP32-C3 Super Mini (atau ESP32 biasa) + MPU6050, firmware C++ (Arduino core)'],
    ['Server / API', 'Go 1.27, Gin 1.12, GORM 1.31'],
    ['Database', 'MariaDB 11 (driver MySQL)'],
    ['Dashboard', 'React 19 + Vite 8, JavaScript (JSX), CSS biasa'],
    ['Real-time', 'Server-Sent Events (SSE)'],
    ['Deploy', 'Docker Compose (homeserver, port 8094), Cloudflare Tunnel opsional'],
], [40, 130])
S.append(Spacer(1, 10 * mm))
cat('Disusun 10 Desember 2026 dari kode di repositori (folder server/, deteksi_jatuh_v3/, deteksi_jatuh_v3_c3/).')
S.append(PageBreak())

h1('1. Gambaran umum')
p('Sistem ini terdiri dari tiga bagian. <b>Alat</b> dipasang di sabuk lansia dan mendeteksi jatuh dari sensor gerak. '
  '<b>Server</b> menerima laporan dari alat, menyimpannya di database, dan meneruskannya seketika ke <b>dashboard web</b> '
  'yang dibuka keluarga. Dari dashboard, keluarga bisa melihat kondisi alat, riwayat kejadian, grafik sensor, '
  'menandai kejadian sudah ditangani (sekaligus mematikan buzzer dari jauh), mengisi kontak darurat, dan memulai kalibrasi.')
S.append(arsitektur())
cat('Gambar 1. Arsitektur. Alat selalu memulai koneksi (polling); server tidak pernah menghubungi alat langsung.')
p('Prinsip desainnya:')
li('<b>Satu binary.</b> Hasil build React di-<i>embed</i> ke dalam binary Go (<font face="M">go:embed</font>), jadi cukup satu program untuk API dan halaman web.',
   '<b>Alat yang bertanya.</b> Alat berada di belakang NAT/hotspot, jadi perintah dari dashboard (matikan buzzer, kalibrasi) diambil alat lewat <font face="M">GET /api/perintah</font>.',
   '<b>Deteksi tidak bergantung jaringan.</b> Di alat, deteksi jatuh 100 Hz berjalan di <font face="M">loop()</font>, sedangkan pengiriman HTTP di task FreeRTOS terpisah dengan antrian.',
   '<b>Real-time tanpa polling di browser.</b> Dashboard berlangganan SSE <font face="M">/api/stream</font>.')

h1('2. Bahasa dan teknologi')
tabel(['Lapisan', 'Bahasa', 'Library / alat', 'Fungsi'], [
    ['Firmware', 'C++ (Arduino)', 'Wire, WiFi, HTTPClient, Preferences, FreeRTOS', 'Baca MPU6050, deteksi jatuh, buzzer, tombol, kirim HTTP, simpan kalibrasi di flash'],
    ['Backend', 'Go 1.27', 'gin-gonic/gin, gorm.io/gorm, gorm mysql driver, joho/godotenv', 'REST API, autentikasi, SSE, akses database, menyajikan dashboard'],
    ['Database', 'SQL', 'MariaDB 11', 'Menyimpan perangkat dan kejadian jatuh'],
    ['Frontend', 'JavaScript (JSX)', 'React 19, Vite 8, @vitejs/plugin-react', 'Dashboard keluarga (SPA, routing hash)'],
    ['Tampilan', 'CSS', 'tanpa framework (index.css)', 'Tata letak, warna status'],
    ['Infrastruktur', 'YAML, Dockerfile', 'Docker Compose, cloudflared, GitHub Actions', 'Build, deploy, CI firmware'],
    ['Alat bantu', 'Bash, Python', 'arduino-cli, esptool, flash.sh', 'Compile dan flash firmware'],
], [24, 24, 52, 70])

h1('3. Struktur folder')
kode('''
Project_IOT/
├── README.md                     cara deploy, menjalankan lokal, daftar API
├── deteksi_jatuh_v3/             firmware ESP32 biasa (SDA21 SCL22 buzzer23 tombol0)
├── deteksi_jatuh_v3_c3/          firmware ESP32-C3 Super Mini (SDA6 SCL7 buzzer10 tombol9)
│   ├── deteksi_jatuh_v3_c3.ino   program utama
│   ├── config.example.h          contoh WiFi, SERVER_URL, API_KEY, DEVICE_ID
│   ├── config.h                  isi asli (tidak masuk git)
│   └── flash.sh                  compile (arduino-cli) + flash (esptool)
├── pcb/  pcb_lubang/  casing/    desain hardware
└── server/
    ├── main.go                   start: DB, sesi, pengawas alarm, router, embed web
    ├── go.mod / go.sum           dependensi Go
    ├── Dockerfile                build 3 tahap -> image scratch
    ├── compose.yaml              app + MariaDB + cloudflared (opsional)
    ├── .env.example              contoh konfigurasi (.env tidak masuk git)
    ├── models/
    │   ├── setup.go              koneksi MariaDB + AutoMigrate
    │   ├── perangkat.go          tabel perangkat, batas offline 90 dtk
    │   └── kejadian.go           tabel kejadian + konstanta status
    ├── controllers/
    │   ├── authCon.go            login, logout, sesi, batas percobaan login
    │   ├── perangkatCon.go       heartbeat, daftar & ubah perangkat
    │   ├── kejadianCon.go        laporan jatuh, riwayat, tangani, perintah
    │   ├── telemetriCon.go       data sensor (di memori, 300 titik/alat)
    │   ├── kalibrasiCon.go       antrian & laporan kalibrasi (di memori)
    │   ├── pengawasCon.go        alarm tertahan -> darurat (45 dtk)
    │   ├── streamCon.go          endpoint SSE
    │   └── controllers_test.go   unit test
    ├── middlewares/
    │   ├── auth.go               X-API-Key untuk alat
    │   └── login.go              cookie sesi + header keamanan
    ├── utils/
    │   ├── sesi.go               token sesi HMAC-SHA256
    │   └── sse.go                hub publish/subscribe SSE
    └── frontend/
        ├── package.json  vite.config.js
        ├── dist/                 hasil build (di-embed ke binary)
        └── src/
            ├── main.jsx  App.jsx         kerangka, menu, login
            ├── useData.js                state + SSE + aksi API
            ├── api.js  format.js         fetch helper, format waktu & status
            ├── suara.js                  bunyi peringatan di browser
            ├── components/Bagian.jsx     grafik, daftar, kartu peringatan
            ├── components/Ikon.jsx       ikon SVG
            └── pages/  Dashboard  Monitoring  Riwayat
                        Notifikasi  Pengaturan  Bantuan  Login
''')

h1('4. Database')
p('Database <b>MariaDB 11</b>, nama default <font face="M">db_deteksi_jatuh</font>. Tabel dibuat otomatis saat server start '
  '(<font face="M">AutoMigrate</font>), jadi tidak ada file migrasi SQL manual. Koneksi memakai '
  '<font face="M">charset=utf8mb4</font>, <font face="M">parseTime=true</font>, dan zona waktu <font face="M">Asia/Jakarta</font>.')
h2('4.1 Tabel perangkat')
p('Satu baris per alat. Dibuat otomatis saat heartbeat pertama dari alat.')
tabel(['Kolom', 'Tipe', 'Keterangan'], [
    ['kode', 'varchar(30) PK', 'ID alat, mis. ALAT-01 (DEVICE_ID di config.h)'],
    ['nama', 'varchar(100)', 'Nama lansia, diisi dari Pengaturan (opsional)'],
    ['terakhir_aktif', 'datetime NOT NULL', 'Waktu heartbeat terakhir'],
    ['rssi', 'int', 'Kekuatan sinyal WiFi (dBm)'],
    ['baterai', 'int NULL', 'Persen baterai; NULL = alat tanpa pembaca baterai'],
    ['kontak_nama', 'varchar(100)', 'Nama kontak darurat'],
    ['kontak_telepon', 'varchar(20)', 'Nomor kontak darurat (tombol telepon di dashboard)'],
    ['masalah', 'varchar(60)', 'Kode masalah dari alat, dipisah koma: mpu, kal_sensor, kal_postur'],
], [32, 34, 104], mono=(0, 1))
p('<b>online</b> tidak disimpan di tabel: dihitung saat dibaca, yaitu online jika heartbeat terakhir kurang dari <b>90 detik</b> lalu.')
h2('4.2 Tabel kejadian')
p('Satu baris per kejadian jatuh. Alat membuat <font face="M">kode</font> unik sendiri, sehingga laporan yang dikirim ulang tidak membuat baris dobel.')
tabel(['Kolom', 'Tipe', 'Keterangan'], [
    ['id', 'bigint PK auto', 'Nomor urut'],
    ['kode', 'varchar(16) UNIQUE', 'Kode heksadesimal 8-16 karakter dari alat'],
    ['perangkat', 'varchar(30) INDEX', 'Kode alat pelapor'],
    ['status', 'varchar(12) INDEX', 'alarm / dibatalkan / darurat / ditangani'],
    ['puncak_g', 'decimal(5,2)', 'Benturan tertinggi (g)'],
    ['puncak_dps', 'decimal(6,1)', 'Putaran tertinggi (derajat/detik)'],
    ['tilt', 'decimal(5,1)', 'Kemiringan badan saat konfirmasi (derajat)'],
    ['waktu', 'datetime INDEX', 'Waktu kejadian (jam server)'],
    ['diperbarui_pada', 'datetime', 'Perubahan terakhir'],
    ['darurat_pada', 'datetime NULL', 'Saat status menjadi darurat'],
    ['ditangani_pada', 'datetime NULL', 'Saat keluarga menekan "aman" (perintah matikan dikirim)'],
    ['alarm_mati_pada', 'datetime NULL', 'Saat alat mengonfirmasi buzzer berhenti'],
], [32, 34, 104], mono=(0, 1))
h2('4.3 Siklus status kejadian')
S.append(siklus())
cat('Gambar 2. Status kejadian. "ditangani" dari keluarga tidak bisa ditimpa laporan alat.')
li('<b>alarm</b>: jatuh terkonfirmasi, buzzer bunyi, lansia masih bisa membatalkan.',
   '<b>dibatalkan</b>: lansia menekan tombol (alarm palsu). Mengisi <font face="M">alarm_mati_pada</font>.',
   '<b>darurat</b>: 30 detik tidak dibatalkan. Dikirim alat; kalau alat putus, server menaikkan sendiri setelah 45 detik.',
   '<b>ditangani</b>: keluarga menekan "Konfirmasi aman &amp; matikan buzzer". Alat lalu mematikan buzzer dan melapor <font face="M">alarm_mati</font>.')
h2('4.4 Data di memori (tidak di database)')
tabel(['Data', 'Tempat', 'Keterangan'], [
    ['Telemetri sensor', 'map per alat (telemetriCon.go)', 'Maks. 300 titik terakhir per alat (~5 menit). Hilang kalau server restart; hanya untuk grafik.'],
    ['Antrian kalibrasi', 'map per alat (kalibrasiCon.go)', 'Permintaan dari dashboard, berlaku 30 detik, diambil sekali oleh alat.'],
    ['Percobaan login gagal', 'map per IP (authCon.go)', 'Maks. 5 gagal per 15 menit.'],
    ['Sesi login', 'cookie bertanda tangan', 'Tanpa tabel sesi; diverifikasi dengan HMAC.'],
], [34, 46, 90])

h1('5. Backend (server Go)')
h2('5.1 Urutan start (main.go)')
li('Baca <font face="M">.env</font>, sambung ke MariaDB, jalankan <font face="M">AutoMigrate</font>.',
   'Siapkan kunci sesi; server <b>menolak jalan</b> kalau ADMIN_PASSWORD &lt; 12 karakter atau SESSION_SECRET &lt; 32 karakter.',
   'Jalankan goroutine <font face="M">AwasiAlarm</font> (cek tiap 5 detik).',
   'Daftarkan route: grup alat (API key), login/logout, grup dashboard (cookie), lalu file React untuk semua path lain.',
   'Argumen <font face="M">healthcheck</font> dipakai Docker untuk memanggil <font face="M">/healthz</font> (cek ping database).')
h2('5.2 Daftar API')
tabel(['Metode', 'Path', 'Pemanggil', 'Fungsi'], [
    ['GET', '/healthz', 'Docker', 'ok kalau database bisa di-ping'],
    ['POST', '/api/heartbeat', 'Alat', 'Tiap 30 dtk: rssi, baterai, masalah. Membuat/memperbarui perangkat'],
    ['POST', '/api/kejadian', 'Alat', 'Laporan jatuh: kode, status (alarm/dibatalkan/darurat/alarm_mati), puncak_g, puncak_dps, tilt'],
    ['POST', '/api/telemetri', 'Alat', 'Tiap 1 dtk: ax, ay, az, gyro, tilt untuk grafik'],
    ['GET', '/api/perintah?perangkat=&amp;siap=1', 'Alat', 'Balasan {matikan: kode, kalibrasi: sensor|postur}'],
    ['POST', '/api/kalibrasi', 'Alat', 'Progres kalibrasi: mulai / berhasil / gagal'],
    ['POST', '/api/login', 'Browser', 'username, password, ingat (sesi 30 hari atau sampai browser ditutup)'],
    ['POST', '/api/logout', 'Browser', 'Hapus cookie sesi'],
    ['GET', '/api/sesi', 'Dashboard', 'Cek masih login'],
    ['GET', '/api/perangkat', 'Dashboard', 'Daftar alat + status online'],
    ['PATCH', '/api/perangkat/:kode', 'Dashboard', 'Ubah nama lansia & kontak darurat'],
    ['POST', '/api/perangkat/:kode/kalibrasi', 'Dashboard', 'Minta kalibrasi sensor/postur (409 kalau alat offline)'],
    ['GET', '/api/kejadian?limit=', 'Dashboard', 'Riwayat kejadian, terbaru dulu'],
    ['PATCH', '/api/kejadian/:id/tangani', 'Dashboard', 'Tandai ditangani + perintahkan buzzer mati'],
    ['GET', '/api/telemetri?perangkat=', 'Dashboard', 'Data grafik terakhir (dari memori)'],
    ['GET', '/api/stream', 'Dashboard', 'SSE real-time'],
], [17, 56, 20, 77], mono=(0, 1))
p('Grup <b>Alat</b> wajib header <font face="M">X-API-Key</font> sama dengan <font face="M">API_KEY</font> di .env. '
  'Grup <b>Dashboard</b> wajib cookie <font face="M">sesi_jatuh</font>. Semua respons JSON berbentuk <font face="M">{"ok": true/false, ...}</font>.')
h2('5.3 Real-time (SSE)')
p('<font face="M">utils/sse.go</font> adalah hub publish/subscribe sederhana: setiap tab dashboard yang terbuka mendapat satu channel. '
  'Controller memanggil <font face="M">utils.SSE.Publish(nama, data)</font> setelah ada perubahan.')
tabel(['Event', 'Dikirim saat', 'Isi'], [
    ['perangkat', 'heartbeat, ubah nama/kontak', 'Objek perangkat lengkap'],
    ['kejadian', 'laporan alat, tombol tangani, pengawas alarm', 'Objek kejadian lengkap'],
    ['telemetri', 'tiap data sensor masuk', 'perangkat, ax, ay, az, gyro, tilt, waktu'],
    ['kalibrasi', 'diminta dashboard, laporan alat', 'perangkat, jenis, status (dikirim/mulai/berhasil/gagal)'],
    ['ping', 'tiap 20 dtk', 'Menjaga koneksi; sekaligus memutus kalau sesi sudah habis'],
], [24, 62, 84], mono=(0,))
h2('5.4 Keamanan')
li('Password admin dan API key dibandingkan dengan <i>constant-time compare</i> (tahan timing attack).',
   'Sesi: token berisi waktu kedaluwarsa, ditandatangani HMAC-SHA256 dengan SESSION_SECRET. Kunci juga diturunkan dari password, jadi ganti password = semua sesi lama keluar.',
   'Cookie HttpOnly, SameSite=Strict, Secure saat lewat HTTPS (Cloudflare); login dibatasi 5 kali gagal per IP per 15 menit.',
   'Header: Content-Security-Policy ketat, X-Content-Type-Options nosniff, Referrer-Policy no-referrer, frame-ancestors none.',
   'Container: image <i>scratch</i> (hanya binary), user 1000, read-only, semua capability dibuang, batas memori 128 MB. Database tidak membuka port ke luar.',
   'Input divalidasi: nama perangkat dan kode kejadian dengan regex, nomor telepon, panjang nama, nilai status.')

h1('6. Dashboard web (frontend)')
p('Single Page Application React. Navigasi memakai <i>hash</i> (<font face="M">#/dashboard</font>, <font face="M">#/riwayat</font>, ...), '
  'jadi server cukup menyajikan file statis. Saat dev, <font face="M">npm run dev</font> meneruskan <font face="M">/api</font> ke port 8000.')
tabel(['Halaman', 'Isi'], [
    ['Login', 'Username, password, opsi "ingat saya"'],
    ['Dashboard', 'Spanduk masalah alat, kartu status sabuk / baterai / pengguna / deteksi jatuh, grafik akselerometer, 5 kejadian terakhir'],
    ['Monitoring', 'Grafik sensor real-time dan detail alat (sinyal, terakhir aktif)'],
    ['Riwayat', 'Semua kejadian + ringkasan jumlah per status'],
    ['Notifikasi', 'Peringatan aktif dan kejadian sebelumnya'],
    ['Pengaturan', 'Nama lansia, kontak darurat, tombol Kalibrasi sensor & postur dengan status progres'],
    ['Bantuan', 'FAQ cara pakai alat'],
], [28, 142])
h2('6.1 Alur data di browser (useData.js)')
li('Saat dibuka: ambil <font face="M">/api/perangkat</font>, <font face="M">/api/kejadian?limit=500</font>, dan telemetri alat.',
   'Buka <font face="M">EventSource("/api/stream")</font>; setiap event mengganti item yang sama di state, sehingga tampilan langsung berubah.',
   'Kalau SSE putus, sambung ulang otomatis; kalau sesi habis (401), kembali ke halaman login.',
   'Kartu <b>Peringatan</b> muncul di atas semua halaman untuk kejadian alarm/darurat, dan tetap tampil sampai alat mengonfirmasi buzzer mati (maks. 5 menit menunggu).',
   'Suara peringatan memakai Web Audio API (<font face="M">suara.js</font>), aktif setelah pengguna menekan tombol suara (aturan browser).')

h1('7. Alat (firmware) dan komunikasinya')
tabel(['Komponen', 'ESP32-C3 Super Mini', 'ESP32 biasa'], [
    ['MPU6050 SDA / SCL', 'GPIO6 / GPIO7', 'GPIO21 / GPIO22'],
    ['Buzzer aktif', 'GPIO10', 'GPIO23'],
    ['Tombol', 'GPIO9 (BOOT)', 'GPIO0 (BOOT)'],
    ['Baterai (opsional)', 'GPIO3, pembagi 100k/100k', 'GPIO34'],
    ['WiFi', '2,4 GHz saja, TX 8,5 dBm', '2,4 GHz'],
], [40, 65, 65])
h2('7.1 Logika deteksi jatuh (100 Hz)')
li('<b>Benturan</b>: percepatan total &gt; 3,0 g, dan 0,5 detik sebelumnya ada putaran &gt; 150 °/s.',
   '<b>Tunggu</b> 1 detik supaya badan berhenti memantul.',
   '<b>Konfirmasi</b> 2 detik: rata-rata kemiringan &gt; 60° dari posisi normal (hasil kalibrasi postur) dan minimal 40% sampel relatif diam (&lt; 120 °/s).',
   'Lolos semua: <b>ALARM</b>. Buzzer bunyi; tombol singkat membatalkan; 30 detik tanpa batal menjadi <b>darurat</b>.')
h2('7.2 Jadwal komunikasi')
tabel(['Pesan', 'Jadwal', 'Catatan'], [
    ['heartbeat', 'tiap 30 dtk, dan langsung saat daftar masalah berubah', 'Tanpa heartbeat 90 dtk = offline di dashboard'],
    ['telemetri', 'tiap 1 dtk', 'Dijarangkan ke 10 dtk kalau server gagal; ditunda selama ada laporan kejadian di antrian'],
    ['kejadian', 'saat status berubah', 'Lewat antrian; dicoba ulang hingga 10 kali (~30 dtk)'],
    ['perintah', 'tiap 1 dtk saat alarm, tiap 3 dtk saat memantau', 'Mengambil perintah matikan buzzer dan kalibrasi'],
    ['kalibrasi', 'saat kalibrasi mulai/selesai', 'Sensor: alat datar di meja; postur: dipakai, berdiri normal'],
], [24, 62, 84], mono=(0,))
h2('7.3 Alur lengkap satu kejadian jatuh')
tabel(['#', 'Alat', 'Server', 'Dashboard'], [
    ['1', 'Deteksi jatuh, buzzer bunyi, kirim status alarm', 'Buat baris kejadian, publish SSE', 'Spanduk kuning "Peringatan", suara'],
    ['2a', 'Tombol ditekan: kirim dibatalkan', 'Status dibatalkan, alarm_mati_pada', 'Spanduk hilang'],
    ['2b', '30 dtk tanpa batal: kirim darurat', 'Status darurat, darurat_pada', 'Spanduk merah DARURAT, tombol telepon'],
    ['2c', 'Alat putus, tidak ada kabar', 'Pengawas: setelah 45 dtk jadi darurat', 'DARURAT + keterangan "alat terputus"'],
    ['3', '-', 'Status ditangani, ditangani_pada', 'Keluarga tekan "Konfirmasi aman"'],
    ['4', 'GET /perintah dapat kode, buzzer mati, kirim alarm_mati', 'Isi alarm_mati_pada', '"Buzzer di alat sudah mati"'],
], [8, 54, 54, 54])

h1('8. Konfigurasi')
h2('8.1 server/.env')
tabel(['Variabel', 'Keterangan'], [
    ['API_KEY', 'Kunci rahasia alat; harus sama dengan API_KEY di config.h'],
    ['ADMIN_USER / ADMIN_PASSWORD', 'Login dashboard (password minimal 12 karakter)'],
    ['SESSION_SECRET', 'Minimal 32 karakter, kunci tanda tangan sesi'],
    ['DB_HOST / DB_PORT / DB_USER / DB_PASSWORD / DB_NAME', 'Koneksi MariaDB'],
    ['APP_PORT', 'Port server (default 8000)'],
    ['TUNNEL_TOKEN', 'Token Cloudflare Tunnel (opsional)'],
], [70, 100], mono=(0,))
h2('8.2 Firmware config.h')
tabel(['Konstanta', 'Keterangan'], [
    ['WIFI_SSID / WIFI_PASS', 'WiFi 2,4 GHz'],
    ['SERVER_URL', 'Alamat server, mis. http://IP-HOMESERVER:8094 (LAN, bukan tunnel)'],
    ['API_KEY', 'Sama dengan .env server'],
    ['DEVICE_ID', 'Kode alat, mis. ALAT-01'],
], [50, 120], mono=(0,))
cat('.env dan config.h berisi rahasia dan tidak dimasukkan ke git; yang ada di repo hanya contohnya.')

h1('9. Build, deploy, dan pengujian')
h2('9.1 Docker (homeserver)')
p('Dockerfile tiga tahap: (1) <font face="M">node:22-alpine</font> build React, (2) <font face="M">golang:1.27-alpine</font> menjalankan '
  '<font face="M">go vet</font>, <font face="M">go test</font>, lalu build binary statis dengan dashboard ter-embed, (3) image <font face="M">scratch</font> berisi binary saja.')
tabel(['Service', 'Image', 'Keterangan'], [
    ['deteksi-jatuh', 'build lokal', 'Port 8094 ke 8000, read-only, 128 MB, healthcheck'],
    ['deteksi-jatuh-db', 'mariadb:11', 'Data di /data/appdata/deteksi-jatuh/mysql, tanpa port publik, 256 MB'],
    ['cloudflared', 'cloudflare/cloudflared', 'Profil "tunnel" (opsional), akses dashboard dari internet'],
], [32, 40, 98], mono=(0, 1))
kode('''
cd server
cp .env.example .env && chmod 600 .env      # isi rahasia
docker compose up -d --build                 # dashboard: http://IP-HOMESERVER:8094
docker compose --profile tunnel up -d        # + Cloudflare Tunnel
git pull && docker compose up -d --build     # update
''')
h2('9.2 Menjalankan lokal')
kode('''
cd server
(cd frontend && npm ci && npm run build)
go run .                                     # http://localhost:8000
cd frontend && npm run dev                   # ubah tampilan, API diteruskan ke :8000
''')
h2('9.3 Firmware')
kode('''
cd deteksi_jatuh_v3_c3
./flash.sh                  # compile (arduino-cli) + flash /dev/ttyACM0
ONLY_BUILD=1 ./flash.sh     # compile saja
''')
h2('9.4 Pengujian')
li('<font face="M">go test ./...</font>: batas login, batas telemetri, penerapan laporan status, antrian kalibrasi, pengawas darurat, token sesi.',
   'GitHub Actions <font face="M">firmware-v3.yml</font>: compile kedua firmware (ESP32 dan ESP32-C3) di setiap push.',
   'Docker build gagal kalau <font face="M">go vet</font> atau test gagal.')

def hiasan(c, doc):
    c.saveState()
    if doc.page > 1:
        c.setFont('S', 7.5); c.setFillColor(ABU)
        c.drawString(18 * mm, 10 * mm, 'Deteksi Jatuh Lansia: Dokumentasi Sistem')
        c.drawRightString(A4[0] - 18 * mm, 10 * mm, str(doc.page))
        c.setStrokeColor(GARIS); c.line(18 * mm, 13.5 * mm, A4[0] - 18 * mm, 13.5 * mm)
    c.restoreState()

doc = BaseDocTemplate(sys.argv[1], pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                      bottomMargin=18 * mm, title='Dokumentasi Sistem Deteksi Jatuh Lansia', author='Project IOT')
doc.addPageTemplates([PageTemplate(frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='f')], onPage=hiasan)])
doc.build(S)

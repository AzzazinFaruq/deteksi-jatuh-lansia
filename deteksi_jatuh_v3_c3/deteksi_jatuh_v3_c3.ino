/*
 * DETEKSI JATUH LANSIA v3 - MPU6050 + ESP32-C3 Super Mini (dipasang di sabuk/pinggang)
 *   Versi ESP32 biasa: folder deteksi_jatuh_v3
 *
 * Baru di v3: kirim data ke server (WiFi + HTTP) -> tampil di dashboard.
 *   - Heartbeat tiap 30 dtk  -> dashboard tahu alat masih hidup (online/offline),
 *                               ikut membawa masalah alat (MPU hilang, belum kalibrasi)
 *   - Status kejadian jatuh  -> "alarm" saat jatuh terkonfirmasi,
 *                               "dibatalkan" kalau tombol ditekan,
 *                               "darurat" kalau 30 dtk tidak dibatalkan,
 *                               "alarm_mati" setelah dimatikan dari dashboard
 *   - Matikan alarm dari web -> selama alarm bunyi, alat bertanya ke server
 *                               tiap 1 dtk (GET /api/perintah)
 *   Isi WiFi & alamat server di file config.h (tab sebelah di Arduino IDE).
 *   Pengiriman berjalan di "task" terpisah, jadi deteksi jatuh (100 Hz)
 *   tidak terganggu walaupun WiFi lambat atau server mati.
 *
 * Wiring:
 *   MPU6050 : VCC->3V3, GND->GND, SDA->GPIO6, SCL->GPIO7, AD0->GND
 *   Buzzer  : kaki (+) -> GPIO10, kaki (-) -> GND   (buzzer aktif)
 *   Tombol  : memakai tombol BOOT bawaan board (GPIO9).
 *   Baterai : pembagi R1/R2 100k ke GPIO3 (opsional, lihat BATERAI_PIN)
 *   Tombol bisa diganti tombol luar: satu kaki ke GPIO pilihan, kaki lain ke GND.
 *
 * Cara pakai tombol:
 *   - Tekan SINGKAT (< 1,5 dtk)  : kalibrasi POSTUR (alat sudah di sabuk,
 *                                  lansia berdiri dalam posisi normalnya)
 *                                  ATAU membatalkan alarm yang sedang bunyi.
 *   - Tahan 5 DETIK              : kalibrasi SENSOR (lepas alat dari sabuk,
 *                                  letakkan DATAR di meja, chip menghadap atas).
 *                                  Cukup dilakukan sekali; hasilnya disimpan.
 *   Kedua kalibrasi juga bisa dimulai dari dashboard (Pengaturan -> Kalibrasi);
 *   alat bertanya ke server tiap 3 dtk, hasilnya dilaporkan balik ke dashboard.
 *
 * Logika deteksi jatuh (3 tahap):
 *   1. Benturan : aMag > IMPACT_G, dan dalam 0,5 dtk sebelumnya ada putaran > SPIN_DPS
 *   2. Tunggu   : 1 dtk supaya badan berhenti memantul
 *   3. Konfirmasi selama 2 dtk:
 *        - badan rebah  : rata-rata tilt > FALL_TILT_DEG dari posisi normal orang itu
 *        - relatif diam : sebagian besar sampel putarannya < STILL_DPS
 *      Jika keduanya terpenuhi -> ALARM.
 */

#include <Wire.h>
#include <math.h>
#include <Preferences.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include "config.h"   // WIFI_SSID, WIFI_PASS, SERVER_URL, API_KEY, DEVICE_ID

// Opsional, boleh ditimpa di config.h
#ifndef TELEMETRI_MS
#define TELEMETRI_MS 1000   // jeda kirim data sensor ke dashboard; 0 = mati (hemat baterai)
#endif
#ifndef BATERAI_PIN
#define BATERAI_PIN -1      // isi 3 kalau R1/R2 (100k + 100k) SUDAH terpasang di GPIO3
#endif

// Harus di atas semua fungsi: Arduino otomatis membuat prototype fungsi
// di atas fungsi pertama, jadi tipe ini harus sudah dikenal sebelumnya.
struct Laporan {
  char  status[12];   // "alarm" / "dibatalkan" / "darurat" / "alarm_mati"
  char  kode[9];
  float g, dps, tilt;
};

// Laporan kalibrasi ke dashboard (POST /api/kalibrasi)
struct LaporanKal {
  char jenis[8];      // "sensor" / "postur"
  char status[10];    // "mulai" / "berhasil" / "gagal"
};

// Data sensor terakhir, dibagi dari loop() ke netTask
struct Sensor {
  float ax, ay, az, gyro, tilt;   // tilt -1 = belum kalibrasi postur
  bool  ada;
};
Sensor sensorTerakhir = {0, 0, 0, 0, -1, false};
portMUX_TYPE kunciSensor = portMUX_INITIALIZER_UNLOCKED;

// ======================= PIN =======================
// C3 hanya punya GPIO0-10 & 20-21. Hindari 2/8/9 (strapping), 20/21 (Serial), 18/19 (USB).
const int SDA_PIN    = 6;
const int SCL_PIN    = 7;
const int BUZZER_PIN = 10;
const int BUTTON_PIN = 9;    // tombol BOOT (aktif LOW)

// ============ REGISTER MPU6050 (Register Map Rev 4.2) ============
const uint8_t REG_SMPLRT_DIV   = 0x19;  // reg 25 - pembagi sample rate
const uint8_t REG_CONFIG       = 0x1A;  // reg 26 - filter DLPF
const uint8_t REG_GYRO_CONFIG  = 0x1B;  // reg 27 - range gyro
const uint8_t REG_ACCEL_CONFIG = 0x1C;  // reg 28 - range accel
const uint8_t REG_ACCEL_XOUT_H = 0x3B;  // reg 59 - awal data sensor
const uint8_t REG_PWR_MGMT_1   = 0x6B;  // reg 107 - power & clock

// Skala sesuai range (lihat tabel halaman 29 & 31 datasheet)
const float ACCEL_SCALE = 4096.0;  // +/-8g     (AFS_SEL = 2 -> tulis 0x10)
const float GYRO_SCALE  = 32.8;    // +/-1000dps (FS_SEL = 2 -> tulis 0x10)
// Catatan: range dinaikkan ke +/-1000 dps supaya putaran saat jatuh (bisa
// ~400-800 dps) tidak "mentok". Ambang deteksi putaran tetap 150 dps.

// ============ AMBANG DETEKSI (atur lewat uji coba) ============
const float IMPACT_G       = 3.0;    // dinaikkan dari 2.5 (duduk bisa ~2.2-2.6 g)
const float SPIN_DPS       = 150.0;
const unsigned long SPIN_WINDOW_MS = 500;
const float FALL_TILT_DEG  = 60.0;   // miring > 60 derajat dari posisi normalnya
const float STILL_DPS      = 120.0;  // "relatif diam" jika putaran di bawah ini
                                     // dinaikkan: orang yg baru jatuh pasti masih gerak sedikit
const float STILL_RATIO    = 0.4;    // cukup 40% sampel "diam" (sisanya boleh gerak kesakitan/bangun)
const unsigned long SETTLE_MS  = 1000;
const unsigned long CONFIRM_MS = 2000;
const unsigned long NOTIFY_AFTER_MS = 30000;  // kirim notifikasi jika alarm tak dibatalkan

// ============ WAKTU ============
const unsigned long SAMPLE_US          = 10000;  // 100 Hz
const unsigned long SHORT_PRESS_MAX_MS = 1500;
const unsigned long LONG_PRESS_MS      = 5000;
const unsigned long STATS_EVERY_MS     = 10000;
const unsigned long REMIND_EVERY_MS    = 30000;

// ============ VARIABEL ============
uint8_t mpuAddr = 0x68;
Preferences prefs;

// Offset kalibrasi sensor (disimpan di memori)
float axOff = 0, ayOff = 0, azOff = 0;   // satuan g
float gxOff = 0, gyOff = 0, gzOff = 0;   // satuan dps
bool  sensorCalOk = false;

// Arah gravitasi patokan saat orang ini berdiri normal (vektor satuan)
float refX = 0, refY = 0, refZ = 1;
bool  postureReady = false;

// Accel yang sudah dihaluskan (low-pass) untuk menghitung kemiringan
float fx = 0, fy = 0, fz = 1;
const float LPF_ALPHA = 0.05;

enum State { MONITOR, SETTLE, CONFIRM, ALARM };
State state = MONITOR;
unsigned long stateStartMs = 0;
unsigned long lastSpinMs = 0;
int   nTotal = 0, nStill = 0;
float tiltSum = 0;
bool  notified = false;

// Rekam nilai saat benturan jatuh (untuk ditampilkan / data presentasi)
float evtPeakA = 0, evtPeakG = 0;   // puncak selama gangguan berlangsung
float fallA = 0, fallG = 0;         // nilai yang "dibekukan" saat benturan terdeteksi
float fallTilt = 0;                 // rata-rata kemiringan saat konfirmasi
char  kodeKejadian[9] = "";         // kode unik kejadian (8 karakter hex)
volatile bool mpuHilang = false;      // MPU tidak menjawab -> dilaporkan ke dashboard
int gagalBaca = 0;                    // berapa kali berturut-turut MPU gagal dibaca
volatile bool matikanDariWeb = false; // diisi netTask saat dashboard menekan "matikan alarm"
volatile uint8_t kalDariWeb = 0;      // diisi netTask: 1 = kalibrasi sensor, 2 = postur (dari dashboard)
volatile bool sedangKal = false;      // kalibrasi sedang berjalan -> jangan ambil perintah baru

unsigned long lastSampleUs = 0;
bool  buzzOn = false;
unsigned long buzzToggleMs = 0;

bool  btnPrev = HIGH;
unsigned long btnDownMs = 0;
bool  longFired = false;

// Statistik untuk menyesuaikan ambang per orang ("mode rekam")
float periodMaxA = 0, periodMaxG = 0, allMaxA = 0, allMaxG = 0;
unsigned long lastStatsMs = 0, lastRemindMs = 0;

// ======================= FUNGSI DASAR MPU =======================
uint8_t findMPU() {
  for (uint8_t a = 0x68; a <= 0x69; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) return a;
  }
  return 0;
}

void writeReg(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(mpuAddr);
  Wire.write(reg);
  Wire.write(val);
  Wire.endTransmission(true);
}

// Baca data mentah (sudah dalam g & dps, BELUM dikurangi offset)
bool readRaw(float &ax, float &ay, float &az, float &gx, float &gy, float &gz) {
  Wire.beginTransmission(mpuAddr);
  Wire.write(REG_ACCEL_XOUT_H);
  Wire.endTransmission(true);
  if (Wire.requestFrom(mpuAddr, (uint8_t)14, (uint8_t)true) < 14) {
    while (Wire.available()) Wire.read();
    return false;
  }
  // Baca ke buffer dulu supaya urutan byte High/Low pasti benar
  uint8_t b[14];
  for (int i = 0; i < 14; i++) b[i] = Wire.read();

  ax = (int16_t)((b[0]  << 8) | b[1])  / ACCEL_SCALE;
  ay = (int16_t)((b[2]  << 8) | b[3])  / ACCEL_SCALE;
  az = (int16_t)((b[4]  << 8) | b[5])  / ACCEL_SCALE;
  // b[6], b[7] = suhu (dilewati)
  gx = (int16_t)((b[8]  << 8) | b[9])  / GYRO_SCALE;
  gy = (int16_t)((b[10] << 8) | b[11]) / GYRO_SCALE;
  gz = (int16_t)((b[12] << 8) | b[13]) / GYRO_SCALE;
  return true;
}

// Baca data yang sudah dikoreksi offset
bool readMPU(float &ax, float &ay, float &az, float &gx, float &gy, float &gz) {
  if (!readRaw(ax, ay, az, gx, gy, gz)) return false;
  ax -= axOff; ay -= ayOff; az -= azOff;
  gx -= gxOff; gy -= gyOff; gz -= gzOff;
  return true;
}

// ======================= JARINGAN (WiFi + HTTP) =======================
// loop() hanya "menitipkan" laporan ke antrian (cepat, tidak menunggu).
// netTask di core lain yang benar-benar mengirim ke server.
const unsigned long HEARTBEAT_MS = 30000;
const int KIRIM_ULANG_MAKS = 10;        // ~30 dtk mencoba kalau server/WiFi bermasalah

QueueHandle_t antrianLaporan;   // struct Laporan didefinisikan di atas (dekat #include)
QueueHandle_t antrianKal;       // struct LaporanKal

// Kirim JSON ke server, hasilnya kode HTTP (negatif = gagal tersambung)
int postJson(const char *path, const String &body, int batasMs) {
  if (WiFi.status() != WL_CONNECTED) return -1;
  HTTPClient http;
  http.setConnectTimeout(batasMs);
  http.setTimeout(batasMs);
  if (!http.begin(String(SERVER_URL) + path)) return -1;
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-API-Key", API_KEY);
  int code = http.POST(body);
  http.end();
  return code;
}

// Perkiraan isi baterai (%) dari tegangan LiPo. Hanya kira-kira.
int persenBaterai() {
  long mv = 0;
  for (int i = 0; i < 16; i++) mv += analogReadMilliVolts(BATERAI_PIN);
  float v = mv / 16.0 * 2.0 / 1000.0;   // x2 karena dibagi dua oleh R1 & R2
  const float V[] = {3.30, 3.60, 3.70, 3.80, 3.95, 4.15};
  const float P[] = {0, 10, 25, 50, 75, 100};
  if (v <= V[0]) return 0;
  for (int i = 1; i < 6; i++)
    if (v < V[i]) return (int)(P[i-1] + (v - V[i-1]) / (V[i] - V[i-1]) * (P[i] - P[i-1]));
  return 100;
}

// Daftar masalah alat untuk dashboard, dipisah koma (kosong = sehat)
String daftarMasalah() {
  String m;
  if (mpuHilang)                  m += "mpu,";
  else {
    if (!sensorCalOk)             m += "kal_sensor,";
    if (!postureReady)            m += "kal_postur,";
  }
  if (m.length()) m.remove(m.length() - 1);
  return m;
}

bool kirimHeartbeat() {
  String body = String("{\"perangkat\":\"") + DEVICE_ID + "\",\"rssi\":" + WiFi.RSSI()
              + ",\"masalah\":\"" + daftarMasalah() + "\"";
  if (BATERAI_PIN >= 0) body += String(",\"baterai\":") + persenBaterai();
  body += "}";
  return postJson("/api/heartbeat", body, 5000) == 200;
}

bool kirimTelemetri() {
  portENTER_CRITICAL(&kunciSensor);
  Sensor s = sensorTerakhir;
  sensorTerakhir.ada = false;       // jangan kirim data lama berulang kalau sensor macet
  portEXIT_CRITICAL(&kunciSensor);
  if (!s.ada) return true;
  char tilt[12] = "null";
  if (s.tilt >= 0) snprintf(tilt, sizeof(tilt), "%.1f", s.tilt);
  char body[200];
  snprintf(body, sizeof(body),
           "{\"perangkat\":\"%s\",\"ax\":%.3f,\"ay\":%.3f,\"az\":%.3f,\"gyro\":%.1f,\"tilt\":%s}",
           DEVICE_ID, s.ax, s.ay, s.az, s.gyro, tilt);
  return postJson("/api/telemetri", body, 1500) == 200;   // batas pendek: laporan jatuh jangan lama menunggu
}

// Tanya server: alarm dimatikan dari dashboard? (saat alarm)
// atau ada permintaan kalibrasi? (siap = sedang memantau, bukan alarm/kalibrasi)
void cekPerintah(bool siap) {
  if (WiFi.status() != WL_CONNECTED) return;
  char kode[9];
  memcpy(kode, kodeKejadian, sizeof(kode));
  HTTPClient http;
  http.setConnectTimeout(1500);
  http.setTimeout(1500);
  if (!http.begin(String(SERVER_URL) + "/api/perintah?perangkat=" + DEVICE_ID + (siap ? "&siap=1" : ""))) return;
  http.addHeader("X-API-Key", API_KEY);
  if (http.GET() == 200) {
    String r = http.getString();
    if (!siap && state == ALARM && kode[0] && r.indexOf(String("\"matikan\":\"") + kode + "\"") >= 0)
      matikanDariWeb = true;
    if (siap && r.indexOf("\"kalibrasi\":\"sensor\"") >= 0) kalDariWeb = 1;
    if (siap && r.indexOf("\"kalibrasi\":\"postur\"") >= 0) kalDariWeb = 2;
  }
  http.end();
}

bool kirimKalibrasi(const LaporanKal &k) {
  char body[120];
  snprintf(body, sizeof(body), "{\"perangkat\":\"%s\",\"jenis\":\"%s\",\"status\":\"%s\"}",
           DEVICE_ID, k.jenis, k.status);
  int code = postJson("/api/kalibrasi", body, 3000);
  Serial.printf("[NET] kalibrasi %s %s -> HTTP %d\n", k.jenis, k.status, code);
  return code == 200;
}

bool kirimLaporan(const Laporan &l) {
  char body[200];
  snprintf(body, sizeof(body),
           "{\"kode\":\"%s\",\"perangkat\":\"%s\",\"status\":\"%s\","
           "\"puncak_g\":%.2f,\"puncak_dps\":%.1f,\"tilt\":%.1f,\"rssi\":%d}",
           l.kode, DEVICE_ID, l.status, l.g, l.dps, l.tilt, (int)WiFi.RSSI());
  int code = postJson("/api/kejadian", body, 5000);
  Serial.printf("[NET] kirim %s (%s) -> HTTP %d\n", l.status, l.kode, code);
  return code == 200;
}

void netTask(void *) {
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  // Antena C3 Super Mini sering gagal konek di daya penuh; daya kecil justru stabil.
  WiFi.setTxPower(WIFI_POWER_8_5dBm);

  bool sudahTersambung = false;
  unsigned long lastHb = 0;
  bool hbPertama = true;
  unsigned long lastTel = 0, jedaTel = TELEMETRI_MS;
  unsigned long lastCek = 0;
  String masalahTerkirim = "";
  Laporan l;
  LaporanKal lk;

  for (;;) {
    bool tersambung = WiFi.status() == WL_CONNECTED;
    if (tersambung != sudahTersambung) {
      sudahTersambung = tersambung;
      if (tersambung) Serial.printf("[NET] WiFi tersambung, IP %s\n", WiFi.localIP().toString().c_str());
      else            Serial.println("[NET] WiFi terputus, mencoba lagi...");
    }

    // Laporan kejadian lebih penting -> diproses dulu
    if (xQueueReceive(antrianLaporan, &l, pdMS_TO_TICKS(100)) == pdTRUE) {
      for (int i = 0; i < KIRIM_ULANG_MAKS && !kirimLaporan(l); i++) {
        vTaskDelay(pdMS_TO_TICKS(3000));
      }
    }

    // Hasil kalibrasi: dicoba sekali (cukup untuk info di dashboard)
    if (xQueueReceive(antrianKal, &lk, 0) == pdTRUE) kirimKalibrasi(lk);

    // Perintah dari dashboard: tiap 1 dtk selama alarm, tiap 3 dtk saat memantau
    bool alarm = state == ALARM && !matikanDariWeb;
    bool siap  = state == MONITOR && !sedangKal && !kalDariWeb;
    if (tersambung && (alarm || siap) && millis() - lastCek >= (alarm ? 1000UL : 3000UL)) {
      lastCek = millis();
      cekPerintah(siap);
    }

    String masalah = daftarMasalah();   // berubah -> langsung kabari dashboard
    if (tersambung && (hbPertama || millis() - lastHb >= HEARTBEAT_MS || masalah != masalahTerkirim)) {
      if (kirimHeartbeat()) { hbPertama = false; masalahTerkirim = masalah; }
      lastHb = millis();   // kalau gagal, dicoba lagi di jadwal berikutnya
    }

    if (TELEMETRI_MS > 0 && tersambung && millis() - lastTel >= jedaTel
        && uxQueueMessagesWaiting(antrianLaporan) == 0) {
      lastTel = millis();
      jedaTel = kirimTelemetri() ? TELEMETRI_MS : 10000;   // server bermasalah -> jarangkan
    }
  }
}

// Dipanggil dari loop(): titip laporan ke antrian, tidak menunggu jaringan
void laporkan(const char *status) {
  Laporan l;
  strncpy(l.status, status, sizeof(l.status));
  l.status[sizeof(l.status) - 1] = '\0';
  memcpy(l.kode, kodeKejadian, sizeof(l.kode));
  l.g = fallA; l.dps = fallG; l.tilt = fallTilt;
  if (xQueueSend(antrianLaporan, &l, 0) != pdTRUE)
    Serial.println("[NET] Antrian penuh, laporan dilewati.");
}

void laporKal(const char *jenis, const char *status) {
  LaporanKal k;
  strncpy(k.jenis, jenis, sizeof(k.jenis));   k.jenis[sizeof(k.jenis) - 1] = '\0';
  strncpy(k.status, status, sizeof(k.status)); k.status[sizeof(k.status) - 1] = '\0';
  xQueueSend(antrianKal, &k, 0);
}

// ======================= BUZZER =======================
void beep(int times, int onMs, int offMs) {
  for (int i = 0; i < times; i++) {
    digitalWrite(BUZZER_PIN, HIGH); delay(onMs);
    digitalWrite(BUZZER_PIN, LOW);  delay(offMs);
  }
}

void updateAlarmBuzzer() {
  if (state != ALARM) return;
  if (millis() - buzzToggleMs >= 300) {      // bunyi putus-putus tanpa delay
    buzzToggleMs = millis();
    buzzOn = !buzzOn;
    digitalWrite(BUZZER_PIN, buzzOn ? HIGH : LOW);
  }
}

void startAlarm() {
  state = ALARM;
  stateStartMs = millis();
  notified = false;
  matikanDariWeb = false;
  snprintf(kodeKejadian, sizeof(kodeKejadian), "%08lx", (unsigned long)esp_random());
  Serial.println("!!! JATUH TERKONFIRMASI - ALARM !!! (tekan tombol singkat untuk membatalkan)");
  laporkan("alarm");
}

void stopAlarm() {
  digitalWrite(BUZZER_PIN, LOW);
  buzzOn = false;
  state = MONITOR;
  Serial.println(">> Alarm dibatalkan oleh pengguna.");
  laporkan("dibatalkan");
}

// ======================= SIMPAN / MUAT KALIBRASI =======================
void saveSensorCal() {
  prefs.putFloat("axo", axOff); prefs.putFloat("ayo", ayOff); prefs.putFloat("azo", azOff);
  prefs.putFloat("gxo", gxOff); prefs.putFloat("gyo", gyOff); prefs.putFloat("gzo", gzOff);
  prefs.putBool("sens_ok", true);
}

void savePosture() {
  prefs.putFloat("rx", refX); prefs.putFloat("ry", refY); prefs.putFloat("rz", refZ);
  prefs.putFloat("gxo", gxOff); prefs.putFloat("gyo", gyOff); prefs.putFloat("gzo", gzOff);
  prefs.putBool("post_ok", true);
}

void loadCal() {
  sensorCalOk  = prefs.getBool("sens_ok", false);
  postureReady = prefs.getBool("post_ok", false);
  axOff = prefs.getFloat("axo", 0); ayOff = prefs.getFloat("ayo", 0); azOff = prefs.getFloat("azo", 0);
  gxOff = prefs.getFloat("gxo", 0); gyOff = prefs.getFloat("gyo", 0); gzOff = prefs.getFloat("gzo", 0);
  refX  = prefs.getFloat("rx", 0);  refY  = prefs.getFloat("ry", 0);  refZ  = prefs.getFloat("rz", 1);
}

// ======================= KALIBRASI SENSOR (di meja) =======================
// jedaMs: waktu untuk meletakkan alat (tombol: 10 dtk; dashboard: alat sudah diletakkan, 3 dtk)
void calibrateSensorFlat(unsigned long jedaMs) {
  Serial.println(">> KALIBRASI SENSOR: lepas alat dari sabuk, letakkan DATAR di meja,");
  Serial.printf("   chip menghadap ATAS, jangan disentuh. Mulai dalam %lu detik...\n", jedaMs / 1000);
  laporKal("sensor", "mulai");
  beep(3, 100, 150);
  delay(jedaMs);
  beep(1, 100, 0);

  double s[6] = {0};
  int ok = 0, bad = 0;
  for (int i = 0; i < 1000; i++) {
    float v[6];
    if (readRaw(v[0], v[1], v[2], v[3], v[4], v[5])) {
      float a = sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]);
      if (fabs(a - 1.0) > 0.1) bad++;        // alat tersenggol/bergerak
      for (int j = 0; j < 6; j++) s[j] += v[j];
      ok++;
    }
    delay(3);
  }

  float meanZ = (ok > 0) ? s[2] / ok : 0;
  if (ok < 500 || bad > ok / 10 || fabs(meanZ - 1.0) > 0.2) {
    Serial.println("   GAGAL: alat bergerak atau tidak datar/chip tidak menghadap atas. Ulangi.");
    laporKal("sensor", "gagal");
    beep(1, 1000, 0);
    return;
  }

  axOff = s[0] / ok;
  ayOff = s[1] / ok;
  azOff = meanZ - 1.0;      // sumbu Z seharusnya 1 g saat datar
  gxOff = s[3] / ok;
  gyOff = s[4] / ok;
  gzOff = s[5] / ok;
  sensorCalOk = true;
  saveSensorCal();

  Serial.printf("   Selesai & disimpan. Offset accel(g): %.3f, %.3f, %.3f | gyro(dps): %.2f, %.2f, %.2f\n",
                axOff, ayOff, azOff, gxOff, gyOff, gzOff);
  Serial.println("   Pasang kembali di sabuk, lalu lakukan kalibrasi POSTUR (tekan singkat / dashboard).");
  laporKal("sensor", "berhasil");
  beep(2, 100, 150);
}

// ======================= KALIBRASI POSTUR (di tubuh) =======================
void calibratePosture() {
  Serial.println(">> KALIBRASI POSTUR: berdiri dalam posisi NORMAL sehari-hari");
  Serial.println("   (boleh bungkuk / pakai tongkat seperti biasa), lalu DIAM...");
  laporKal("postur", "mulai");
  beep(1, 100, 0);
  delay(2000);              // jeda setelah menekan tombol supaya badan tenang

  double sa[3] = {0}, sg[3] = {0};
  int ok = 0, moving = 0;
  for (int i = 0; i < 300; i++) {          // 300 sampel x 10 ms = 3 detik
    float ax, ay, az, gx, gy, gz;
    if (readRaw(ax, ay, az, gx, gy, gz)) {
      float cx = ax - axOff, cy = ay - ayOff, cz = az - azOff;
      float a  = sqrt(cx*cx + cy*cy + cz*cz);
      float dx = gx - gxOff, dy = gy - gyOff, dz = gz - gzOff;
      float g  = sqrt(dx*dx + dy*dy + dz*dz);
      if (fabs(a - 1.0) > 0.25 || g > 50.0) moving++;  // longgar: tubuh berdiri pasti sedikit goyang
      sa[0] += cx; sa[1] += cy; sa[2] += cz;
      sg[0] += gx; sg[1] += gy; sg[2] += gz;
      ok++;
    }
    delay(10);
  }

  if (ok < 200 || moving > ok * 3 / 10) {   // toleransi dinaikkan dari 10% -> 30%
    Serial.println("   GAGAL: terlalu banyak gerakan. Berdiri diam lalu ulangi.");
    laporKal("postur", "gagal");
    beep(1, 1000, 0);
    return;
  }

  float mx = sa[0] / ok, my = sa[1] / ok, mz = sa[2] / ok;
  float m  = sqrt(mx*mx + my*my + mz*mz);
  refX = mx / m; refY = my / m; refZ = mz / m;   // jadikan vektor satuan

  // Saat diam, rata-rata gyro = bias gyro -> sekalian perbarui offset gyro
  gxOff = sg[0] / ok; gyOff = sg[1] / ok; gzOff = sg[2] / ok;

  fx = refX; fy = refY; fz = refZ;               // reset filter
  postureReady = true;
  savePosture();

  Serial.printf("   Selesai & disimpan. Arah gravitasi patokan: %.3f, %.3f, %.3f\n", refX, refY, refZ);
  laporKal("postur", "berhasil");
  beep(2, 100, 150);
}

// Sudut (derajat) antara arah gravitasi sekarang dan posisi normal orang ini
float tiltFromRef(float x, float y, float z) {
  float m = sqrt(x*x + y*y + z*z);
  if (m < 0.01) return 0;
  float c = (x*refX + y*refY + z*refZ) / m;
  c = constrain(c, -1.0f, 1.0f);
  return acos(c) * 180.0 / PI;
}

// ======================= TOMBOL =======================
void handleButton() {
  bool b = digitalRead(BUTTON_PIN);
  unsigned long now = millis();

  if (b == LOW && btnPrev == HIGH) {       // mulai ditekan
    btnDownMs = now;
    longFired = false;
  }

  if (b == LOW && !longFired && now - btnDownMs >= LONG_PRESS_MS) {   // ditahan 5 dtk
    longFired = true;
    if (state != ALARM) {
      sedangKal = true;
      calibrateSensorFlat(10000);
      sedangKal = false;
      lastSampleUs = micros();
    }
  }

  if (b == HIGH && btnPrev == LOW) {       // dilepas
    unsigned long d = now - btnDownMs;
    if (!longFired && d >= 50 && d <= SHORT_PRESS_MAX_MS) {
      if (state == ALARM) {
        stopAlarm();
      } else {
        state = MONITOR;
        sedangKal = true;
        calibratePosture();
        sedangKal = false;
        lastSampleUs = micros();
      }
    }
  }
  btnPrev = digitalRead(BUTTON_PIN);
}

// ======================= SETUP =======================
void setup() {
  Serial.begin(115200);
  delay(1000);

  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);
  pinMode(BUTTON_PIN, INPUT_PULLUP);

  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(100000);

  prefs.begin("jatuh_cfg", false);
  loadCal();

  // C3 cuma 1 core: task jaringan berbagi waktu dengan loop(); HTTP menunggu
  // tanpa memblokir loop(), jadi deteksi tetap jalan.
  // Dinyalakan sebelum cek MPU supaya masalah sensor tetap terlapor ke dashboard.
  antrianLaporan = xQueueCreate(8, sizeof(Laporan));
  antrianKal     = xQueueCreate(4, sizeof(LaporanKal));
  xTaskCreatePinnedToCore(netTask, "net", 8192, nullptr, 1, nullptr, 0);
  Serial.printf("Perangkat %s, server %s\n", DEVICE_ID, SERVER_URL);

  uint8_t found = findMPU();
  if (found == 0) {
    mpuHilang = true;
    Serial.println("MPU tidak ditemukan. Cek wiring lalu tekan reset.");
    while (true) { beep(3, 100, 100); delay(2000); }
  }
  mpuAddr = found;
  Serial.printf("MPU di 0x%02X\n", mpuAddr);

  writeReg(REG_PWR_MGMT_1, 0x01);   // bangun + clock dari PLL gyro X (disarankan datasheet hal. 40)
  delay(100);
  writeReg(REG_CONFIG, 0x03);       // DLPF 44 Hz: cocok dengan pembacaan 100 Hz (hal. 13)
  writeReg(REG_SMPLRT_DIV, 9);      // 1 kHz / (1 + 9) = 100 Hz (hal. 12)
  writeReg(REG_ACCEL_CONFIG, 0x10); // +/-8g
  writeReg(REG_GYRO_CONFIG, 0x10);  // +/-1000 dps (cocok dgn GYRO_SCALE 32.8)
  delay(100);

  if (!sensorCalOk)
    Serial.println("Info: kalibrasi SENSOR belum pernah dilakukan (dashboard, atau tahan tombol 5 dtk; alat di meja).");
  if (postureReady) {
    fx = refX; fy = refY; fz = refZ;
    Serial.println("Kalibrasi postur dimuat dari memori.");
  } else {
    Serial.println("PERLU kalibrasi POSTUR: pasang di sabuk, berdiri normal, tekan tombol singkat / dashboard.");
  }


  beep(1, 300, 0);   // tanda alat siap
  lastSampleUs = micros();
  lastStatsMs = lastRemindMs = millis();
}

// ======================= LOOP =======================
void loop() {
  handleButton();
  updateAlarmBuzzer();

  // Kalibrasi diminta dari dashboard (hanya saat memantau, tidak saat ada kejadian/alarm)
  if (kalDariWeb && state == MONITOR) {
    uint8_t jenis = kalDariWeb;
    sedangKal = true;
    kalDariWeb = 0;
    Serial.println(">> Kalibrasi diminta dari dashboard.");
    if (jenis == 1) calibrateSensorFlat(3000);
    else            calibratePosture();
    sedangKal = false;
    lastSampleUs = micros();
    return;
  }

  // Jaga pembacaan tetap 100 Hz tanpa delay() supaya tombol & buzzer tetap responsif
  unsigned long nowUs = micros();
  if (nowUs - lastSampleUs < SAMPLE_US) return;
  lastSampleUs += SAMPLE_US;
  if (nowUs - lastSampleUs > SAMPLE_US * 5) lastSampleUs = nowUs;   // kalau tertinggal jauh

  float ax, ay, az, gx, gy, gz;
  if (!readMPU(ax, ay, az, gx, gy, gz)) {
    if (++gagalBaca == 100 && !mpuHilang) {   // 1 dtk tidak terbaca -> kabel lepas?
      mpuHilang = true;
      Serial.println("!! MPU berhenti menjawab. Cek kabel.");
    }
    return;
  }
  if (mpuHilang) Serial.println(">> MPU terbaca lagi.");
  gagalBaca = 0;
  mpuHilang = false;

  float aMag = sqrt(ax*ax + ay*ay + az*az);
  float gMag = sqrt(gx*gx + gy*gy + gz*gz);

  // Haluskan accel supaya kemiringan tidak terganggu lonjakan benturan
  fx += LPF_ALPHA * (ax - fx);
  fy += LPF_ALPHA * (ay - fy);
  fz += LPF_ALPHA * (az - fz);
  float tilt = postureReady ? tiltFromRef(fx, fy, fz) : 0;

  unsigned long now = millis();
  if (gMag > SPIN_DPS) lastSpinMs = now;

  portENTER_CRITICAL(&kunciSensor);
  sensorTerakhir = {ax, ay, az, gMag, postureReady ? tilt : -1.0f, true};
  portEXIT_CRITICAL(&kunciSensor);

  // Untuk Serial Plotter - dihentikan sementara saat sedang proses deteksi/alarm
  // supaya log angka benturan jatuh tidak tenggelam oleh aliran data biasa.
  if (state == MONITOR)
    Serial.printf("aMag:%.2f\tgMag:%.1f\ttilt:%.1f\n", aMag, gMag, tilt);

  switch (state) {
    case MONITOR:
      // Statistik aktivitas normal (untuk menyesuaikan ambang per orang)
      if (aMag > periodMaxA) periodMaxA = aMag;
      if (gMag > periodMaxG) periodMaxG = gMag;
      if (now - lastStatsMs >= STATS_EVERY_MS) {
        if (periodMaxA > allMaxA) allMaxA = periodMaxA;
        if (periodMaxG > allMaxG) allMaxG = periodMaxG;
        Serial.printf("# STAT 10 dtk: maxA=%.2f g maxG=%.0f dps | sejak nyala: maxA=%.2f g maxG=%.0f dps\n",
                      periodMaxA, periodMaxG, allMaxA, allMaxG);
        periodMaxA = periodMaxG = 0;
        lastStatsMs = now;
      }

      if (!postureReady) {
        if (now - lastRemindMs >= REMIND_EVERY_MS) {
          Serial.println("PERLU kalibrasi POSTUR (tombol singkat / dashboard, saat berdiri normal).");
          beep(2, 80, 120);
          lastRemindMs = now;
          lastSampleUs = micros();
        }
        break;   // deteksi belum aktif tanpa patokan postur
      }

      // Lacak puncak selama ada gangguan; reset saat tubuh kembali tenang,
      // supaya puncak yang terekam benar-benar dari peristiwa benturan ini.
      if (aMag > evtPeakA) evtPeakA = aMag;
      if (gMag > evtPeakG) evtPeakG = gMag;
      if (aMag < 1.3 && gMag < 50.0) { evtPeakA = aMag; evtPeakG = gMag; }

      if (aMag > IMPACT_G && (now - lastSpinMs) <= SPIN_WINDOW_MS) {
        fallA = evtPeakA;        // bekukan nilai puncak saat jatuh
        fallG = evtPeakG;
        Serial.println("================ BENTURAN TERDETEKSI ================");
        Serial.printf(">> aMag jatuh (puncak) : %.2f g\n", fallA);
        Serial.printf(">> gMag jatuh (puncak) : %.1f dps\n", fallG);
        Serial.println(">> Output streaming DIHENTIKAN. Menunggu badan tenang...");
        state = SETTLE;
        stateStartMs = now;
      }
      break;

    case SETTLE:
      if (now - stateStartMs >= SETTLE_MS) {
        state = CONFIRM;
        stateStartMs = now;
        nTotal = nStill = 0;
        tiltSum = 0;
      }
      break;

    case CONFIRM:
      nTotal++;
      if (gMag < STILL_DPS) nStill++;
      tiltSum += tilt;
      if (now - stateStartMs >= CONFIRM_MS) {
        float avgTilt    = tiltSum / nTotal;
        float stillRatio = (float)nStill / nTotal;
        Serial.printf(">> Konfirmasi: tilt rata-rata=%.1f deg, diam=%.0f%%\n", avgTilt, stillRatio * 100);
        Serial.printf(">> Data benturan: aMag=%.2f g, gMag=%.1f dps\n", fallA, fallG);
        if (avgTilt > FALL_TILT_DEG && stillRatio >= STILL_RATIO) {
          fallTilt = avgTilt;
          startAlarm();
        } else {
          Serial.println(">> Bukan jatuh (badan tidak rebah / masih bergerak aktif).");
          Serial.println(">> Output streaming DILANJUTKAN. Kembali memantau.");
          evtPeakA = evtPeakG = 0;   // siap untuk peristiwa berikutnya
          state = MONITOR;
        }
      }
      break;

    case ALARM:
      if (matikanDariWeb) {      // keluarga menekan "matikan alarm" di dashboard
        matikanDariWeb = false;
        digitalWrite(BUZZER_PIN, LOW);
        buzzOn = false;
        state = MONITOR;
        evtPeakA = evtPeakG = 0;
        Serial.println(">> Alarm dimatikan dari dashboard. Kembali memantau.");
        laporkan("alarm_mati");  // konfirmasi ke server: buzzer benar-benar sudah berhenti
        break;
      }
      if (!notified && now - stateStartMs >= NOTIFY_AFTER_MS) {
        notified = true;
        Serial.println(">> Alarm tidak dibatalkan 30 dtk -> status DARURAT dikirim ke server.");
        laporkan("darurat");   // dashboard keluarga menampilkan peringatan darurat
      }
      break;
  }
}

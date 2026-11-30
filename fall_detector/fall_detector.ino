/*
 * ============================================================
 *  FALL DETECTOR untuk LANSIA  (dipasang di ikat pinggang)
 *  ESP32 + MPU6050 + Buzzer + Tombol Batal + Notifikasi Telegram
 * ============================================================
 *
 *  LIBRARY yang perlu di-install (Arduino IDE -> Library Manager):
 *    - Adafruit MPU6050
 *    - Adafruit Unified Sensor
 *    - UniversalTelegramBot  (oleh Brian Lough)
 *    - ArduinoJson           (dependency UniversalTelegramBot)
 *
 *  Board: ESP32 Dev Module
 *
 *  WIRING:
 *    MPU6050 VCC -> ESP32 3V3        Buzzer (+) -> GPIO 13
 *    MPU6050 GND -> ESP32 GND        Buzzer (-) -> GND
 *    MPU6050 SCL -> GPIO 22          Tombol      -> GPIO 14 <-> GND
 *    MPU6050 SDA -> GPIO 21          (pakai INPUT_PULLUP, tekan = LOW)
 *    MPU6050 AD0 -> GND  (alamat 0x68)
 * ============================================================
 */

#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <math.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <UniversalTelegramBot.h>

// ===================== KONFIGURASI =====================
// --- WiFi ---
const char* WIFI_SSID     = "NAMA_WIFI";
const char* WIFI_PASSWORD = "PASSWORD_WIFI";

// --- Telegram ---
// 1. Chat dengan @BotFather -> /newbot -> salin TOKEN
// 2. Chat dengan @myidbot atau @userinfobot -> salin Chat ID (angka)
const char* BOT_TOKEN = "ISI_TOKEN_BOT_TELEGRAM";
const char* CHAT_ID   = "ISI_CHAT_ID_KELUARGA";

// --- Pin ---
const int PIN_BUZZER = 13;
const int PIN_BUTTON = 14;   // tombol batal (ke GND)

// --- DEBUG: set true untuk cetak nilai sensor tiap detik (kalibrasi) ---
#define DEBUG true

// --- USE_WIFI: set false untuk tes tanpa WiFi (hindari brownout saat uji sensor) ---
#define USE_WIFI false

// --- Ambang batas deteksi (kalibrasi sesuai uji coba) ---
const float FREEFALL_THRESHOLD = 3.0;    // m/s^2 (~0.3g) fase melayang
const float IMPACT_THRESHOLD   = 25.0;   // m/s^2 (~2.5g) fase benturan
const float GYRO_THRESHOLD     = 3.5;    // rad/s rotasi cepat saat jatuh
const unsigned long STILL_TIME = 2000;   // ms harus diam setelah impact
const float STILL_RANGE        = 2.5;    // toleransi "diam" di sekitar 1g (9.8)
const unsigned long FREEFALL_WINDOW = 1000; // ms batas waktu antara freefall->impact

// --- Jeda konfirmasi sebelum kirim alarm (detik) ---
const unsigned long COUNTDOWN_MS = 15000; // lansia punya 15 dtk untuk batalkan
// =======================================================

Adafruit_MPU6050 mpu;
WiFiClientSecure secured_client;
UniversalTelegramBot bot(BOT_TOKEN, secured_client);

// --- State machine deteksi ---
enum State { IDLE, FREEFALL, IMPACT, COUNTDOWN };
State state = IDLE;

unsigned long freefallTime = 0;
unsigned long impactTime    = 0;
unsigned long countdownStart = 0;
unsigned long lastBeep = 0;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  digitalWrite(PIN_BUZZER, LOW);

  Wire.begin(21, 22);
  if (!mpu.begin()) {
    Serial.println("MPU6050 tidak ditemukan! Cek wiring.");
    while (1) { beepError(); }
  }
  mpu.setAccelerometerRange(MPU6050_RANGE_16_G); // range besar agar impact tidak clipping
  mpu.setGyroRange(MPU6050_RANGE_500_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_44_HZ);

#if USE_WIFI
  connectWiFi();
  secured_client.setInsecure(); // sederhana; untuk produksi gunakan root CA Telegram
#endif

  Serial.println("Fall detector siap.");
  beepOk();
  // pesan "aktif" dikirim nanti saat WiFi benar-benar terhubung (lihat maintainWiFi),
  // supaya setup tidak nge-block kalau WiFi belum siap.
}

void loop() {
#if USE_WIFI
  maintainWiFi();   // non-blocking: coba reconnect sesekali tanpa menghambat deteksi
#endif

  sensors_event_t a, g, temp;
  mpu.getEvent(&a, &g, &temp);

  // magnitudo percepatan & rotasi
  float aMag = sqrt(a.acceleration.x * a.acceleration.x +
                    a.acceleration.y * a.acceleration.y +
                    a.acceleration.z * a.acceleration.z);
  float gMag = sqrt(g.gyro.x * g.gyro.x +
                    g.gyro.y * g.gyro.y +
                    g.gyro.z * g.gyro.z);

  unsigned long now = millis();

#if DEBUG
  static unsigned long lastDbg = 0;
  if (now - lastDbg > 1000) {
    lastDbg = now;
    Serial.print("aMag="); Serial.print(aMag, 2);
    Serial.print(" m/s^2  gMag="); Serial.print(gMag, 2);
    Serial.print(" rad/s  state="); Serial.println(state);
  }
#endif

  switch (state) {

    case IDLE:
      // Fase 1: deteksi free fall (percepatan mendekati 0)
      if (aMag < FREEFALL_THRESHOLD) {
        state = FREEFALL;
        freefallTime = now;
        Serial.println("[1] Free fall terdeteksi...");
      }
      break;

    case FREEFALL:
      // Fase 2: impact + rotasi cepat dalam jendela waktu
      if (now - freefallTime > FREEFALL_WINDOW) {
        state = IDLE; // terlalu lama, bukan jatuh
      } else if (aMag > IMPACT_THRESHOLD && gMag > GYRO_THRESHOLD) {
        state = IMPACT;
        impactTime = now;
        Serial.println("[2] Impact + rotasi terdeteksi, cek apakah diam...");
      }
      break;

    case IMPACT:
      // Fase 3: tubuh harus DIAM beberapa detik setelah impact
      {
        bool isStill = (aMag > (9.8 - STILL_RANGE) && aMag < (9.8 + STILL_RANGE)
                        && gMag < 1.0);
        if (!isStill) {
          // masih bergerak -> orang masih aktif, kemungkinan bukan jatuh serius
          state = IDLE;
          Serial.println("    Masih bergerak, batal.");
        } else if (now - impactTime > STILL_TIME) {
          // JATUH terkonfirmasi -> mulai hitung mundur konfirmasi
          state = COUNTDOWN;
          countdownStart = now;
          Serial.println("[3] JATUH terkonfirmasi! Hitung mundur konfirmasi...");
        }
      }
      break;

    case COUNTDOWN:
      // Fase 4: beri waktu lansia menekan tombol batal
      // Buzzer bunyi berkedip sebagai peringatan
      if (now - lastBeep > 400) {
        digitalWrite(PIN_BUZZER, !digitalRead(PIN_BUZZER));
        lastBeep = now;
      }

      if (digitalRead(PIN_BUTTON) == LOW) {
        // tombol ditekan -> alarm palsu, batalkan
        digitalWrite(PIN_BUZZER, LOW);
        state = IDLE;
        Serial.println("    Dibatalkan oleh pengguna (alarm palsu).");
        beepOk();
      } else if (now - countdownStart > COUNTDOWN_MS) {
        // waktu habis, tidak dibatalkan -> KIRIM ALARM
        digitalWrite(PIN_BUZZER, HIGH);
        sendFallAlert(a);
        delay(1500);
        digitalWrite(PIN_BUZZER, LOW);
        state = IDLE;
      }
      break;
  }

  delay(20); // ~50 Hz sampling
}

// ===================== FUNGSI BANTU =====================

// Dipanggil sekali di setup: mulai koneksi (tidak menunggu sampai selesai)
void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.println("Mencoba konek WiFi di background...");
}

// Dipanggil tiap loop: TIDAK memblokir. Hanya coba reconnect tiap 10 detik
// kalau terputus. Deteksi jatuh & buzzer tetap jalan normal walau WiFi mati.
void maintainWiFi() {
  static unsigned long lastTry = 0;
  static bool wasConnected = false;

  if (WiFi.status() == WL_CONNECTED) {
    if (!wasConnected) {
      wasConnected = true;
      Serial.println("WiFi terhubung. IP: " + WiFi.localIP().toString());
      bot.sendMessage(CHAT_ID, "Alat deteksi jatuh AKTIF dan siap memantau.", "");
    }
    return;
  }

  // belum/putus koneksi
  if (wasConnected) { wasConnected = false; Serial.println("WiFi terputus."); }
  if (millis() - lastTry > 10000) {
    lastTry = millis();
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);  // trigger, tak ditunggu
  }
}

void sendFallAlert(sensors_event_t a) {
  Serial.println("!!! MENGIRIM NOTIFIKASI JATUH !!!");
  String msg = "PERINGATAN!\n";
  msg += "Terdeteksi JATUH pada lansia yang dipantau.\n";
  msg += "Segera periksa kondisinya.\n";
  msg += "(Orientasi akhir X:" + String(a.acceleration.x, 1) +
         " Y:" + String(a.acceleration.y, 1) +
         " Z:" + String(a.acceleration.z, 1) + ")";

#if USE_WIFI
  if (WiFi.status() == WL_CONNECTED) {
    bool ok = bot.sendMessage(CHAT_ID, msg, "");
    Serial.println(ok ? "Notifikasi terkirim." : "Gagal kirim notifikasi.");
  } else {
    Serial.println("WiFi tidak tersedia, notifikasi tidak terkirim.");
  }
#else
  Serial.println("(USE_WIFI=false) notifikasi dilewati saat tes.");
#endif
}

void beepOk() {
  for (int i = 0; i < 2; i++) {
    digitalWrite(PIN_BUZZER, HIGH); delay(80);
    digitalWrite(PIN_BUZZER, LOW);  delay(80);
  }
}

void beepError() {
  digitalWrite(PIN_BUZZER, HIGH); delay(400);
  digitalWrite(PIN_BUZZER, LOW);  delay(400);
}

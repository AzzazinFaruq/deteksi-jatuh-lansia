/*
 * MPU6050 - Dasar Deteksi Jatuh untuk Lansia (dipasang di sabuk)
 * ESP32: VCC->3V3, GND->GND, SCL->GPIO22, SDA->GPIO21, AD0->GND
 *
 * Perubahan penting dari versi awal:
 *  - Accel range dinaikkan ke +/-8g  (impact jatuh bisa 3-6g)
 *  - Sampling cepat ~100 Hz (delay 10 ms), bukan 2 detik
 *  - Ada rutin kalibrasi offset saat start (alat harus DIAM & DATAR)
 *  - Hitung magnitudo accel + gyro untuk deteksi jatuh
 */
#include <Wire.h>
#include <math.h>

const uint8_t PWR_MGMT_1    = 0x6B;
const uint8_t ACCEL_XOUT_H  = 0x3B;
const uint8_t WHO_AM_I      = 0x75;
const uint8_t ACCEL_CONFIG  = 0x1C;   // atur range accel
const uint8_t GYRO_CONFIG   = 0x1B;   // atur range gyro

const int BUZZER_PIN = 23;            // kabel merah buzzer ke sini (hitam ke GND)

uint8_t mpuAddr = 0x68;

// --- Skala sesuai range yang dipilih ---
// Accel +/-8g  => 4096 LSB/g   (0x10 di ACCEL_CONFIG)
// Gyro  +/-500 dps => 65.5 LSB/dps (0x08 di GYRO_CONFIG)
const float ACCEL_SCALE = 4096.0;
const float GYRO_SCALE  = 32,8;

// --- Offset hasil kalibrasi (diisi saat setup) ---
float axOff = 0, ayOff = 0, azOff = 0;   // dalam satuan g
float gxOff = 0, gyOff = 0, gzOff = 0;   // dalam satuan dps

// --- Ambang deteksi jatuh (atur lewat uji coba) ---
const float IMPACT_G   = 3;    // lonjakan accel saat benturan
const float FREEFALL_G = 0.4;    // accel mendekati 0 saat melayang
const float SPIN_DPS   = 150.0;  // rotasi besar saat jatuh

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

// Baca 1x data mentah -> konversi ke g & dps (sudah dikurangi offset)
bool readMPU(float &ax, float &ay, float &az,
             float &gx, float &gy, float &gz) {
  Wire.beginTransmission(mpuAddr);
  Wire.write(ACCEL_XOUT_H);
  Wire.endTransmission(true);
  if (Wire.requestFrom(mpuAddr, (uint8_t)14, (uint8_t)true) < 14) {
    while (Wire.available()) Wire.read();
    return false;
  }
  int16_t rax = (Wire.read() << 8) | Wire.read();
  int16_t ray = (Wire.read() << 8) | Wire.read();
  int16_t raz = (Wire.read() << 8) | Wire.read();
  (void)((Wire.read() << 8) | Wire.read());   // lewati suhu
  int16_t rgx = (Wire.read() << 8) | Wire.read();
  int16_t rgy = (Wire.read() << 8) | Wire.read();
  int16_t rgz = (Wire.read() << 8) | Wire.read();

  ax = rax / ACCEL_SCALE - axOff;
  ay = ray / ACCEL_SCALE - ayOff;
  az = raz / ACCEL_SCALE - azOff;
  gx = rgx / GYRO_SCALE  - gxOff;
  gy = rgy / GYRO_SCALE  - gyOff;
  gz = rgz / GYRO_SCALE  - gzOff;
  return true;
}

void calibrate(int samples = 1500) {
  Serial.println(">> KALIBRASI: letakkan alat DATAR & DIAM, jangan disentuh...");
  delay(2000);

  double sax = 0, say = 0, saz = 0, sgx = 0, sgy = 0, sgz = 0;
  int ok = 0;
  for (int i = 0; i < samples; i++) {
    float ax, ay, az, gx, gy, gz;
    // sementara offset = 0 supaya baca nilai mentah apa adanya
    if (readMPU(ax, ay, az, gx, gy, gz)) {
      sax += ax; say += ay; saz += az;
      sgx += gx; sgy += gy; sgz += gz;
      ok++;
    }
    delay(3);
  }
  if (ok == 0) { Serial.println("Kalibrasi gagal, sensor tak terbaca."); return; }

  axOff = sax / ok;
  ayOff = say / ok;
  azOff = saz / ok - 1.0;   // sumbu Z seharusnya 1g (gravitasi)
  gxOff = sgx / ok;
  gyOff = sgy / ok;
  gzOff = sgz / ok;

  Serial.println(">> Kalibrasi selesai. Offset:");
  Serial.print("  accel g: "); Serial.print(axOff,3); Serial.print(", ");
  Serial.print(ayOff,3); Serial.print(", "); Serial.println(azOff,3);
  Serial.print("  gyro dps: "); Serial.print(gxOff,2); Serial.print(", ");
  Serial.print(gyOff,2); Serial.print(", "); Serial.println(gzOff,2);
}

void setup() {
  Serial.begin(115200);
  delay(1000);

  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);   // buzzer mati saat mulai

  pinMode(21, INPUT_PULLUP);
  pinMode(22, INPUT_PULLUP);
  Wire.begin(21, 22);
  Wire.setClock(100000);   // 100kHz, cukup untuk 100Hz sampling

  uint8_t found = findMPU();
  if (found == 0) {
    Serial.println("MPU tidak ditemukan. Cek wiring.");
    return;
  }
  mpuAddr = found;
  Serial.print("MPU di 0x"); Serial.println(mpuAddr, HEX);

  writeReg(PWR_MGMT_1, 0x00);    // bangunkan
  delay(100);
  writeReg(ACCEL_CONFIG, 0x10);  // +/-8g
  writeReg(GYRO_CONFIG, 0x08);   // +/-500 dps
  delay(100);

  calibrate();
}

void loop() {
  float ax, ay, az, gx, gy, gz;
  if (!readMPU(ax, ay, az, gx, gy, gz)) { delay(10); return; }

  float aMag = sqrt(ax*ax + ay*ay + az*az);   // ~1.0 saat diam
  float gMag = sqrt(gx*gx + gy*gy + gz*gz);   // ~0 saat diam

  // Indikator kasar untuk dipantau di Serial Plotter
  Serial.print("aMag:"); Serial.print(aMag, 2);
  Serial.print("\tgMag:"); Serial.println(gMag, 1);

  // --- Deteksi jatuh sederhana (sebagai titik awal) ---
  if (aMag > IMPACT_G && gMag > SPIN_DPS) {
    Serial.println("!!! KEMUNGKINAN JATUH TERDETEKSI !!!");
    // bunyikan buzzer: 3x "tiiit" biar jelas kedengeran
    for (int i = 0; i < 3; i++) {
      digitalWrite(BUZZER_PIN, HIGH);
      delay(2000);
      digitalWrite(BUZZER_PIN, LOW);
      delay(150);
    }
    // TODO: nanti tambah konfirmasi "diam + orientasi berubah" selama ~2 dtk
    //       lalu kirim notifikasi ke keluarga (WiFi / GSM)
  }

  delay(10);   // ~100 Hz
}

/*
 * Baca MPU6050 - versi paling simpel
 * Cuma baca accel + gyro, tampilkan di Serial Monitor (115200)
 * Wiring: VCC->3V3, GND->GND, SCL->GPIO22, SDA->GPIO21
 */
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <Wire.h>

Adafruit_MPU6050 mpu;

void setup() {
  Serial.begin(115200);
  delay(1000);
  Wire.begin(21, 22);

  if (!mpu.begin()) {
    Serial.println("MPU6050 tidak ditemukan! Cek wiring.");
    while (1) delay(500);
  }
  Serial.println("MPU6050 OK!");
  mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
  mpu.setGyroRange(MPU6050_RANGE_500_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
}

void loop() {
  sensors_event_t a, g, temp;
  mpu.getEvent(&a, &g, &temp);

  Serial.print("Accel X:"); Serial.print(a.acceleration.x, 2);
  Serial.print(" Y:");      Serial.print(a.acceleration.y, 2);
  Serial.print(" Z:");      Serial.print(a.acceleration.z, 2);
  Serial.print(" | Gyro X:"); Serial.print(g.gyro.x, 2);
  Serial.print(" Y:"); Serial.print(g.gyro.y, 2);
  Serial.print(" Z:"); Serial.print(g.gyro.z, 2);
  Serial.print(" | Suhu:"); Serial.print(temp.temperature, 1);
  Serial.println(" C");

  delay(5000);
}

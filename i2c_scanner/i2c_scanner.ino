/*
 * I2C Scanner - cek alamat device di bus I2C ESP32
 * SDA = GPIO21, SCL = GPIO22
 */
#include <Wire.h>

void setup() {
  Serial.begin(115200);
  delay(1000);
  Wire.begin(21, 22);
  Serial.println("\nI2C Scanner siap. Memindai...");
}

void loop() {
  byte count = 0;
  Serial.println("Scanning...");
  for (byte addr = 1; addr < 127; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      Serial.print("  Device ditemukan di alamat 0x");
      if (addr < 16) Serial.print("0");
      Serial.println(addr, HEX);
      count++;
    }
  }
  if (count == 0) Serial.println("  Tidak ada device I2C ditemukan!");
  else Serial.print("  Total: "), Serial.println(count);
  Serial.println();
  delay(3000);
}

// SALIN file ini menjadi config.h lalu isi nilainya (config.h tidak masuk git).
// ===== PENGATURAN JARINGAN — sesuaikan sebelum upload =====
// File ini berisi password WiFi: JANGAN di-upload ke GitHub (sudah ada di .gitignore).
#pragma once

#define WIFI_SSID   "nama-wifi"
#define WIFI_PASS   "password-wifi"

// Alamat laptop/server yang menjalankan `go run .` (cek IP laptop: `ip a` / `ipconfig`)
// ESP32 dan laptop harus di jaringan WiFi yang sama.
#define SERVER_URL  "http://192.168.1.10:8000"

// Harus SAMA dengan API_KEY di server/.env
#define API_KEY     "ganti-dengan-key-rahasia"

// Nama unik alat ini (huruf, angka, - atau _, maks 30 karakter)
#define DEVICE_ID   "ALAT-01"

// Opsional (hapus // untuk mengubah)
// #define TELEMETRI_MS 5000   // jeda kirim data sensor (ms); 0 = mati, lebih hemat baterai
// #define BATERAI_PIN  34     // HANYA kalau R1/R2 100k sudah terpasang di GPIO34

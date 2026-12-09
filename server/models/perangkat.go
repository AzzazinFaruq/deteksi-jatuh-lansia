package models

import "time"

// Batas waktu tanpa heartbeat sebelum perangkat dianggap offline
const BatasOffline = 90 * time.Second

// Alat deteksi jatuh (satu per lansia). Dibuat otomatis saat heartbeat pertama.
type Perangkat struct {
	Kode          string    `json:"kode" gorm:"type:varchar(30);primaryKey"`
	Nama          string    `json:"nama" gorm:"type:varchar(100)"` // nama lansia, diisi manual (opsional)
	TerakhirAktif time.Time `json:"terakhir_aktif" gorm:"not null"`
	Rssi          int       `json:"rssi"`    // kekuatan sinyal WiFi (dBm)
	Baterai       *int      `json:"baterai"` // persen; null = alat belum punya pembaca baterai
	KontakNama    string    `json:"kontak_nama" gorm:"type:varchar(100)"`
	KontakTelepon string    `json:"kontak_telepon" gorm:"type:varchar(20)"`
	Masalah       string    `json:"masalah" gorm:"type:varchar(60)"` // dari alat, dipisah koma: mpu, kal_sensor, kal_postur
	Online        bool      `json:"online" gorm:"-"`
}

func (Perangkat) TableName() string { return "perangkat" }

func (p *Perangkat) HitungOnline() {
	p.Online = time.Since(p.TerakhirAktif) < BatasOffline
}

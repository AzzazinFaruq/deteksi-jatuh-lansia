package models

import "time"

// Batas waktu tanpa heartbeat sebelum perangkat dianggap offline
const BatasOffline = 90 * time.Second

// Alat deteksi jatuh (satu per lansia). Dibuat otomatis saat heartbeat pertama.
type Perangkat struct {
	Kode          string    `json:"kode" gorm:"type:varchar(30);primaryKey"`
	Nama          string    `json:"nama" gorm:"type:varchar(100)"` // nama lansia, diisi manual (opsional)
	TerakhirAktif time.Time `json:"terakhir_aktif" gorm:"not null"`
	Rssi          int       `json:"rssi"` // kekuatan sinyal WiFi (dBm)
	Online        bool      `json:"online" gorm:"-"`
}

func (Perangkat) TableName() string { return "perangkat" }

func (p *Perangkat) HitungOnline() {
	p.Online = time.Since(p.TerakhirAktif) < BatasOffline
}

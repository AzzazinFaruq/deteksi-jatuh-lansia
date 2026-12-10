package models

import "time"

// Status kejadian jatuh:
//
//	alarm      -> ESP32 mendeteksi jatuh, buzzer bunyi, lansia masih bisa membatalkan
//	dibatalkan -> lansia menekan tombol (alarm palsu / tidak apa-apa)
//	darurat    -> 30 dtk tidak dibatalkan, keluarga perlu bertindak
//	ditangani  -> keluarga menandai sudah ditangani dari dashboard (sekaligus perintah matikan buzzer)
//
// LaporAlarmMati bukan status: laporan alat bahwa buzzer sudah berhenti karena
// perintah dari dashboard. Hanya mengisi AlarmMatiPada, status tidak berubah.
const LaporAlarmMati = "alarm_mati"

const (
	StatusAlarm      = "alarm"
	StatusDibatalkan = "dibatalkan"
	StatusDarurat    = "darurat"
	StatusDitangani  = "ditangani"
)

type Kejadian struct {
	Id             int64      `json:"id" gorm:"primaryKey"`
	Kode           string     `json:"kode" gorm:"type:varchar(16);uniqueIndex;not null"` // dibuat ESP32, agar kirim ulang tidak dobel
	Perangkat      string     `json:"perangkat" gorm:"type:varchar(30);not null;index"`
	Status         string     `json:"status" gorm:"type:varchar(12);not null;index"`
	PuncakG        float64    `json:"puncak_g" gorm:"type:decimal(5,2)"`
	PuncakDps      float64    `json:"puncak_dps" gorm:"type:decimal(6,1)"`
	Tilt           float64    `json:"tilt" gorm:"type:decimal(5,1)"`
	Waktu          time.Time  `json:"waktu" gorm:"not null;index"`
	DiperbaruiPada time.Time  `json:"diperbarui_pada" gorm:"not null"`
	DaruratPada    *time.Time `json:"darurat_pada"`
	DitanganiPada  *time.Time `json:"ditangani_pada"`  // keluarga menekan "aman" = perintah matikan dikirim
	AlarmMatiPada  *time.Time `json:"alarm_mati_pada"` // buzzer dipastikan berhenti: konfirmasi alat (tombol alat / perintah dashboard), atau alat sudah memantau lagi
}

func (Kejadian) TableName() string { return "kejadian" }

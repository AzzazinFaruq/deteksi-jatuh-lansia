package models

import "time"

// Riwayat perintah ke alat: dari dashboard (matikan buzzer, kalibrasi) dan
// kalibrasi yang dimulai lewat tombol di alat. Satu baris per perintah, statusnya
// diperbarui sampai selesai.
//
// Alur status:
//
//	dikirim     -> dashboard mengirim, alat belum mengambil
//	diambil     -> alat sudah menerima perintah (lewat GET /api/perintah)
//	berjalan    -> kalibrasi sedang berlangsung di alat
//	berhasil    -> alat mengonfirmasi (buzzer mati / kalibrasi tersimpan)
//	gagal       -> kalibrasi gagal (alat bergerak / posisi salah)
//	batal       -> tidak jadi: diganti perintah baru, atau buzzer dimatikan lewat tombol alat
//	kedaluwarsa -> alat tidak mengambil perintah sampai batas waktunya
//	tanpa_hasil -> alat menerima, tetapi konfirmasi/hasilnya tidak pernah sampai
const (
	PerintahMatikan   = "matikan_alarm"
	PerintahKalSensor = "kal_sensor"
	PerintahKalPostur = "kal_postur"

	SumberDashboard = "dashboard"
	SumberAlat      = "alat" // tombol fisik di alat

	PerintahDikirim     = "dikirim"
	PerintahDiambil     = "diambil"
	PerintahBerjalan    = "berjalan"
	PerintahBerhasil    = "berhasil"
	PerintahGagal       = "gagal"
	PerintahBatal       = "batal"
	PerintahKedaluwarsa = "kedaluwarsa"
	PerintahTanpaHasil  = "tanpa_hasil"
)

type Perintah struct {
	Id             int64      `json:"id" gorm:"primaryKey"`
	Perangkat      string     `json:"perangkat" gorm:"type:varchar(30);not null;index:idx_perintah_alat,priority:1"`
	Jenis          string     `json:"jenis" gorm:"type:varchar(16);not null"`
	Sumber         string     `json:"sumber" gorm:"type:varchar(10);not null"`
	Oleh           string     `json:"oleh" gorm:"type:varchar(100)"` // akun dashboard pengirim; kosong kalau dari tombol alat
	Status         string     `json:"status" gorm:"type:varchar(12);not null;index"`
	KejadianId     *int64     `json:"kejadian_id" gorm:"index"` // hanya matikan_alarm
	Keterangan     string     `json:"keterangan" gorm:"type:varchar(120)"`
	DibuatPada     time.Time  `json:"dibuat_pada" gorm:"not null;index:idx_perintah_alat,priority:2"`
	DiambilPada    *time.Time `json:"diambil_pada"`
	MulaiPada      *time.Time `json:"mulai_pada"`   // kalibrasi mulai berjalan di alat
	SelesaiPada    *time.Time `json:"selesai_pada"` // saat masuk status akhir
	DiperbaruiPada time.Time  `json:"diperbarui_pada" gorm:"not null"`
}

func (Perintah) TableName() string { return "perintah" }

// Selesai: status akhir, tidak berubah lagi.
func (p Perintah) Selesai() bool {
	switch p.Status {
	case PerintahDikirim, PerintahDiambil, PerintahBerjalan:
		return false
	}
	return true
}

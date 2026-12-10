// Riwayat perintah ke alat (tabel perintah): dicatat saat dikirim, lalu statusnya
// dimajukan tiap ada kabar dari alat. Pengawas menutup perintah yang tidak ada kabarnya.
package controllers

import (
	"log"
	"net/http"
	"os"
	"strconv"
	"time"

	"project-iot/server/models"
	"project-iot/server/utils"

	"github.com/gin-gonic/gin"
	"gorm.io/gorm"
)

// Setelah alat mengambil perintah kalibrasi, hasilnya paling lama ±10 dtk kemudian.
// Lewat batas ini tanpa kabar: laporan alat tidak sampai (dikirim sekali, tanpa ulang).
const batasHasilKal = 60 * time.Second

var (
	jenisPerintah = map[string]bool{models.PerintahMatikan: true, models.PerintahKalSensor: true, models.PerintahKalPostur: true}
	jenisKalSemua = []string{models.PerintahKalSensor, models.PerintahKalPostur}
	statusTerbuka = []string{models.PerintahDikirim, models.PerintahDiambil, models.PerintahBerjalan}
)

// terapkanStatus memindahkan perintah ke status baru dan mengisi cap waktunya.
// Hasilnya kolom yang berubah untuk disimpan.
func terapkanStatus(p *models.Perintah, ke, ket string, now time.Time) map[string]any {
	p.Status, p.DiperbaruiPada = ke, now
	ubah := map[string]any{"status": ke, "diperbarui_pada": now}
	if ket != "" {
		p.Keterangan = ket
		ubah["keterangan"] = ket
	}
	switch {
	case ke == models.PerintahDiambil:
		p.DiambilPada = &now
		ubah["diambil_pada"] = now
	case ke == models.PerintahBerjalan:
		p.MulaiPada = &now
		ubah["mulai_pada"] = now
	case p.Selesai():
		p.SelesaiPada = &now
		ubah["selesai_pada"] = now
	}
	return ubah
}

// majukan memindahkan perintah yang cocok dengan q dari salah satu status `dari` ke `ke`,
// lalu mengabari dashboard. Hasilnya jumlah perintah yang berpindah.
// Status lama ikut di WHERE saat menyimpan, jadi dua kabar yang datang bersamaan tidak saling menimpa.
func majukan(q *gorm.DB, dari []string, ke, ket string, now time.Time) int {
	var daftar []models.Perintah
	if err := q.Where("status IN ?", dari).Find(&daftar).Error; err != nil {
		log.Println("riwayat perintah:", err)
		return 0
	}
	n := 0
	for _, p := range daftar {
		ubah := terapkanStatus(&p, ke, ket, now)
		res := models.DB.Model(&models.Perintah{}).Where("id = ? AND status IN ?", p.Id, dari).Updates(ubah)
		if res.Error != nil {
			log.Println("riwayat perintah:", res.Error)
			continue
		}
		if res.RowsAffected == 1 {
			utils.SSE.Publish("perintah", p)
			n++
		}
	}
	return n
}

// perintahBaru menyiapkan baris perintah dari dashboard (belum disimpan).
func perintahBaru(perangkat, jenis string, now time.Time) models.Perintah {
	return models.Perintah{
		Perangkat: perangkat, Jenis: jenis, Sumber: models.SumberDashboard, Oleh: os.Getenv("ADMIN_USER"),
		Status: models.PerintahDikirim, DibuatPada: now, DiperbaruiPada: now,
	}
}

// Alat melaporkan kalibrasi (mulai / berhasil / gagal): cocokkan dengan perintah dashboard
// yang sedang berjalan. Kalau tidak ada, kalibrasi dimulai lewat tombol alat: buat baris baru.
func catatLaporKal(perangkat, jenis, status string, now time.Time) {
	j := "kal_" + jenis
	terbaru := func() *gorm.DB {
		return models.DB.Where("perangkat = ? AND jenis = ?", perangkat, j).Order("id DESC").Limit(1)
	}
	baru := models.Perintah{Perangkat: perangkat, Jenis: j, Sumber: models.SumberAlat, DibuatPada: now}

	if status == "mulai" {
		if majukan(terbaru(), []string{models.PerintahDiambil}, models.PerintahBerjalan, "", now) > 0 {
			return
		}
		// Kalibrasi sebelumnya masih tercatat berjalan: hasilnya tidak pernah sampai
		majukan(models.DB.Where("perangkat = ? AND jenis = ?", perangkat, j), []string{models.PerintahBerjalan},
			models.PerintahTanpaHasil, "Alat memulai kalibrasi baru sebelum hasilnya sampai", now)
		terapkanStatus(&baru, models.PerintahBerjalan, "", now)
	} else {
		ke, ket := models.PerintahBerhasil, ""
		if status == "gagal" {
			ke, ket = models.PerintahGagal, "Alat bergerak atau posisinya belum benar"
		}
		// diambil ikut dicocokkan: laporan "mulai" bisa saja tidak sampai
		if majukan(terbaru(), []string{models.PerintahBerjalan, models.PerintahDiambil}, ke, ket, now) > 0 {
			return
		}
		terapkanStatus(&baru, ke, ket, now)
	}
	if err := models.DB.Create(&baru).Error; err != nil {
		log.Println("riwayat perintah:", err)
		return
	}
	utils.SSE.Publish("perintah", baru)
}

// Buzzer kejadian ini berhenti: tutup perintah matikan yang masih terbuka.
// lapor = status laporan alat: "alarm_mati" (menuruti perintah) atau "dibatalkan" (tombol alat).
func tutupMatikan(kejadianId int64, lapor string, now time.Time) {
	ke, ket := models.PerintahBerhasil, ""
	if lapor != models.LaporAlarmMati {
		ke, ket = models.PerintahBatal, "Buzzer dimatikan lewat tombol di alat"
	}
	majukan(models.DB.Where("kejadian_id = ? AND jenis = ?", kejadianId, models.PerintahMatikan),
		[]string{models.PerintahDikirim, models.PerintahDiambil}, ke, ket, now)
}

// Buzzer dimatikan lewat tombol di alat: catat sebagai perintah bersumber alat,
// supaya aksi manual ikut muncul di riwayat perintah (sama seperti kalibrasi lewat tombol).
func catatMatikanAlat(k models.Kejadian, now time.Time) {
	p := models.Perintah{Perangkat: k.Perangkat, Jenis: models.PerintahMatikan, Sumber: models.SumberAlat,
		KejadianId: &k.Id, DibuatPada: now}
	terapkanStatus(&p, models.PerintahBerhasil, "Buzzer dimatikan lewat tombol di alat", now)
	if err := models.DB.Create(&p).Error; err != nil {
		log.Println("riwayat perintah:", err)
		return
	}
	utils.SSE.Publish("perintah", p)
}

// Alat bertanya ke server dan mendapat perintah matikan untuk kejadian ini.
// siap = alat sedang memantau (bukan alarm): buzzernya sudah tidak berbunyi, perintah
// tidak akan pernah dikonfirmasi lagi.
func matikanDiambil(kejadianId int64, siap bool, now time.Time) {
	q := models.DB.Where("kejadian_id = ? AND jenis = ?", kejadianId, models.PerintahMatikan)
	if siap {
		majukan(q, []string{models.PerintahDikirim, models.PerintahDiambil}, models.PerintahTanpaHasil,
			"Alat sudah kembali memantau (buzzer tidak berbunyi), tanpa konfirmasi perintah", now)
		return
	}
	majukan(q, []string{models.PerintahDikirim}, models.PerintahDiambil, "", now)
}

// nasibPerintah: perintah terbuka yang sudah terlalu lama tanpa kabar ditutup dengan
// status ini. Status kosong = biarkan.
func nasibPerintah(p models.Perintah, now time.Time) (status, ket string) {
	kal := p.Jenis != models.PerintahMatikan
	switch {
	case p.Selesai():
	case kal && p.Status == models.PerintahDikirim && now.Sub(p.DibuatPada) > batasKalibrasi:
		return models.PerintahKedaluwarsa, "Alat tidak mengambil perintah dalam 30 dtk"
	case kal && p.Status != models.PerintahDikirim && now.Sub(p.DiperbaruiPada) > batasHasilKal:
		return models.PerintahTanpaHasil, "Alat tidak mengirim hasil kalibrasi"
	case !kal && p.Status == models.PerintahDikirim && now.Sub(p.DibuatPada) > batasPerintah:
		return models.PerintahKedaluwarsa, "Alat tidak tersambung selama 24 jam"
	case !kal && p.Status == models.PerintahDiambil && now.Sub(p.DibuatPada) > batasPerintah:
		return models.PerintahTanpaHasil, "Alat tidak mengonfirmasi buzzer mati"
	}
	return "", ""
}

// tutupPerintahBasi dipanggil pengawas tiap 5 dtk. Membaca dari database, jadi perintah
// yang terbuka saat server restart tetap ditutup.
func tutupPerintahBasi(now time.Time) {
	var daftar []models.Perintah
	if err := models.DB.Where("status IN ? AND diperbarui_pada <= ?", statusTerbuka, now.Add(-batasKalibrasi)).
		Find(&daftar).Error; err != nil {
		log.Println("pengawas perintah:", err)
		return
	}
	for _, p := range daftar {
		if ke, ket := nasibPerintah(p, now); ke != "" {
			majukan(models.DB.Where("id = ?", p.Id), []string{p.Status}, ke, ket, now)
		}
	}
}

// GET /api/riwayat-perintah?perangkat=ALAT-01&jenis=kal_sensor&limit=50  (dashboard, terbaru dulu)
func IndexPerintah(c *gin.Context) {
	limit, err := strconv.Atoi(c.DefaultQuery("limit", "50"))
	if err != nil || limit < 1 || limit > 500 {
		limit = 50
	}
	q := models.DB.Order("dibuat_pada DESC, id DESC").Limit(limit)
	if p := c.Query("perangkat"); p != "" {
		q = q.Where("perangkat = ?", p)
	}
	if j := c.Query("jenis"); j != "" {
		if !jenisPerintah[j] {
			c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "message": "Jenis perintah tidak dikenal"})
			return
		}
		q = q.Where("jenis = ?", j)
	}
	data := []models.Perintah{}
	if err := q.Find(&data).Error; err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "message": "Database gagal dibaca"})
		return
	}
	c.JSON(http.StatusOK, gin.H{"ok": true, "data": data})
}

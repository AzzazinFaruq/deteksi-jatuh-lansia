// Endpoint kejadian jatuh
package controllers

import (
	"errors"
	"net/http"
	"regexp"
	"strconv"
	"time"

	"project-iot/server/models"
	"project-iot/server/utils"

	"github.com/gin-gonic/gin"
	"gorm.io/gorm"
)

var kodeKejadian = regexp.MustCompile(`^[0-9a-fA-F]{8,16}$`)

// POST /api/kejadian  (ESP32)
// Dipanggil beberapa kali untuk satu kejadian dengan "kode" yang sama:
//
//	status "alarm" saat jatuh terkonfirmasi, lalu "dibatalkan" atau "darurat",
//	dan "alarm_mati" kalau buzzer dimatikan lewat dashboard (konfirmasi perintah).
//
// Kirim ulang dengan data yang sama aman (tidak membuat baris dobel).
func LaporKejadian(c *gin.Context) {
	var req struct {
		Kode      string  `json:"kode" binding:"required"`
		Perangkat string  `json:"perangkat" binding:"required"`
		Status    string  `json:"status" binding:"required,oneof=alarm dibatalkan darurat alarm_mati"`
		PuncakG   float64 `json:"puncak_g" binding:"gte=0,lte=16"`
		PuncakDps float64 `json:"puncak_dps" binding:"gte=0,lte=2000"`
		Tilt      float64 `json:"tilt" binding:"gte=0,lte=180"`
		Rssi      int     `json:"rssi"`
	}
	if err := c.ShouldBindJSON(&req); err != nil ||
		!namaPerangkat.MatchString(req.Perangkat) || !kodeKejadian.MatchString(req.Kode) {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "error": "Invalid values"})
		return
	}

	if _, err := tandaiAktif(models.Perangkat{Kode: req.Perangkat, Rssi: req.Rssi}); err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "error": "Server error"})
		return
	}

	now := time.Now()
	var data models.Kejadian
	err := models.DB.Where("kode = ?", req.Kode).First(&data).Error

	switch {
	case errors.Is(err, gorm.ErrRecordNotFound) && req.Status == models.LaporAlarmMati:
		// Konfirmasi untuk kejadian yang tidak dikenal: tidak ada yang perlu dicatat
		c.JSON(http.StatusNotFound, gin.H{"ok": false, "error": "Kejadian tidak ditemukan"})
		return

	case errors.Is(err, gorm.ErrRecordNotFound):
		data = models.Kejadian{
			Kode:           req.Kode,
			Perangkat:      req.Perangkat,
			Status:         req.Status,
			PuncakG:        req.PuncakG,
			PuncakDps:      req.PuncakDps,
			Tilt:           req.Tilt,
			Waktu:          now,
			DiperbaruiPada: now,
		}
		if req.Status == models.StatusDarurat {
			data.DaruratPada = &now
		}
		if req.Status == models.StatusDibatalkan { // laporan "alarm" sebelumnya tidak sampai
			data.AlarmMatiPada = &now
		}
		if err := models.DB.Create(&data).Error; err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "error": "Server error"})
			return
		}
		if req.Status == models.StatusDibatalkan {
			catatMatikanAlat(data, now)
		}

	case err != nil:
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "error": "Server error"})
		return

	default:
		if data.Perangkat != req.Perangkat {
			c.JSON(http.StatusConflict, gin.H{"ok": false, "error": "Kode milik perangkat lain"})
			return
		}
		if ubah := terapkanLaporan(&data, req.Status, now); ubah != nil {
			if err := models.DB.Model(&data).Updates(ubah).Error; err != nil {
				c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "error": "Server error"})
				return
			}
			if _, mati := ubah["alarm_mati_pada"]; mati { // buzzer berhenti: tutup perintah matikan
				tutupMatikan(data.Id, req.Status, now)
				if req.Status == models.StatusDibatalkan {
					catatMatikanAlat(data, now)
				}
			}
		}
	}

	utils.SSE.Publish("kejadian", data)
	c.JSON(http.StatusOK, gin.H{"ok": true, "id": data.Id, "status": data.Status})
}

// terapkanLaporan mengubah kejadian yang sudah ada sesuai laporan alat.
// Hasilnya kolom yang berubah untuk disimpan; nil = tidak ada perubahan (kirim ulang).
func terapkanLaporan(k *models.Kejadian, status string, now time.Time) map[string]any {
	ubah := map[string]any{}
	// Buzzer berhenti: dibatalkan lewat tombol alat, atau konfirmasi perintah dashboard
	if (status == models.StatusDibatalkan || status == models.LaporAlarmMati) && k.AlarmMatiPada == nil {
		k.AlarmMatiPada = &now
		ubah["alarm_mati_pada"] = now
	}
	// "alarm_mati" bukan status, dan "ditangani" dari keluarga tidak ditimpa alat
	if status != models.LaporAlarmMati && k.Status != models.StatusDitangani && k.Status != status {
		k.Status = status
		ubah["status"] = status
		if status == models.StatusDarurat && k.DaruratPada == nil {
			k.DaruratPada = &now
			ubah["darurat_pada"] = now
		}
	}
	if len(ubah) == 0 {
		return nil
	}
	k.DiperbaruiPada = now
	ubah["diperbarui_pada"] = now
	return ubah
}

// GET /api/kejadian?perangkat=ALAT-01&limit=50  (dashboard, terbaru dulu)
func IndexKejadian(c *gin.Context) {
	limit, err := strconv.Atoi(c.DefaultQuery("limit", "50"))
	if err != nil || limit < 1 || limit > 500 {
		limit = 50
	}

	q := models.DB.Order("waktu DESC, id DESC").Limit(limit)
	if p := c.Query("perangkat"); p != "" {
		q = q.Where("perangkat = ?", p)
	}

	var data []models.Kejadian
	if err := q.Find(&data).Error; err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "message": "Database gagal dibaca"})
		return
	}
	c.JSON(http.StatusOK, gin.H{"ok": true, "data": data})
}

// PATCH /api/kejadian/:id/tangani  (dashboard: keluarga sudah menangani)
func TanganiKejadian(c *gin.Context) {
	id, err := strconv.ParseInt(c.Param("id"), 10, 64)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"ok": false, "message": "ID tidak valid"})
		return
	}

	var data models.Kejadian
	if err := models.DB.First(&data, id).Error; err != nil {
		c.JSON(http.StatusNotFound, gin.H{"ok": false, "message": "Kejadian tidak ditemukan"})
		return
	}

	if data.Status != models.StatusDitangani {
		now := time.Now()
		data.Status = models.StatusDitangani
		data.DiperbaruiPada = now
		data.DitanganiPada = &now
		// Buzzer belum dikonfirmasi mati: menandai aman = mengirim perintah matikan (lihat AmbilPerintah)
		var riwayat *models.Perintah
		err := models.DB.Transaction(func(tx *gorm.DB) error {
			// status lama di WHERE: dua klik bersamaan hanya menghasilkan satu perintah
			res := tx.Model(&models.Kejadian{}).Where("id = ? AND status <> ?", data.Id, models.StatusDitangani).
				Updates(map[string]any{"status": data.Status, "diperbarui_pada": now, "ditangani_pada": now})
			if res.Error != nil || res.RowsAffected == 0 || data.AlarmMatiPada != nil {
				return res.Error
			}
			p := perintahBaru(data.Perangkat, models.PerintahMatikan, now)
			p.KejadianId = &data.Id
			riwayat = &p
			return tx.Create(riwayat).Error
		})
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "message": "Gagal menyimpan"})
			return
		}
		utils.SSE.Publish("kejadian", data)
		if riwayat != nil {
			utils.SSE.Publish("perintah", *riwayat)
		}
	}

	c.JSON(http.StatusOK, gin.H{"ok": true, "data": data})
}

// Perintah matikan berlaku sampai alat mengonfirmasi, paling lama selama ini
const batasPerintah = 24 * time.Hour

// GET /api/perintah?perangkat=ALAT-01[&siap=1]  (ESP32: tiap 1 dtk selama alarm, tiap 3 dtk saat memantau)
// Balasan {"matikan":"<kode>","kalibrasi":"sensor|postur|"}.
// kalibrasi hanya diberikan (sekali) kalau alat siap=1, yaitu sedang memantau, bukan alarm.
// matikan: kejadian yang sudah ditandai aman di dashboard tetapi
// buzzernya belum dikonfirmasi mati. Alat hanya menurut kalau kodenya sama dengan
// alarm yang sedang bunyi. Dibaca dari database, jadi tetap berlaku walau server restart.
// Setiap perintah yang diberikan ke alat dicatat "diambil" di riwayat perintah.
// Kalau alat ternyata sudah memantau lagi (siap=1), kejadian itu dicatat buzzernya mati.
func AmbilPerintah(c *gin.Context) {
	p := c.Query("perangkat")
	if !namaPerangkat.MatchString(p) {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "error": "Invalid values"})
		return
	}
	var k models.Kejadian
	now := time.Now()
	siap := c.Query("siap") == "1"
	err := models.DB.Select("id", "kode").
		Where("perangkat = ? AND status = ? AND alarm_mati_pada IS NULL AND ditangani_pada > ?",
			p, models.StatusDitangani, now.Add(-batasPerintah)).
		Order("ditangani_pada DESC").First(&k).Error
	if err != nil && !errors.Is(err, gorm.ErrRecordNotFound) {
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "error": "Server error"})
		return
	}
	if k.Kode != "" {
		matikanDiambil(k.Id, siap, now)
		if siap {
			// Alat sedang memantau (habis di-reset, atau konfirmasinya tidak sampai): buzzernya
			// pasti tidak berbunyi. Catat mati supaya dashboard berhenti menunggu konfirmasi.
			res := models.DB.Model(&models.Kejadian{}).Where("id = ? AND alarm_mati_pada IS NULL", k.Id).
				Updates(map[string]any{"alarm_mati_pada": now, "diperbarui_pada": now})
			var penuh models.Kejadian
			if res.Error == nil && res.RowsAffected == 1 && models.DB.First(&penuh, k.Id).Error == nil {
				utils.SSE.Publish("kejadian", penuh)
			}
			k.Kode = "" // tidak ada lagi yang perlu dimatikan
		}
	}
	kal := ""
	if siap {
		var id int64
		if kal, id = ambilKalibrasi(p, now); id != 0 {
			majukan(models.DB.Where("id = ?", id), []string{models.PerintahDikirim}, models.PerintahDiambil, "", now)
		}
	}
	c.JSON(http.StatusOK, gin.H{"ok": true, "matikan": k.Kode, "kalibrasi": kal})
}

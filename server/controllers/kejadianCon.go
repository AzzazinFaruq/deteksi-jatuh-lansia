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
//	status "alarm" saat jatuh terkonfirmasi, lalu "dibatalkan" atau "darurat".
//
// Kirim ulang dengan data yang sama aman (tidak membuat baris dobel).
func LaporKejadian(c *gin.Context) {
	var req struct {
		Kode      string  `json:"kode" binding:"required"`
		Perangkat string  `json:"perangkat" binding:"required"`
		Status    string  `json:"status" binding:"required,oneof=alarm dibatalkan darurat"`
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
		if err := models.DB.Create(&data).Error; err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "error": "Server error"})
			return
		}

	case err != nil:
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "error": "Server error"})
		return

	default:
		if data.Perangkat != req.Perangkat {
			c.JSON(http.StatusConflict, gin.H{"ok": false, "error": "Kode milik perangkat lain"})
			return
		}
		// Kalau keluarga sudah menandai "ditangani", status dari alat tidak menimpanya
		if data.Status != models.StatusDitangani && data.Status != req.Status {
			data.Status = req.Status
			data.DiperbaruiPada = now
			ubah := map[string]any{"status": data.Status, "diperbarui_pada": now}
			if req.Status == models.StatusDarurat {
				data.DaruratPada = &now
				ubah["darurat_pada"] = now
			}
			if err := models.DB.Model(&data).Updates(ubah).Error; err != nil {
				c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "error": "Server error"})
				return
			}
		}
	}

	utils.SSE.Publish("kejadian", data)
	c.JSON(http.StatusOK, gin.H{"ok": true, "id": data.Id, "status": data.Status})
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
		if err := models.DB.Model(&data).Updates(map[string]any{
			"status": data.Status, "diperbarui_pada": now, "ditangani_pada": now,
		}).Error; err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "message": "Gagal menyimpan"})
			return
		}
		utils.SSE.Publish("kejadian", data)
	}

	c.JSON(http.StatusOK, gin.H{"ok": true, "data": data})
}

// Endpoint perangkat (heartbeat + daftar status)
package controllers

import (
	"net/http"
	"regexp"
	"time"

	"project-iot/server/models"
	"project-iot/server/utils"

	"github.com/gin-gonic/gin"
	"gorm.io/gorm/clause"
)

var namaPerangkat = regexp.MustCompile(`^[A-Za-z0-9_-]{1,30}$`)

// Catat bahwa perangkat masih hidup (dipakai heartbeat & laporan kejadian)
func tandaiAktif(kode string, rssi int) (models.Perangkat, error) {
	p := models.Perangkat{Kode: kode, TerakhirAktif: time.Now(), Rssi: rssi}
	kolom := []string{"terakhir_aktif"}
	if rssi != 0 { // 0 = tidak dikirim, jangan timpa nilai lama
		kolom = append(kolom, "rssi")
	}
	err := models.DB.Clauses(clause.OnConflict{
		DoUpdates: clause.AssignmentColumns(kolom),
	}).Create(&p).Error
	if err != nil {
		return p, err
	}
	// Ambil ulang supaya kolom Nama ikut terisi
	models.DB.First(&p, "kode = ?", kode)
	p.HitungOnline()
	utils.SSE.Publish("perangkat", p)
	return p, nil
}

// POST /api/heartbeat  (ESP32, tiap 30 dtk)  body: {"perangkat":"ALAT-01","rssi":-60}
func Heartbeat(c *gin.Context) {
	var req struct {
		Perangkat string `json:"perangkat" binding:"required"`
		Rssi      int    `json:"rssi"`
	}
	if err := c.ShouldBindJSON(&req); err != nil || !namaPerangkat.MatchString(req.Perangkat) {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "error": "Invalid values"})
		return
	}

	if _, err := tandaiAktif(req.Perangkat, req.Rssi); err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "error": "Server error"})
		return
	}
	c.JSON(http.StatusOK, gin.H{"ok": true})
}

// GET /api/perangkat  (dashboard)
func IndexPerangkat(c *gin.Context) {
	var data []models.Perangkat
	if err := models.DB.Order("kode").Find(&data).Error; err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "message": "Database gagal dibaca"})
		return
	}
	for i := range data {
		data[i].HitungOnline()
	}
	c.JSON(http.StatusOK, gin.H{"ok": true, "data": data, "batas_offline_detik": int(models.BatasOffline.Seconds())})
}

// PATCH /api/perangkat/:kode  body: {"nama":"Mbah Siti"}  (dashboard)
func UbahNamaPerangkat(c *gin.Context) {
	var req struct {
		Nama string `json:"nama" binding:"max=100"`
	}
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "message": "Nama maksimal 100 karakter"})
		return
	}

	res := models.DB.Model(&models.Perangkat{}).Where("kode = ?", c.Param("kode")).Update("nama", req.Nama)
	if res.Error != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "message": "Gagal menyimpan"})
		return
	}

	var p models.Perangkat
	if err := models.DB.First(&p, "kode = ?", c.Param("kode")).Error; err != nil {
		c.JSON(http.StatusNotFound, gin.H{"ok": false, "message": "Perangkat tidak ditemukan"})
		return
	}
	p.HitungOnline()
	utils.SSE.Publish("perangkat", p)
	c.JSON(http.StatusOK, gin.H{"ok": true, "data": p})
}

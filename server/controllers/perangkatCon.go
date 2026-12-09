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
var daftarMasalah = regexp.MustCompile(`^[a-z_]{0,20}(,[a-z_]{1,20}){0,4}$`)
var nomorTelepon = regexp.MustCompile(`^(\+?[0-9][0-9 -]{2,18})?$`) // boleh kosong

// Catat bahwa perangkat masih hidup (dipakai heartbeat & laporan kejadian)
// kolomLain = kolom tambahan yang ikut ditimpa kalau perangkat sudah ada
func tandaiAktif(p models.Perangkat, kolomLain ...string) (models.Perangkat, error) {
	kode := p.Kode
	p.TerakhirAktif = time.Now()
	kolom := append([]string{"terakhir_aktif"}, kolomLain...)
	if p.Rssi != 0 { // 0 = tidak dikirim, jangan timpa nilai lama
		kolom = append(kolom, "rssi")
	}
	err := models.DB.Clauses(clause.OnConflict{
		DoUpdates: clause.AssignmentColumns(kolom),
	}).Create(&p).Error
	if err != nil {
		return p, err
	}
	// Ambil ulang supaya kolom Nama dll. ikut terisi
	p = models.Perangkat{}
	models.DB.First(&p, "kode = ?", kode)
	p.HitungOnline()
	utils.SSE.Publish("perangkat", p)
	return p, nil
}

// POST /api/heartbeat  (ESP32, tiap 30 dtk)  body: {"perangkat":"ALAT-01","rssi":-60,"baterai":85}  (baterai opsional)
func Heartbeat(c *gin.Context) {
	var req struct {
		Perangkat string `json:"perangkat" binding:"required"`
		Rssi      int    `json:"rssi"`
		Baterai   *int   `json:"baterai" binding:"omitempty,gte=0,lte=100"`
		Masalah   string `json:"masalah"` // kosong = alat sehat
	}
	if err := c.ShouldBindJSON(&req); err != nil || !namaPerangkat.MatchString(req.Perangkat) ||
		!daftarMasalah.MatchString(req.Masalah) {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "error": "Invalid values"})
		return
	}

	if _, err := tandaiAktif(models.Perangkat{Kode: req.Perangkat, Rssi: req.Rssi, Baterai: req.Baterai, Masalah: req.Masalah}, "baterai", "masalah"); err != nil {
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

// PATCH /api/perangkat/:kode  (dashboard)
// body: {"nama":"Mbah Siti","kontak_nama":"Budi","kontak_telepon":"0812..."}, yang tidak dikirim tidak diubah
func UbahPerangkat(c *gin.Context) {
	var req struct {
		Nama          *string `json:"nama" binding:"omitempty,max=100"`
		KontakNama    *string `json:"kontak_nama" binding:"omitempty,max=100"`
		KontakTelepon *string `json:"kontak_telepon"`
	}
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "message": "Nama maksimal 100 karakter"})
		return
	}
	if req.KontakTelepon != nil && !nomorTelepon.MatchString(*req.KontakTelepon) {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "message": "Nomor telepon tidak valid"})
		return
	}

	ubah := map[string]any{}
	for kolom, nilai := range map[string]*string{
		"nama": req.Nama, "kontak_nama": req.KontakNama, "kontak_telepon": req.KontakTelepon,
	} {
		if nilai != nil {
			ubah[kolom] = *nilai
		}
	}
	if len(ubah) == 0 {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "message": "Tidak ada yang diubah"})
		return
	}

	res := models.DB.Model(&models.Perangkat{}).Where("kode = ?", c.Param("kode")).Updates(ubah)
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

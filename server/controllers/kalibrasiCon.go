// Kalibrasi alat dari dashboard (menggantikan menekan/menahan tombol di alat)
package controllers

import (
	"net/http"
	"sync"
	"time"

	"project-iot/server/models"
	"project-iot/server/utils"

	"github.com/gin-gonic/gin"
)

// Perintah kalibrasi hanya berlaku sebentar: kalibrasi butuh alat sudah diposisikan
// (datar di meja / dipakai sambil berdiri), jadi jangan sampai baru jalan berjam-jam kemudian.
const batasKalibrasi = 30 * time.Second

type perintahKal struct {
	Jenis string
	Waktu time.Time
	Id    int64 // baris di tabel perintah (riwayat)
}

var (
	muKal       sync.Mutex
	antrianKal  = map[string]perintahKal{} // per perangkat, hanya disimpan di memori
	jenisKal    = map[string]bool{"sensor": true, "postur": true}
	statusKalOk = map[string]bool{"mulai": true, "berhasil": true, "gagal": true}
)

// Event SSE "kalibrasi" untuk dashboard
type EventKalibrasi struct {
	Perangkat string    `json:"perangkat"`
	Jenis     string    `json:"jenis"`
	Status    string    `json:"status"` // dikirim / mulai / berhasil / gagal
	Waktu     time.Time `json:"waktu"`
}

// Ambil perintah kalibrasi (sekali pakai) untuk perangkat ini: jenis + id riwayatnya,
// "" kalau tidak ada
func ambilKalibrasi(p string, now time.Time) (string, int64) {
	muKal.Lock()
	defer muKal.Unlock()
	k, ada := antrianKal[p]
	delete(antrianKal, p)
	if !ada || now.Sub(k.Waktu) > batasKalibrasi {
		return "", 0
	}
	return k.Jenis, k.Id
}

// POST /api/perangkat/:kode/kalibrasi  (dashboard)  body: {"jenis":"sensor"|"postur"}
func MintaKalibrasi(c *gin.Context) {
	var req struct {
		Jenis string `json:"jenis"`
	}
	if err := c.ShouldBindJSON(&req); err != nil || !jenisKal[req.Jenis] {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "message": "Jenis kalibrasi harus sensor atau postur"})
		return
	}
	kode := c.Param("kode")
	var p models.Perangkat
	if err := models.DB.First(&p, "kode = ?", kode).Error; err != nil {
		c.JSON(http.StatusNotFound, gin.H{"ok": false, "message": "Perangkat tidak ditemukan"})
		return
	}
	if p.HitungOnline(); !p.Online {
		c.JSON(http.StatusConflict, gin.H{"ok": false, "message": "Alat sedang terputus. Nyalakan alat dan pastikan tersambung WiFi."})
		return
	}

	now := time.Now()
	// Antrian hanya memuat satu perintah per alat: yang lama (belum diambil) tergantikan
	majukan(models.DB.Where("perangkat = ? AND jenis IN ?", kode, jenisKalSemua), []string{models.PerintahDikirim},
		models.PerintahBatal, "Diganti perintah kalibrasi baru", now)
	riwayat := perintahBaru(kode, "kal_"+req.Jenis, now)
	if err := models.DB.Create(&riwayat).Error; err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"ok": false, "message": "Gagal menyimpan perintah"})
		return
	}
	muKal.Lock()
	antrianKal[kode] = perintahKal{req.Jenis, now, riwayat.Id}
	muKal.Unlock()
	utils.SSE.Publish("perintah", riwayat)
	utils.SSE.Publish("kalibrasi", EventKalibrasi{kode, req.Jenis, "dikirim", now})
	c.JSON(http.StatusOK, gin.H{"ok": true, "data": riwayat})
}

// POST /api/kalibrasi  (ESP32)  body: {"perangkat":"ALAT-01","jenis":"sensor","status":"berhasil"}
func LaporKalibrasi(c *gin.Context) {
	var req struct {
		Perangkat string `json:"perangkat"`
		Jenis     string `json:"jenis"`
		Status    string `json:"status"`
	}
	if err := c.ShouldBindJSON(&req); err != nil || !namaPerangkat.MatchString(req.Perangkat) ||
		!jenisKal[req.Jenis] || !statusKalOk[req.Status] {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "error": "Invalid values"})
		return
	}
	now := time.Now()
	catatLaporKal(req.Perangkat, req.Jenis, req.Status, now)
	utils.SSE.Publish("kalibrasi", EventKalibrasi{req.Perangkat, req.Jenis, req.Status, now})
	c.JSON(http.StatusOK, gin.H{"ok": true})
}

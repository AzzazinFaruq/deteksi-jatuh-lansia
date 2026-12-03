// Login dashboard (satu akun admin dari .env)
package controllers

import (
	"net/http"
	"os"
	"sync"
	"time"

	"project-iot/server/utils"

	"github.com/gin-gonic/gin"
)

const (
	maksGagal    = 5
	jendelaGagal = 15 * time.Minute
)

type catatanGagal struct {
	jumlah int
	sampai time.Time
}

var (
	muGagal sync.Mutex
	gagal   = map[string]catatanGagal{}
)

// Ambil satu jatah percobaan; false kalau jatah IP ini sudah habis
func ambilJatah(ip string, now time.Time) bool {
	muGagal.Lock()
	defer muGagal.Unlock()
	for k, v := range gagal {
		if now.After(v.sampai) {
			delete(gagal, k)
		}
	}
	g, ada := gagal[ip]
	if !ada {
		g.sampai = now.Add(jendelaGagal)
	}
	if g.jumlah >= maksGagal {
		return false
	}
	g.jumlah++
	gagal[ip] = g
	return true
}

func pasangCookie(c *gin.Context, nilai string, umur int) {
	http.SetCookie(c.Writer, &http.Cookie{
		Name: utils.NamaCookie, Value: nilai, Path: "/", MaxAge: umur,
		HttpOnly: true, SameSite: http.SameSiteStrictMode,
		// Lewat Cloudflare = HTTPS; lewat LAN masih HTTP biasa
		Secure: c.GetHeader("X-Forwarded-Proto") == "https",
	})
}

// POST /api/login  body: {"username","password","ingat":true}
func Login(c *gin.Context) {
	// Lewat tunnel semua request berasal dari cloudflared; IP asli ada di header ini
	ip := c.GetHeader("CF-Connecting-IP")
	if ip == "" {
		ip = c.ClientIP()
	}
	c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, 4096)
	var req struct {
		Username string `json:"username" binding:"required"`
		Password string `json:"password" binding:"required"`
		Ingat    bool   `json:"ingat"`
	}
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "message": "Isi username dan password"})
		return
	}
	if !ambilJatah(ip, time.Now()) {
		c.JSON(http.StatusTooManyRequests, gin.H{"ok": false, "message": "Terlalu banyak percobaan. Coba lagi 15 menit lagi."})
		return
	}
	if !utils.CekLogin(req.Username, req.Password) {
		c.JSON(http.StatusUnauthorized, gin.H{"ok": false, "message": "Username atau password salah"})
		return
	}
	muGagal.Lock()
	delete(gagal, ip)
	muGagal.Unlock()

	umur, maxAge := 24*time.Hour, 0 // MaxAge 0 = hilang saat browser ditutup
	if req.Ingat {
		umur, maxAge = utils.UmurSesi, int(utils.UmurSesi.Seconds())
	}
	pasangCookie(c, utils.BuatToken(time.Now().Add(umur)), maxAge)
	c.JSON(http.StatusOK, gin.H{"ok": true, "username": req.Username})
}

// POST /api/logout
func Logout(c *gin.Context) {
	pasangCookie(c, "", -1)
	c.JSON(http.StatusOK, gin.H{"ok": true})
}

// GET /api/sesi
func Sesi(c *gin.Context) {
	c.JSON(http.StatusOK, gin.H{"ok": true, "username": os.Getenv("ADMIN_USER")})
}

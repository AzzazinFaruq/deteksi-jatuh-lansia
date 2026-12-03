// Data sensor langsung. Hanya disimpan di memori (tidak masuk database).
package controllers

import (
	"net/http"
	"sync"
	"time"

	"project-iot/server/utils"

	"github.com/gin-gonic/gin"
)

const maksTelemetri = 300 // per perangkat, +-5 menit kalau 1x/detik

type Telemetri struct {
	Perangkat string    `json:"perangkat" binding:"required"`
	Ax        float64   `json:"ax" binding:"gte=-20,lte=20"` // g
	Ay        float64   `json:"ay" binding:"gte=-20,lte=20"`
	Az        float64   `json:"az" binding:"gte=-20,lte=20"`
	Gyro      float64   `json:"gyro" binding:"gte=0,lte=4000"`          // dps, gabungan 3 sumbu
	Tilt      *float64  `json:"tilt" binding:"omitempty,gte=0,lte=180"` // null = belum kalibrasi postur
	Waktu     time.Time `json:"waktu"`
}

var (
	muTelemetri sync.Mutex
	telemetri   = map[string][]Telemetri{}
)

func simpanTelemetri(t Telemetri) {
	muTelemetri.Lock()
	defer muTelemetri.Unlock()
	d := append(telemetri[t.Perangkat], t)
	if len(d) > maksTelemetri {
		d = d[len(d)-maksTelemetri:]
	}
	telemetri[t.Perangkat] = d
}

// POST /api/telemetri  (ESP32)
func TerimaTelemetri(c *gin.Context) {
	var t Telemetri
	if err := c.ShouldBindJSON(&t); err != nil || !namaPerangkat.MatchString(t.Perangkat) {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"ok": false, "error": "Invalid values"})
		return
	}
	t.Waktu = time.Now() // jam server, bukan dari alat
	simpanTelemetri(t)
	utils.SSE.Publish("telemetri", t)
	c.JSON(http.StatusOK, gin.H{"ok": true})
}

// GET /api/telemetri?perangkat=ALAT-01  (dashboard, terlama dulu)
func IndexTelemetri(c *gin.Context) {
	muTelemetri.Lock()
	data := append([]Telemetri{}, telemetri[c.Query("perangkat")]...)
	muTelemetri.Unlock()
	c.JSON(http.StatusOK, gin.H{"ok": true, "data": data})
}

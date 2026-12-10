// Endpoint real-time untuk dashboard (Server-Sent Events)
package controllers

import (
	"io"
	"time"

	"project-iot/server/utils"

	"github.com/gin-gonic/gin"
)

// GET /api/stream
// Event: "kejadian" (data Kejadian), "perangkat" (data Perangkat), "telemetri" (data Telemetri),
// "perintah" (data Perintah, tiap statusnya berubah), "kalibrasi" (EventKalibrasi), "ping" (jaga koneksi)
func Stream(c *gin.Context) {
	ch := utils.SSE.Subscribe()
	defer utils.SSE.Unsubscribe(ch)

	c.Header("Content-Type", "text/event-stream")
	c.Header("Cache-Control", "no-cache")
	c.Header("X-Accel-Buffering", "no")

	ping := time.NewTicker(20 * time.Second)
	defer ping.Stop()

	c.SSEvent("ping", "halo")
	c.Writer.Flush()

	c.Stream(func(w io.Writer) bool {
		select {
		case e := <-ch:
			c.SSEvent(e.Name, e.Data)
			return true
		case <-ping.C:
			if !utils.SesiSah(c.Request) { // sesi habis selagi halaman terbuka
				return false
			}
			c.SSEvent("ping", time.Now().Unix())
			return true
		case <-c.Request.Context().Done():
			return false
		}
	})
}

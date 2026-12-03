package middleware

import (
	"net/http"

	"project-iot/server/utils"

	"github.com/gin-gonic/gin"
)

// Untuk dashboard: wajib cookie sesi dari /api/login
func LoginMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		if !utils.SesiSah(c.Request) {
			c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"ok": false, "message": "Silakan login"})
			return
		}
		c.Header("Cache-Control", "no-store")
		c.Next()
	}
}

func SecurityHeaders() gin.HandlerFunc {
	return func(c *gin.Context) {
		c.Header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
		c.Header("X-Content-Type-Options", "nosniff")
		c.Header("Referrer-Policy", "no-referrer")
		c.Next()
	}
}

package middleware

import (
	"crypto/subtle"
	"net/http"
	"os"

	"github.com/gin-gonic/gin"
)

// Untuk ESP32: wajib header X-API-Key yang sama dengan API_KEY di .env
func ApiKeyMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		expected := os.Getenv("API_KEY")
		key := c.GetHeader("X-API-Key")
		if expected == "" || subtle.ConstantTimeCompare([]byte(expected), []byte(key)) != 1 {
			c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"ok": false, "error": "Invalid key"})
			return
		}
		c.Next()
	}
}

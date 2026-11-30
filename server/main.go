package main

import (
	"embed"
	"io/fs"
	"net/http"
	"os"
	"time"

	"project-iot/server/controllers"
	middleware "project-iot/server/middlewares"
	"project-iot/server/models"

	"github.com/gin-gonic/gin"
	_ "time/tzdata" // zona waktu Asia/Jakarta tetap ada walau OS tidak punya tzdata (mis. Windows, image scratch)
)

//go:embed web
var webFiles embed.FS

func main() {
	port := os.Getenv("APP_PORT")
	if port == "" {
		port = "8000"
	}

	// Dipakai HEALTHCHECK Docker (image scratch tidak punya curl/wget)
	if len(os.Args) > 1 && os.Args[1] == "healthcheck" {
		client := http.Client{Timeout: 3 * time.Second}
		res, err := client.Get("http://127.0.0.1:" + port + "/healthz")
		if err != nil || res.StatusCode != http.StatusOK {
			os.Exit(1)
		}
		os.Exit(0)
	}

	//Run Database Setup (juga load .env)
	models.ConnectDatabase()

	router := gin.Default()

	router.GET("/healthz", func(c *gin.Context) {
		sqlDB, err := models.DB.DB()
		if err != nil || sqlDB.PingContext(c.Request.Context()) != nil {
			c.String(http.StatusServiceUnavailable, "db down")
			return
		}
		c.String(http.StatusOK, "ok")
	})

	api := router.Group("/api")

	// Dari ESP32 (wajib header X-API-Key)
	alat := api.Group("", middleware.ApiKeyMiddleware())
	alat.POST("/heartbeat", controllers.Heartbeat)
	alat.POST("/kejadian", controllers.LaporKejadian)

	// Dari dashboard
	api.GET("/perangkat", controllers.IndexPerangkat)
	api.PATCH("/perangkat/:kode", controllers.UbahNamaPerangkat)
	api.GET("/kejadian", controllers.IndexKejadian)
	api.PATCH("/kejadian/:id/tangani", controllers.TanganiKejadian)
	api.GET("/stream", controllers.Stream)

	// Dashboard (HTML/JS/CSS di folder web/, ikut masuk ke binary)
	web, _ := fs.Sub(webFiles, "web")
	router.NoRoute(gin.WrapH(http.FileServer(http.FS(web))))

	router.Run(":" + port)
}

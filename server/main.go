package main

import (
	"embed"
	"io/fs"
	"log"
	"net/http"
	"os"
	"time"

	"project-iot/server/controllers"
	middleware "project-iot/server/middlewares"
	"project-iot/server/models"
	"project-iot/server/utils"

	"github.com/gin-gonic/gin"
	_ "time/tzdata" // zona waktu Asia/Jakarta tetap ada walau OS tidak punya tzdata (mis. Windows, image scratch)
)

// Hasil build React (cd frontend && npm run build). "all:" supaya .keep ikut,
// jadi go build tetap jalan walau frontend belum di-build.
//
//go:embed all:frontend/dist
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
	if err := utils.SiapkanSesi(); err != nil {
		log.Fatal(err)
	}
	go controllers.AwasiAlarm() // alarm tanpa kabar dari alat -> darurat; perintah tanpa kabar -> ditutup

	router := gin.Default()
	router.SetTrustedProxies(nil)
	router.Use(middleware.SecurityHeaders())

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
	alat.POST("/telemetri", controllers.TerimaTelemetri)
	alat.GET("/perintah", controllers.AmbilPerintah)
	alat.POST("/kalibrasi", controllers.LaporKalibrasi)

	api.POST("/login", controllers.Login)
	api.POST("/logout", controllers.Logout)

	// Dari dashboard (wajib login)
	dash := api.Group("", middleware.LoginMiddleware())
	dash.GET("/sesi", controllers.Sesi)
	dash.GET("/telemetri", controllers.IndexTelemetri)
	dash.GET("/perangkat", controllers.IndexPerangkat)
	dash.PATCH("/perangkat/:kode", controllers.UbahPerangkat)
	dash.POST("/perangkat/:kode/kalibrasi", controllers.MintaKalibrasi)
	dash.GET("/kejadian", controllers.IndexKejadian)
	dash.PATCH("/kejadian/:id/tangani", controllers.TanganiKejadian)
	dash.GET("/riwayat-perintah", controllers.IndexPerintah)
	dash.GET("/stream", controllers.Stream)

	// Dashboard React (ikut masuk ke binary)
	web, _ := fs.Sub(webFiles, "frontend/dist")
	router.NoRoute(gin.WrapH(http.FileServer(http.FS(web))))

	router.Run(":" + port)
}

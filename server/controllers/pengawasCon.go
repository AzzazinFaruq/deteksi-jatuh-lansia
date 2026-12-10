// Pengawas: menaikkan alarm yang tertahan menjadi darurat, menutup perintah ke alat yang tanpa kabar
package controllers

import (
	"log"
	"time"

	"project-iot/server/models"
	"project-iot/server/utils"
)

// Alat mengirim "darurat" sendiri 30 dtk setelah alarm. Kalau alat putus (WiFi hilang,
// baterai habis) laporan itu tidak pernah sampai dan kejadian tertahan di "alarm".
// Lewat batas ini tanpa kabar, server yang menaikkan statusnya.
const batasAlarm = 45 * time.Second

// perluDarurat: kejadian masih "alarm" dan sudah melewati batas.
func perluDarurat(k models.Kejadian, now time.Time) bool {
	return k.Status == models.StatusAlarm && now.Sub(k.Waktu) >= batasAlarm
}

// AwasiAlarm dijalankan sekali sebagai goroutine dari main.
func AwasiAlarm() {
	for range time.Tick(5 * time.Second) {
		tutupPerintahBasi(time.Now()) // perintah ke alat yang tidak ada kabarnya
		var daftar []models.Kejadian
		if err := models.DB.Where("status = ? AND waktu <= ?", models.StatusAlarm, time.Now().Add(-batasAlarm)).
			Find(&daftar).Error; err != nil {
			log.Println("pengawas alarm:", err)
			continue
		}
		for _, k := range daftar {
			now := time.Now()
			if !perluDarurat(k, now) {
				continue
			}
			ubah := terapkanLaporan(&k, models.StatusDarurat, now)
			if ubah == nil {
				continue
			}
			// status = alarm di WHERE: jangan menimpa laporan alat yang masuk bersamaan
			res := models.DB.Model(&models.Kejadian{}).Where("id = ? AND status = ?", k.Id, models.StatusAlarm).Updates(ubah)
			if res.Error != nil {
				log.Println("pengawas alarm:", res.Error)
				continue
			}
			if res.RowsAffected == 1 {
				utils.SSE.Publish("kejadian", k)
			}
		}
	}
}

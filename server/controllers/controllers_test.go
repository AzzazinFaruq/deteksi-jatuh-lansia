package controllers

import (
	"testing"
	"time"

	"project-iot/server/models"
)

func TestJatahLogin(t *testing.T) {
	now := time.Now()
	for i := 0; i < maksGagal; i++ {
		if !ambilJatah("a", now) {
			t.Fatal("jatah habis terlalu cepat")
		}
	}
	if ambilJatah("a", now) || !ambilJatah("b", now) || !ambilJatah("a", now.Add(jendelaGagal+time.Second)) {
		t.Fatal("pembatas login salah")
	}
}

func TestTelemetriDibatasi(t *testing.T) {
	for i := 0; i < maksTelemetri+5; i++ {
		simpanTelemetri(Telemetri{Perangkat: "T", Gyro: float64(i)})
	}
	d := telemetri["T"]
	if len(d) != maksTelemetri || d[0].Gyro != 5 {
		t.Fatalf("len=%d awal=%v", len(d), d[0].Gyro)
	}
}

func TestTerapkanLaporan(t *testing.T) {
	now := time.Now()
	k := models.Kejadian{Status: models.StatusAlarm}

	if terapkanLaporan(&k, models.StatusAlarm, now) != nil {
		t.Fatal("kirim ulang status sama harus tanpa perubahan")
	}
	if u := terapkanLaporan(&k, models.StatusDarurat, now); u == nil || k.Status != models.StatusDarurat || k.DaruratPada == nil {
		t.Fatalf("darurat tidak tercatat: %v", u)
	}

	// Keluarga menandai aman, lalu alat mengonfirmasi buzzer mati
	k.Status = models.StatusDitangani
	u := terapkanLaporan(&k, models.LaporAlarmMati, now)
	if u == nil || k.AlarmMatiPada == nil || k.Status != models.StatusDitangani || u["status"] != nil {
		t.Fatalf("konfirmasi alarm_mati salah: %v %+v", u, k)
	}
	if terapkanLaporan(&k, models.LaporAlarmMati, now.Add(time.Second)) != nil || !k.AlarmMatiPada.Equal(now) {
		t.Fatal("konfirmasi ulang tidak boleh mengubah waktu")
	}
	if terapkanLaporan(&k, models.StatusDibatalkan, now) != nil || k.Status != models.StatusDitangani {
		t.Fatal("status ditangani tidak boleh ditimpa alat")
	}

	// Dibatalkan lewat tombol alat juga berarti buzzer mati
	b := models.Kejadian{Status: models.StatusAlarm}
	if terapkanLaporan(&b, models.StatusDibatalkan, now); b.Status != models.StatusDibatalkan || b.AlarmMatiPada == nil {
		t.Fatalf("dibatalkan salah: %+v", b)
	}
}

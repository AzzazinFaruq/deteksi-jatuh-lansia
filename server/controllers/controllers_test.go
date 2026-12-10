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

func TestAmbilKalibrasi(t *testing.T) {
	now := time.Now()
	antrianKal["K"] = perintahKal{"postur", now, 7}
	if j, id := ambilKalibrasi("K", now); j != "postur" || id != 7 {
		t.Fatalf("perintah kalibrasi salah: %q %d", j, id)
	}
	if j, id := ambilKalibrasi("K", now); j != "" || id != 0 {
		t.Fatal("perintah kalibrasi harus sekali pakai")
	}
	antrianKal["K"] = perintahKal{"sensor", now, 8}
	if j, id := ambilKalibrasi("K", now.Add(batasKalibrasi+time.Second)); j != "" || id != 0 {
		t.Fatal("perintah kedaluwarsa tidak boleh dijalankan")
	}
}

func TestPerluDarurat(t *testing.T) {
	now := time.Now()
	cek := func(status string, umur time.Duration, mau bool) {
		k := models.Kejadian{Status: status, Waktu: now.Add(-umur)}
		if perluDarurat(k, now) != mau {
			t.Errorf("%s umur %v: mau %v", status, umur, mau)
		}
	}
	cek(models.StatusAlarm, 10*time.Second, false)
	cek(models.StatusAlarm, 46*time.Second, true)
	cek(models.StatusDibatalkan, time.Hour, false)
	cek(models.StatusDitangani, time.Hour, false)
	cek(models.StatusDarurat, time.Hour, false)
}

func TestTerapkanStatus(t *testing.T) {
	now := time.Now()
	p := models.Perintah{Status: models.PerintahDikirim, DibuatPada: now}

	u := terapkanStatus(&p, models.PerintahDiambil, "", now.Add(time.Second))
	if p.Status != models.PerintahDiambil || p.DiambilPada == nil || p.SelesaiPada != nil || u["keterangan"] != nil {
		t.Fatalf("diambil salah: %+v %v", p, u)
	}
	terapkanStatus(&p, models.PerintahBerjalan, "", now.Add(2*time.Second))
	if p.MulaiPada == nil || p.SelesaiPada != nil || p.Selesai() {
		t.Fatalf("berjalan salah: %+v", p)
	}
	u = terapkanStatus(&p, models.PerintahGagal, "alat bergerak", now.Add(8*time.Second))
	if !p.Selesai() || p.SelesaiPada == nil || p.Keterangan != "alat bergerak" || u["selesai_pada"] == nil ||
		!p.DiperbaruiPada.Equal(now.Add(8*time.Second)) || !p.DiambilPada.Equal(now.Add(time.Second)) {
		t.Fatalf("gagal salah: %+v %v", p, u)
	}
	for _, s := range []string{models.PerintahBerhasil, models.PerintahBatal, models.PerintahKedaluwarsa, models.PerintahTanpaHasil} {
		if !(models.Perintah{Status: s}).Selesai() {
			t.Errorf("%s harus status akhir", s)
		}
	}
}

func TestNasibPerintah(t *testing.T) {
	now := time.Now()
	cek := func(jenis, status string, umur time.Duration, mau string) {
		t.Helper()
		p := models.Perintah{Jenis: jenis, Status: status, DibuatPada: now.Add(-umur), DiperbaruiPada: now.Add(-umur)}
		if ke, ket := nasibPerintah(p, now); ke != mau || (ke != "") != (ket != "") {
			t.Errorf("%s %s umur %v: dapat %q (%q), mau %q", jenis, status, umur, ke, ket, mau)
		}
	}
	// Kalibrasi: 30 dtk untuk diambil, 60 dtk untuk hasil
	cek(models.PerintahKalSensor, models.PerintahDikirim, 10*time.Second, "")
	cek(models.PerintahKalSensor, models.PerintahDikirim, 31*time.Second, models.PerintahKedaluwarsa)
	cek(models.PerintahKalPostur, models.PerintahDiambil, 31*time.Second, "")
	cek(models.PerintahKalPostur, models.PerintahDiambil, 61*time.Second, models.PerintahTanpaHasil)
	cek(models.PerintahKalPostur, models.PerintahBerjalan, 61*time.Second, models.PerintahTanpaHasil)
	// Matikan buzzer: berlaku 24 jam (alat boleh terputus dulu)
	cek(models.PerintahMatikan, models.PerintahDikirim, time.Hour, "")
	cek(models.PerintahMatikan, models.PerintahDikirim, 25*time.Hour, models.PerintahKedaluwarsa)
	cek(models.PerintahMatikan, models.PerintahDiambil, time.Hour, "")
	cek(models.PerintahMatikan, models.PerintahDiambil, 25*time.Hour, models.PerintahTanpaHasil)
	// Status akhir tidak disentuh lagi
	cek(models.PerintahKalSensor, models.PerintahBerhasil, 48*time.Hour, "")
	cek(models.PerintahMatikan, models.PerintahBatal, 48*time.Hour, "")
}

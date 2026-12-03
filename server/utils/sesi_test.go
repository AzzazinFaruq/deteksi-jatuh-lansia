package utils

import (
	"net/http"
	"testing"
	"time"
)

func TestSesi(t *testing.T) {
	t.Setenv("ADMIN_USER", "admin")
	t.Setenv("ADMIN_PASSWORD", "pendek")
	t.Setenv("SESSION_SECRET", "0123456789abcdef0123456789abcdef")
	if SiapkanSesi() == nil {
		t.Fatal("password pendek harus ditolak")
	}
	t.Setenv("ADMIN_PASSWORD", "password-panjang")
	if err := SiapkanSesi(); err != nil {
		t.Fatal(err)
	}
	if !CekLogin("admin", "password-panjang") || CekLogin("admin", "salah") || CekLogin("x", "password-panjang") {
		t.Fatal("CekLogin salah")
	}

	sah := func(token string) bool {
		r, _ := http.NewRequest("GET", "/", nil)
		r.AddCookie(&http.Cookie{Name: NamaCookie, Value: token})
		return SesiSah(r)
	}
	baik := BuatToken(time.Now().Add(time.Hour))
	if !sah(baik) {
		t.Fatal("token baik ditolak")
	}
	if sah("9"+baik) || sah("") || sah("123") || sah(BuatToken(time.Now().Add(-time.Hour))) {
		t.Fatal("token palsu/kedaluwarsa diterima")
	}
	t.Setenv("ADMIN_PASSWORD", "password-baru-panjang")
	_ = SiapkanSesi()
	if sah(baik) {
		t.Fatal("ganti password harus membatalkan sesi lama")
	}
}

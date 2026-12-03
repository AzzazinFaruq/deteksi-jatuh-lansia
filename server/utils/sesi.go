// Sesi login dashboard: cookie bertanda tangan HMAC, tanpa tabel di database
package utils

import (
	"crypto/hmac"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"errors"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"
)

const (
	NamaCookie = "sesi_jatuh"
	UmurSesi   = 30 * 24 * time.Hour
)

var kunciSesi []byte

// Dipanggil sekali saat start. Server menolak jalan tanpa login yang layak,
// karena dashboard dibuka ke internet.
func SiapkanSesi() error {
	if os.Getenv("ADMIN_USER") == "" || len(os.Getenv("ADMIN_PASSWORD")) < 12 || len(os.Getenv("SESSION_SECRET")) < 32 {
		return errors.New("isi .env: ADMIN_USER, ADMIN_PASSWORD (min 12 karakter), SESSION_SECRET (min 32 karakter)")
	}
	// Password ikut jadi kunci: ganti password = semua sesi lama batal
	m := hmac.New(sha256.New, []byte(os.Getenv("SESSION_SECRET")))
	m.Write([]byte(os.Getenv("ADMIN_USER") + "\x00" + os.Getenv("ADMIN_PASSWORD")))
	kunciSesi = m.Sum(nil)
	return nil
}

func CekLogin(user, password string) bool {
	sama := func(a, b string) int {
		x, y := sha256.Sum256([]byte(a)), sha256.Sum256([]byte(b))
		return subtle.ConstantTimeCompare(x[:], y[:])
	}
	return sama(user, os.Getenv("ADMIN_USER"))&sama(password, os.Getenv("ADMIN_PASSWORD")) == 1
}

func tandaTangan(isi string) string {
	m := hmac.New(sha256.New, kunciSesi)
	m.Write([]byte(isi))
	return hex.EncodeToString(m.Sum(nil))
}

func BuatToken(habis time.Time) string {
	isi := strconv.FormatInt(habis.Unix(), 10)
	return isi + "." + tandaTangan(isi)
}

func SesiSah(r *http.Request) bool {
	ck, err := r.Cookie(NamaCookie)
	if err != nil || len(kunciSesi) == 0 {
		return false
	}
	isi, ttd, ok := strings.Cut(ck.Value, ".")
	if !ok || !hmac.Equal([]byte(ttd), []byte(tandaTangan(isi))) {
		return false
	}
	habis, err := strconv.ParseInt(isi, 10, 64)
	return err == nil && time.Now().Unix() < habis
}

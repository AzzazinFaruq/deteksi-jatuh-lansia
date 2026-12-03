package controllers

import (
	"testing"
	"time"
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

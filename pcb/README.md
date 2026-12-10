# PCB SafeBelt C3 (50 x 70 mm, 2 layer)

Dibuat oleh `buat_pcb.py` (KiCad 10). Ubah posisi/jalur di skrip, lalu jalankan ulang:

    python3 pcb/buat_pcb.py
    kicad-cli pcb drc --refill-zones pcb/safebelt_c3.kicad_pcb

Buka di KiCad: `pcb/safebelt_c3.kicad_pcb`. Pesan ke pabrik: `safebelt_c3_gerber.zip`
(2 layer, 1,6 mm, 50 x 70 mm). Pratinjau: `atas.png`, `bawah.png` (sisi bawah tercermin).

| Ref | Komponen | Sambungan |
|---|---|---|
| U1 | ESP32-C3 Super Mini (header betina 2x8, jarak baris 15,24 mm) | USB-C di tepi atas |
| U2 | GY-521 MPU6050 (header 1x8) | VCC-3V3, SCL-GPIO6, SDA-GPIO7, AD0-GND |
| SW1 | Saklar geser SPDT 3 kaki 2,54 mm | baterai -> 5V |
| SW2 | Tombol 6x6 mm | GPIO9 (paralel tombol BOOT) |
| BZ1 | Buzzer aktif 12 mm, kaki 7,6 mm | GPIO10 |
| R1, R2 | 100k | pembagi baterai -> GPIO3 |
| C1 / C2 | 100 uF elko / 100 nF | 5V / ADC |
| J1 | Header 2 pin | kabel dari OUT+/OUT- TP4056 |
| TP4056 | modul dengan proteksi, ditempel double tape | B+/B- ke LiPo |

Sebelum cetak: cocokkan urutan pin U1 dengan board Super Mini-mu (klon bisa beda),
dan jarak kaki saklar/buzzer dengan komponen yang dibeli.

#!/usr/bin/env python3
"""Gambar rangkaian SafeBelt C3 (tanpa pembaca baterai) -> rangkaian.png"""
import os
import subprocess

DIR = os.path.dirname(os.path.abspath(__file__))
o = ['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="990" font-family="DejaVu Sans, sans-serif">',
     '<rect width="100%" height="100%" fill="white"/>',
     '<text x="40" y="48" font-size="28" font-weight="bold">Rangkaian SafeBelt (ESP32-C3 Super Mini)</text>',
     '<text x="40" y="78" font-size="16" fill="#555">Ikuti warna kabel. Titik bulat = sambungan. Semua garis hitam = GND (jadi satu).</text>']


def kotak(x, y, w, h, judul, warna="#eef3fb", sub=None):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{warna}" stroke="#333" stroke-width="2.5"/>')
    o.append(f'<text x="{x + w / 2}" y="{y + 30}" font-size="19" font-weight="bold" text-anchor="middle">{judul}</text>')
    if sub:
        o.append(f'<text x="{x + w / 2}" y="{y + 52}" font-size="13" text-anchor="middle" fill="#555">{sub}</text>')


def pin(x, y, label, sisi, aktif=True):
    """sisi: 'kiri' = label di kanan pin (pin di tepi kiri kotak), 'kanan' sebaliknya"""
    warna = "#f2c14e" if aktif else "#ccc"
    o.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{warna}" stroke="#333" stroke-width="1.5"/>')
    dx, anc = (14, "start") if sisi == "kiri" else (-14, "end")
    o.append(f'<text x="{x + dx}" y="{y + 6}" font-size="17" text-anchor="{anc}" '
             f'font-weight="{"bold" if aktif else "normal"}" fill="{"#000" if aktif else "#999"}">{label}</text>')


def kabel(titik, warna, lebar=5, label=None, lpos=None):
    d = "M" + " L".join(f"{x},{y}" for x, y in titik)
    o.append(f'<path d="{d}" fill="none" stroke="{warna}" stroke-width="{lebar}" stroke-linejoin="round" stroke-linecap="round"/>')
    if label:
        lx, ly = lpos
        o.append(f'<rect x="{lx - 4}" y="{ly - 17}" width="{len(label) * 11 + 10}" height="23" rx="4" fill="white" stroke="{warna}" stroke-width="1.5"/>')
        o.append(f'<text x="{lx}" y="{ly}" font-size="16" font-weight="bold" fill="{warna}">{label}</text>')


def titik(x, y, warna):
    o.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{warna}"/>')


BUS = 890
MERAH, ORANYE, HITAM, UNGU, BIRU, HIJAU, PINK, TOSKA = "#d62728", "#ff7f0e", "#111", "#8e44ad", "#1f77b4", "#2ca02c", "#e84393", "#0fa3b1"

# ---------- C3 Super Mini (tengah)
CX, CY, CW, CH = 600, 180, 230, 470
kotak(CX, CY, CW, CH, "ESP32-C3", "#e8f0fe", "Super Mini (USB di atas)")
KI = ["5V", "GND", "3V3", "GPIO4", "GPIO3", "GPIO2", "GPIO1", "GPIO0"]
KA = ["GPIO5", "GPIO6", "GPIO7", "GPIO8", "GPIO9", "GPIO10", "GPIO20", "GPIO21"]
PAKAI_KI = {"5V", "GND", "3V3"}
PAKAI_KA = {"GPIO6", "GPIO7", "GPIO9", "GPIO10"}
py = lambda i: CY + 95 + i * 48
for i, n in enumerate(KI):
    pin(CX, py(i), n, "kiri", n in PAKAI_KI)
for i, n in enumerate(KA):
    pin(CX + CW, py(i), n, "kanan", n in PAKAI_KA)

# ---------- Baterai, TP4056, saklar, elko (kiri)
kotak(30, 560, 150, 120, "Baterai", "#fff4e0", "LiPo 3,7 V")
pin(180, 600, "+", "kanan")
pin(180, 650, "–", "kanan")
kotak(250, 490, 170, 230, "TP4056", "#fff4e0", "(yang ada proteksi)")
pin(250, 600, "B+", "kiri")
pin(250, 650, "B–", "kiri")
pin(420, 580, "OUT+", "kanan")
pin(420, 690, "OUT–", "kanan")
o.append('<text x="335" y="745" font-size="13" text-anchor="middle" fill="#555">USB di sini = isi baterai</text>')

kabel([(180, 600), (250, 600)], MERAH, 5)
kabel([(180, 650), (250, 650)], HITAM, 5)

kotak(250, 190, 170, 180, "Saklar", "#f3f3f3", "ON / OFF")
pin(420, 275, "pinggir", "kanan")
pin(420, 335, "tengah", "kanan")

# OUT+ -> tengah saklar
kabel([(420, 580), (480, 580), (480, 335), (420, 335)], ORANYE, 5, "baterai", (488, 545))
# pinggir saklar -> 5V
kabel([(420, 275), (CX, py(0))], MERAH, 5)
titik(520, py(0), MERAH)
o.append(f'<text x="470" y="{py(0) - 14}" font-size="16" font-weight="bold" fill="{MERAH}">5V</text>')

# Elko antara 5V dan GND
kotak(500, 400, 70, 80, "Elko", "#f3f3f3")
o.append('<text x="535" y="470" font-size="12" text-anchor="middle">470µF</text>')
kabel([(520, py(0)), (520, 400)], MERAH, 4)
o.append('<text x="526" y="394" font-size="16" font-weight="bold" fill="#d62728">+</text>')
kabel([(550, 480), (550, BUS)], HITAM, 4)
o.append('<text x="556" y="500" font-size="16" font-weight="bold">–</text>')

# ---------- GND bus (bawah)

kabel([(300, BUS), (1360, BUS)], HITAM, 6)
o.append(f'<text x="300" y="{BUS + 32}" font-size="17" font-weight="bold">GND (semua garis hitam disambung jadi satu)</text>')
kabel([(420, 690), (440, 690), (440, BUS)], HITAM, 5)
titik(440, BUS, HITAM)
titik(550, BUS, HITAM)
kabel([(CX, py(1)), (580, py(1)), (580, BUS)], HITAM, 5)
titik(580, BUS, HITAM)

# ---------- MPU6050 (kanan atas)
MX, MY = 1120, 150
kotak(MX, MY, 230, 470, "MPU6050", "#e9f7ef", "GY-521")
MP = ["VCC", "GND", "SCL", "SDA", "XDA", "XCL", "AD0", "INT"]
MPAKAI = {"VCC", "GND", "SCL", "SDA", "AD0"}
mpy = lambda i: MY + 95 + i * 48
for i, n in enumerate(MP):
    pin(MX, mpy(i), n, "kiri", n in MPAKAI)

# 3V3 -> VCC (lewat atas)
kabel([(CX, py(2)), (565, py(2)), (565, 130), (1060, 130), (1060, mpy(0)), (MX, mpy(0))], UNGU, 5, "3V3", (760, 124))
# GPIO6 -> SCL, GPIO7 -> SDA
kabel([(CX + CW, py(1)), (1000, py(1)), (1000, mpy(3)), (MX, mpy(3))], BIRU, 5, "SDA", (900, py(1) - 8))
kabel([(CX + CW, py(2)), (980, py(2)), (980, mpy(2)), (MX, mpy(2))], HIJAU, 5, "SCL", (880, py(2) + 30))
# GND & AD0 -> GND bus
kabel([(MX, mpy(1)), (1080, mpy(1)), (1080, BUS)], HITAM, 5)
kabel([(MX, mpy(6)), (1080, mpy(6))], HITAM, 5)
titik(1080, mpy(6), HITAM)
titik(1080, BUS, HITAM)

# ---------- Buzzer & tombol (kanan bawah)
kotak(1120, 660, 230, 90, "Buzzer aktif", "#fdecea")
pin(1120, 695, "+", "kiri")
pin(1120, 730, "–", "kiri")
kabel([(CX + CW, py(5)), (940, py(5)), (940, 695), (1120, 695)], TOSKA, 5, "GPIO10", (950, 688))
kabel([(1120, 730), (1100, 730), (1100, BUS)], HITAM, 5)
titik(1100, BUS, HITAM)

kotak(1120, 770, 230, 90, "Tombol", "#fdecea")
pin(1120, 805, "kaki 1", "kiri")
pin(1120, 840, "kaki 2", "kiri")
kabel([(CX + CW, py(4)), (920, py(4)), (920, 805), (1120, 805)], PINK, 5, "GPIO9", (930, 798))
kabel([(1120, 840), (1100, 840)], HITAM, 5)
titik(1100, 840, HITAM)

# catatan
o.append('<text x="40" y="965" font-size="15" fill="#555">Pin abu-abu = tidak dipakai. Jangan colok USB C3 saat saklar ON. Elko: kaki panjang (+) ke 5V.</text>')
o.append("</svg>")

svg = os.path.join(DIR, "rangkaian.svg")
open(svg, "w").write("\n".join(o))
subprocess.run(["rsvg-convert", "-o", os.path.join(DIR, "rangkaian.png"), svg], check=True)
os.remove(svg)
print("Tersimpan: rangkaian.png")

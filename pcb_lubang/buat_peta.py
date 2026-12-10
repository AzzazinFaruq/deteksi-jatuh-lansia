#!/usr/bin/env python3
"""
Peta perakitan SafeBelt C3 di PCB lubang 5 x 7 cm (18 kolom A-R x 24 baris).

    python3 pcb_lubang/buat_peta.py   -> atas.png, bawah.png, sambungan.txt

Lubang ditulis KOLOM+BARIS, mis. F2 = kolom F baris 2 (dilihat dari ATAS, USB C3 di atas).
"timah"  = jalur timah / kawat tembaga telanjang di sisi bawah, menyambung lubang bersebelahan.
"kabel"  = kabel berisolasi (boleh menyilang apa saja).
Skrip memeriksa: tiap net tersambung semua, dan tidak ada lubang yang dipakai dua net.
"""
import os
import subprocess
import sys

DIR = os.path.dirname(os.path.abspath(__file__))
KOLOM = "ABCDEFGHIJKLMNOPQR"
NC, NR = 18, 24


def h(s):
    """'F2' -> (6, 2)"""
    return (KOLOM.index(s[0]) + 1, int(s[1:]))


def nama(c):
    return f"{KOLOM[c[0] - 1]}{c[1]}"


# ------------------------------------------------------------------ KOMPONEN
# (ref, keterangan, [(lubang, label pin, net)], kotak badan (kolom1, baris1, kolom2, baris2) atau lingkaran)
U1_KIRI = [("5V", "V5"), ("G", "GND"), ("3V3", "3V3"), ("4", None), ("3", "ADC"), ("2", None), ("1", None), ("0", None)]
U1_KANAN = [("5", None), ("6", "SDA"), ("7", "SCL"), ("8", None), ("9", "BTN"), ("10", "BUZ"), ("20", None), ("21", None)]
MPU = [("INT", None), ("AD0", "GND"), ("XCL", None), ("XDA", None), ("SDA", "SDA"), ("SCL", "SCL"), ("GND", "GND"), ("VCC", "3V3")]

KOMPONEN = [
    ("U1", "ESP32-C3 Super Mini (header betina)",
     [(f"F{2 + i}", n, net) for i, (n, net) in enumerate(U1_KIRI)] +
     [(f"L{2 + i}", n, net) for i, (n, net) in enumerate(U1_KANAN)],
     ("kotak", 5.45, 0.75, 12.55, 9.85)),
    ("U2", "GY-521 MPU6050 (header betina, modul ke bawah)",
     [(f"{KOLOM[5 + i]}11", n, net) for i, (n, net) in enumerate(MPU)],
     ("kotak", 5.3, 10.5, 13.7, 16.8)),
    ("SW1", "Saklar geser 3 kaki (A3 ke 5V, A4 baterai)", [("A3", "", "V5"), ("A4", "", "VBAT"), ("A5", "", None)],
     ("kotak", 0.55, 2.45, 1.45, 5.55)),
    ("C1", "Elko 220-470uF (kaki + di D2; rebahkan kalau tinggi)", [("D2", "+", "V5"), ("D3", "-", "GND")], ("lingkaran", 4, 2.5, 1.2)),
    ("R1", "Resistor 100k", [("B3", "", "V5"), ("B7", "", "ADC")], ("kotak", 1.75, 3.6, 2.25, 6.4)),
    ("R2", "Resistor 100k", [("B8", "", "ADC"), ("B12", "", "GND")], ("kotak", 1.75, 8.6, 2.25, 11.4)),
    ("C2", "Kapasitor 100nF", [("C7", "", "ADC"), ("C8", "", "GND")], ("kotak", 2.7, 6.7, 3.3, 8.3)),
    ("SW2", "Tombol 6x6 mm", [("O13", "", "BTN"), ("R13", "", "BTN"), ("O15", "", "GND"), ("R15", "", "GND")],
     ("kotak", 15.2, 12.7, 17.8, 15.3)),
    ("BZ1", "Buzzer aktif 12 mm (+ di N21)", [("N21", "+", "BUZ"), ("Q21", "-", "GND")],
     ("lingkaran", 15.5, 21, 2.36)),
    ("J1", "Kabel dari OUT+ TP4056", [("L19", "OUT+", "VBAT")], None),
    ("J2", "Kabel dari OUT- TP4056", [("L22", "OUT-", "GND")], None),
]
# Kaki yang tersambung di dalam komponen
DALAM = [("O13", "R13"), ("O15", "R15")]

# ------------------------------------------------------------------ SAMBUNGAN
TIMAH = [
    ("V5", "A3 A2 B2 C2 D2 E2 F2"),
    ("V5", "B2 B3"),
    ("ADC", "B7 B8"),
    ("ADC", "B7 C7 D7 D6 E6 F6"),
    ("GND", "D3 E3 F3"),
    ("GND", "C8 C9 C10"),
    ("GND", "B12 C12 C11 C10"),
    ("GND", "C10 D10 E10 F10 G10 H10 I10 J10 K10 L10 M10 N10"),
    ("GND", "G10 G11"),
    ("GND", "L10 L11"),
    ("GND", "N10 N11 N12 N13 N14 N15 O15"),
    ("GND", "N15 N16 M16 M17 M18 M19 M20 M21 M22 L22"),
    ("GND", "O15 O16 P16 Q16 Q17 Q18 Q19 Q20 Q21"),
]
KABEL = [
    ("GND", "E3", "E10"),
    ("3V3", "F4", "M11"),
    ("SDA", "L3", "J11"),
    ("SCL", "L4", "K11"),
    ("BTN", "L6", "O13"),
    ("BUZ", "L7", "N21"),
    ("VBAT", "L19", "A4"),
]

WARNA = {"V5": "#d62728", "VBAT": "#ff7f0e", "GND": "#222222", "3V3": "#9467bd", "SDA": "#1f77b4",
         "SCL": "#2ca02c", "ADC": "#8c564b", "BTN": "#e377c2", "BUZ": "#17becf", None: "#999999"}

# ------------------------------------------------------------------ PEMERIKSAAN
galat = []
pemilik = {}   # lubang -> net (None = kaki tidak dipakai)
pin_net = {}
for ref, _, pins, _ in KOMPONEN:
    for lub, _, net in pins:
        c = h(lub)
        if c in pemilik:
            galat.append(f"{lub} dipakai dua kaki komponen")
        pemilik[c] = net
        pin_net[c] = (ref, net)

segmen = []
for net, jalur in TIMAH:
    titik = [h(s) for s in jalur.split()]
    for a, b in zip(titik, titik[1:]):
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) != 1:
            galat.append(f"timah {nama(a)}-{nama(b)} bukan lubang bersebelahan")
        segmen.append((net, a, b))
    for t in titik:
        if not (1 <= t[0] <= NC and 1 <= t[1] <= NR):
            galat.append(f"{nama(t)} di luar papan")
        lama = pemilik.get(t, "kosong")
        if lama == "kosong":
            pemilik[t] = net
        elif lama != net:
            galat.append(f"{nama(t)}: timah {net} menyentuh {lama}")
for net, a, b in KABEL:
    for s in (a, b):
        if pemilik.get(h(s)) != net:
            galat.append(f"kabel {net} ujung {s} bukan lubang {net} (isinya {pemilik.get(h(s))})")

# Keterhubungan per net (union-find)
induk = {}


def cari(x):
    induk.setdefault(x, x)
    while induk[x] != x:
        induk[x] = induk[induk[x]]
        x = induk[x]
    return x


def satukan(a, b):
    induk[cari(a)] = cari(b)


for _, a, b in segmen:
    satukan(a, b)
for _, a, b in KABEL:
    satukan(h(a), h(b))
for a, b in DALAM:
    satukan(h(a), h(b))
for net in sorted({n for n in pin_net.values() for n in [n[1]] if n}):
    kaki = [c for c, (_, n) in pin_net.items() if n == net]
    grup = {cari(c) for c in kaki}
    if len(grup) > 1:
        galat.append(f"net {net} terputus: " + ", ".join(sorted(nama(c) for c in kaki)))

if galat:
    print("GALAT:\n  " + "\n  ".join(galat))
    sys.exit(1)
print("Periksa OK: semua net tersambung, tidak ada lubang dobel.")

# ------------------------------------------------------------------ GAMBAR
S, M = 30, 70           # jarak lubang (px), margin
LEBAR, TINGGI = M * 2 + S * (NC - 1) + 260, M * 2 + S * (NR - 1) + 30


def xy(c, r, cermin):
    cc = NC + 1 - c if cermin else c
    return M + (cc - 1) * S, M + (r - 1) * S


def gambar(cermin):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{LEBAR}" height="{TINGGI}" font-family="DejaVu Sans, sans-serif">',
         f'<rect width="100%" height="100%" fill="white"/>',
         f'<rect x="{M - 22}" y="{M - 22}" width="{S * (NC - 1) + 44}" height="{S * (NR - 1) + 44}" rx="6" '
         f'fill="{"#c9a86a" if cermin else "#e8d9a8"}" stroke="#6b5a2e" stroke-width="2"/>']
    judul = "TAMPAK BAWAH (sisi solder) - kiri/kanan TERBALIK" if cermin else "TAMPAK ATAS (sisi komponen)"
    o.append(f'<text x="{M - 20}" y="28" font-size="18" font-weight="bold">{judul}</text>')
    for c in range(1, NC + 1):
        x, _ = xy(c, 1, cermin)
        o.append(f'<text x="{x}" y="{M - 30}" font-size="12" text-anchor="middle" fill="#444">{KOLOM[c - 1]}</text>')
        o.append(f'<text x="{x}" y="{M + S * (NR - 1) + 40}" font-size="12" text-anchor="middle" fill="#444">{KOLOM[c - 1]}</text>')
    for r in range(1, NR + 1):
        _, y = xy(1, r, False)
        o.append(f'<text x="{M - 34}" y="{y + 4}" font-size="11" text-anchor="end" fill="#444">{r}</text>')
        o.append(f'<text x="{M + S * (NC - 1) + 34}" y="{y + 4}" font-size="11" fill="#444">{r}</text>')
    for c in range(1, NC + 1):
        for r in range(1, NR + 1):
            x, y = xy(c, r, cermin)
            o.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#d8b46a" stroke="#8a6d2f"/><circle cx="{x}" cy="{y}" r="2.4" fill="#3a2f18"/>')

    if not cermin:
        # Area TP4056 (ditempel)
        x1, y1 = xy(1, 18, False)
        x2, y2 = xy(11, 24, False)
        o.append(f'<rect x="{x1 - 12}" y="{y1 - 10}" width="{x2 - x1 + 24}" height="{y2 - y1 + 20}" fill="#3b6ea5" fill-opacity="0.25" stroke="#3b6ea5" stroke-dasharray="6 4"/>')
        o.append(f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 - 6}" font-size="14" text-anchor="middle" fill="#1d3f66">TP4056 (double tape)</text>')
        o.append(f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 + 14}" font-size="11" text-anchor="middle" fill="#1d3f66">USB di kiri - B+/B- ke LiPo - OUT+ ke L19, OUT- ke L22</text>')
        for ref, ket, pins, badan in KOMPONEN:
            if badan and badan[0] == "kotak":
                _, c1, r1, c2, r2 = badan
                ax, ay = M + (c1 - 1) * S, M + (r1 - 1) * S
                bx, by = M + (c2 - 1) * S, M + (r2 - 1) * S
                o.append(f'<rect x="{ax}" y="{ay}" width="{bx - ax}" height="{by - ay}" fill="#ffffff" fill-opacity="0.55" stroke="#333" stroke-width="1.5" rx="3"/>')
                lx, ly = (ax + bx) / 2, (ay + by) / 2
            elif badan:
                _, cx, cy, rr = badan
                px, py = xy(cx, cy, False)
                o.append(f'<circle cx="{px}" cy="{py}" r="{rr * S}" fill="#ffffff" fill-opacity="0.55" stroke="#333" stroke-width="1.5"/>')
                lx, ly = px, py
            else:
                lx, ly = xy(*h(pins[0][0]), False)
                lx += 26
            o.append(f'<text x="{lx}" y="{ly + 5}" font-size="13" font-weight="bold" text-anchor="middle">{ref}</text>')
        u1x, u1y = xy(9, 1, False)
        o.append(f'<text x="{u1x}" y="{u1y + 4}" font-size="11" text-anchor="middle">USB-C (tepi atas)</text>')
        ax, ay = xy(9, 9, False)
        o.append(f'<text x="{ax}" y="{ay + 4}" font-size="10" text-anchor="middle" fill="#a00">antena</text>')
        mx, my = xy(9.5, 15, False)
        o.append(f'<text x="{mx}" y="{my}" font-size="11" text-anchor="middle">chip menghadap atas</text>')
    else:
        for net, a, b in segmen:
            x1, y1 = xy(*a, True)
            x2, y2 = xy(*b, True)
            o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#b8b8b8" stroke-width="9" stroke-linecap="round"/>')
            o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{WARNA[net]}" stroke-width="4" stroke-linecap="round"/>')
        for net, a, b in KABEL:
            x1, y1 = xy(*h(a), True)
            x2, y2 = xy(*h(b), True)
            mx, my = (x1 + x2) / 2 + (y2 - y1) * 0.12, (y1 + y2) / 2 - (x2 - x1) * 0.12
            o.append(f'<path d="M{x1},{y1} Q{mx},{my} {x2},{y2}" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/>')
            o.append(f'<path d="M{x1},{y1} Q{mx},{my} {x2},{y2}" fill="none" stroke="{WARNA[net]}" stroke-width="3.5" stroke-dasharray="9 4" stroke-linecap="round"/>')

    for ref, _, pins, _ in KOMPONEN:
        for lub, lab, net in pins:
            x, y = xy(*h(lub), cermin)
            o.append(f'<circle cx="{x}" cy="{y}" r="8" fill="{WARNA[net]}" stroke="#000" stroke-width="1"/>')
            if not cermin and lab:
                dx = -12 if ref == "U1" and lub[0] == "F" else 12
                anchor = "end" if dx < 0 else "start"
                if ref == "U1":
                    dx, anchor = (12, "start") if lub[0] == "F" else (-12, "end")
                if ref == "U2":
                    o.append(f'<text x="{x}" y="{y + 22}" font-size="9" text-anchor="middle" transform="rotate(90 {x} {y + 22})">{lab}</text>')
                    continue
                o.append(f'<text x="{x + dx}" y="{y + 4}" font-size="10" text-anchor="{anchor}">{lab}</text>')

    # legenda
    lx = M + S * (NC - 1) + 60
    o.append(f'<text x="{lx}" y="{M}" font-size="13" font-weight="bold">Net</text>')
    for i, (net, w) in enumerate([(k, v) for k, v in WARNA.items() if k]):
        y = M + 22 + i * 22
        o.append(f'<circle cx="{lx + 8}" cy="{y - 4}" r="7" fill="{w}"/><text x="{lx + 22}" y="{y}" font-size="12">{net}</text>')
    y = M + 22 + 10 * 22
    o.append(f'<circle cx="{lx + 8}" cy="{y - 4}" r="7" fill="#999"/><text x="{lx + 22}" y="{y}" font-size="12">tidak dipakai</text>')
    if cermin:
        y += 40
        o.append(f'<line x1="{lx}" y1="{y}" x2="{lx + 30}" y2="{y}" stroke="#b8b8b8" stroke-width="9"/><line x1="{lx}" y1="{y}" x2="{lx + 30}" y2="{y}" stroke="#d62728" stroke-width="4"/>')
        o.append(f'<text x="{lx + 38}" y="{y + 4}" font-size="12">jalur timah /</text><text x="{lx + 38}" y="{y + 19}" font-size="12">kawat telanjang</text>')
        y += 45
        o.append(f'<path d="M{lx},{y} L{lx + 30},{y}" stroke="#1f77b4" stroke-width="3.5" stroke-dasharray="9 4"/>')
        o.append(f'<text x="{lx + 38}" y="{y + 4}" font-size="12">kabel berisolasi</text>')
    o.append("</svg>")
    return "\n".join(o)


for berkas, cermin in [("atas", False), ("bawah", True)]:
    svg = os.path.join(DIR, berkas + ".svg")
    with open(svg, "w") as f:
        f.write(gambar(cermin))
    subprocess.run(["rsvg-convert", "-o", os.path.join(DIR, berkas + ".png"), svg], check=True)
    os.remove(svg)

# ------------------------------------------------------------------ DAFTAR TEKS
baris = ["DAFTAR SAMBUNGAN (lubang dilihat dari ATAS: kolom A di kiri, baris 1 di atas/USB)", "",
         "KOMPONEN:"]
for ref, ket, pins, _ in KOMPONEN:
    baris.append(f"  {ref:4} {ket}: " + ", ".join(f"{l}{'=' + lab if lab else ''}" for l, lab, _ in pins))
baris += ["", "JALUR TIMAH (sisi bawah, sambung lubang berurutan):"]
for net, jalur in TIMAH:
    baris.append(f"  {net:5} {' - '.join(jalur.split())}")
baris += ["", "KABEL BERISOLASI:"]
for net, a, b in KABEL:
    baris.append(f"  {net:5} {a} -> {b}")
with open(os.path.join(DIR, "sambungan.txt"), "w") as f:
    f.write("\n".join(baris) + "\n")
print("Tersimpan: atas.png, bawah.png, sambungan.txt")

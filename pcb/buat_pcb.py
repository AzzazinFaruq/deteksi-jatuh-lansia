#!/usr/bin/env python3
"""
Membuat PCB SafeBelt (ESP32-C3 Super Mini) 50 x 70 mm untuk KiCad 10.

    python3 pcb/buat_pcb.py      -> pcb/safebelt_c3.kicad_pcb (+ .kicad_pro)

Semua modul (C3 Super Mini, GY-521/MPU6050) dipasang lewat header 2,54 mm,
jadi footprint dibuat langsung di sini (tidak butuh library KiCad).
TP4056 ditempel (double tape) di area bertanda; OUT+/OUT- disambung kabel pendek ke J1.

Koordinat dalam mm, (0,0) = pojok kiri atas papan. Ubah posisi di bagian TATA LETAK.
"""
import os
import pcbnew as p

DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(DIR, "safebelt_c3.kicad_pcb")
W, H = 50.0, 70.0
OX, OY = 100.0, 100.0          # geser ke tengah lembar KiCad
P = 2.54

board = p.NewBoard(OUT)
mm = p.FromMM


def V(x, y):
    return p.VECTOR2I(mm(OX + x), mm(OY + y))


# ---------------------------------------------------------------- NET
NETS = {}
for n in ["GND", "VBAT", "V5", "3V3", "SDA", "SCL", "BUZ", "BTN", "ADC_BAT"]:
    ni = p.NETINFO_ITEM(board, n)
    board.Add(ni)
    NETS[n] = ni

# ---------------------------------------------------------------- BANTUAN


def silk_text(teks, x, y, size=1.0, layer=p.F_SilkS, parent=None, mirror=False):
    t = p.PCB_TEXT(parent or board)
    t.SetText(teks)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(p.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15))
    if mirror:
        t.SetMirrored(True)
    (parent or board).Add(t)
    return t


def garis(x1, y1, x2, y2, layer=p.F_SilkS, w=0.15, parent=None):
    s = p.PCB_SHAPE(parent or board)
    s.SetShape(p.SHAPE_T_SEGMENT)
    s.SetStart(V(x1, y1))
    s.SetEnd(V(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    (parent or board).Add(s)


def kotak(x1, y1, x2, y2, layer=p.F_SilkS, w=0.15, parent=None):
    for a, b in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
        garis(*a, *b, layer=layer, w=w, parent=parent)


def lingkaran(cx, cy, r, layer=p.F_SilkS, w=0.15, parent=None):
    s = p.PCB_SHAPE(parent or board)
    s.SetShape(p.SHAPE_T_CIRCLE)
    s.SetCenter(V(cx, cy))
    s.SetEnd(V(cx + r, cy))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    (parent or board).Add(s)


def footprint(ref, nilai, pads, label_xy=None, outline=None):
    """pads: list (nomor, x, y, net atau None, persegi?) dalam koordinat papan."""
    fp = p.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue(nilai)
    fp.SetFPID(p.LIB_ID("", nilai.replace(" ", "_")))
    x0, y0 = pads[0][1], pads[0][2]
    fp.SetPosition(V(x0, y0))
    for num, x, y, net, persegi in pads:
        pad = p.PAD(fp)
        pad.SetNumber(str(num))
        pad.SetAttribute(p.PAD_ATTRIB_PTH)
        pad.SetLayerSet(p.PAD.PTHMask())
        pad.SetShape(p.PAD_SHAPE_RECT if persegi else p.PAD_SHAPE_CIRCLE)
        pad.SetSize(p.VECTOR2I(mm(1.7), mm(1.7)))
        pad.SetDrillSize(p.VECTOR2I(mm(1.0), mm(1.0)))
        pad.SetPosition(V(x, y))
        if net:
            pad.SetNet(NETS[net])
        fp.Add(pad)
    if outline:
        kotak(*outline, layer=p.F_SilkS, parent=fp)
        kotak(outline[0] - 0.25, outline[1] - 0.25, outline[2] + 0.25, outline[3] + 0.25,
              layer=p.F_CrtYd, w=0.05, parent=fp)
    fp.Reference().SetPosition(V(*(label_xy or (x0, y0 - 2))))
    fp.Reference().SetTextSize(p.VECTOR2I(mm(1), mm(1)))
    fp.Value().SetVisible(False)
    board.Add(fp)
    return fp


def lubang_baut(ref, x, y):
    fp = p.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue("M3")
    fp.SetPosition(V(x, y))
    pad = p.PAD(fp)
    pad.SetAttribute(p.PAD_ATTRIB_NPTH)
    pad.SetLayerSet(p.PAD.UnplatedHoleMask())
    pad.SetShape(p.PAD_SHAPE_CIRCLE)
    pad.SetSize(p.VECTOR2I(mm(3.2), mm(3.2)))
    pad.SetDrillSize(p.VECTOR2I(mm(3.2), mm(3.2)))
    pad.SetPosition(V(x, y))
    fp.Add(pad)
    lingkaran(x, y, 3.0, layer=p.F_CrtYd, w=0.05, parent=fp)
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    board.Add(fp)


def jalur(net, titik, lebar=0.4, layer=p.F_Cu):
    for (x1, y1), (x2, y2) in zip(titik, titik[1:]):
        t = p.PCB_TRACK(board)
        t.SetStart(V(x1, y1))
        t.SetEnd(V(x2, y2))
        t.SetWidth(mm(lebar))
        t.SetLayer(layer)
        t.SetNet(NETS[net])
        board.Add(t)


def via(net, x, y):
    v = p.PCB_VIA(board)
    v.SetPosition(V(x, y))
    v.SetWidth(mm(0.8))
    v.SetDrill(mm(0.4))
    v.SetNet(NETS[net])
    board.Add(v)


def zona(net, layer, titik, prioritas=0):
    z = p.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(NETS[net])
    z.SetAssignedPriority(prioritas)
    z.SetLocalClearance(mm(0.4))
    z.SetMinThickness(mm(0.3))
    z.SetPadConnection(p.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.4))
    z.SetThermalReliefSpokeWidth(mm(0.5))
    ol = z.Outline()
    ol.NewOutline()
    for x, y in titik:
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
    return z


def larangan(x1, y1, x2, y2):
    """Area antena: tanpa tembaga (jalur, via, pour) di kedua sisi."""
    z = p.ZONE(board)
    z.SetIsRuleArea(True)
    ls = p.LSET()
    ls.AddLayer(p.F_Cu)
    ls.AddLayer(p.B_Cu)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]:
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)


# ---------------------------------------------------------------- TATA LETAK
# U1 ESP32-C3 Super Mini (tampak atas, USB-C di tepi atas). Dua baris 8 pin, jarak baris 15,24 mm.
# Urutan pin umum Super Mini - COCOKKAN dengan tulisan di board kamu sebelum cetak!
UXL, UXR, UY0 = 25 - 7.62, 25 + 7.62, 2.6
KIRI = [("5V", "V5"), ("G", "GND"), ("3V3", "3V3"), ("4", None), ("3", "ADC_BAT"), ("2", None), ("1", None), ("0", None)]
KANAN = [("5", None), ("6", "SDA"), ("7", "SCL"), ("8", None), ("9", "BTN"), ("10", "BUZ"), ("20", None), ("21", None)]
pads = [(i + 1, UXL, UY0 + i * P, net, i == 0) for i, (_, net) in enumerate(KIRI)]
pads += [(i + 9, UXR, UY0 + i * P, net, False) for i, (_, net) in enumerate(KANAN)]
u1 = footprint("U1", "ESP32-C3 SuperMini", pads, label_xy=(25, 11.5), outline=(16, 0.2, 34, 22.7))
for i, (nama, _) in enumerate(KIRI):
    silk_text(nama, UXL + 2.4, UY0 + i * P, 0.8, parent=u1)
for i, (nama, _) in enumerate(KANAN):
    silk_text(nama, UXR - 2.2, UY0 + i * P, 0.8, parent=u1)
silk_text("USB-C", 25, 1.6, 0.9, parent=u1)
silk_text("ANTENA", 25, 21.3, 0.8, parent=u1)
larangan(16, 18.6, 34, 23.4)

# U2 GY-521 (MPU6050): header 8 pin di y=30, modul menggantung ke bawah. Urutan dari KANAN ke kiri.
MPU = [("VCC", "3V3"), ("GND", "GND"), ("SCL", "SCL"), ("SDA", "SDA"), ("XDA", None), ("XCL", None), ("AD0", "GND"), ("INT", None)]
MY = 30.0
pads = [(i + 1, 33.89 - i * P, MY, net, i == 0) for i, (_, net) in enumerate(MPU)]
u2 = footprint("U2", "GY-521 MPU6050", pads, label_xy=(25, 38), outline=(14.5, 28.7, 35.5, 44.7))
for i, (nama, _) in enumerate(MPU):
    t = silk_text(nama, 33.89 - i * P, MY + 2.4, 0.8, parent=u2)
    t.SetTextAngleDegrees(90)
silk_text("chip menghadap ATAS", 25, 41, 0.8, parent=u2)

# SW1 saklar geser 3 pin (2,54 mm), di tepi kiri. 1 = ke 5V, 2 = tengah (baterai), 3 = kosong
footprint("SW1", "Saklar geser SPDT", [(1, 2.8, 9.0, "V5", True), (2, 2.8, 11.54, "VBAT", False),
                                       (3, 2.8, 14.08, None, False)],
          label_xy=(2.8, 6.8), outline=(1.2, 7.6, 4.4, 15.5))
silk_text("ON", 6.2, 9.0, 0.8)

# C1 100 uF elko (jarak kaki 2,54). + di atas
footprint("C1", "100uF", [(1, 12.5, 6.0, "V5", True), (2, 12.5, 8.54, "GND", False)], label_xy=(10.3, 4.2))
silk_text("+", 14.3, 6.0, 0.9)
# R1 / R2 100k (jarak kaki 10,16), pembagi tegangan baterai -> GPIO3
footprint("R1", "100k", [(1, 9.0, 10.0, "V5", False), (2, 9.0, 20.16, "ADC_BAT", False)], label_xy=(7.0, 15.0),
          outline=(8.0, 12.0, 10.0, 18.16))
footprint("R2", "100k", [(1, 9.0, 22.7, "ADC_BAT", False), (2, 9.0, 32.86, "GND", False)], label_xy=(7.0, 27.8),
          outline=(8.0, 24.7, 10.0, 30.86))
footprint("C2", "100nF", [(1, 12.5, 20.16, "ADC_BAT", False), (2, 12.5, 22.7, "GND", False)], label_xy=(12.5, 25.0))

# J1 dari OUT+ / OUT- modul TP4056 (kabel pendek)
footprint("J1", "TP4056 OUT", [(1, 28.5, 50.0, "VBAT", True), (2, 28.5, 52.54, "GND", False)],
          label_xy=(28.5, 47.8), outline=(27.2, 48.7, 29.8, 53.84))
silk_text("+", 30.6, 50.0, 0.9)
silk_text("-", 30.6, 52.54, 0.9)

# SW2 tombol 6x6 mm (paralel tombol BOOT): batal alarm / kalibrasi
footprint("SW2", "Tombol 6x6", [(1, 40.5, 36.0, "BTN", False), (1, 47.0, 36.0, "BTN", False),
                                (2, 40.5, 40.5, "GND", False), (2, 47.0, 40.5, "GND", False)],
          label_xy=(43.75, 33.8))
lingkaran(43.75, 38.25, 1.75)
kotak(41.8, 35.3, 45.7, 41.2)
silk_text("TOMBOL", 43.75, 43.0, 0.8)

# BZ1 buzzer aktif 12 mm (jarak kaki 7,6 mm)
bz = footprint("BZ1", "Buzzer aktif 12mm", [(1, 39.2, 56.0, "BUZ", True), (2, 46.8, 56.0, "GND", False)],
               label_xy=(43.0, 48.6))
lingkaran(43.0, 56.0, 6.0, parent=bz)
silk_text("+", 39.2, 53.4, 0.9)

# Area tempel modul TP4056 (26 x 17 mm), USB di tepi kiri papan
kotak(0.6, 46.2, 26.0, 63.2)
silk_text("TP4056 (double tape)", 13.3, 52.0, 1.0)
silk_text("USB isi baterai <-", 9.0, 54.6, 0.8)
silk_text("OUT+/OUT- -> J1", 15.5, 57.2, 0.8)
silk_text("B+/B- -> baterai LiPo", 13.3, 59.8, 0.8)

for i, (x, y) in enumerate([(3.5, 3.5), (46.5, 3.5), (3.5, 66.5), (46.5, 66.5)]):
    lubang_baut(f"H{i + 1}", x, y)

silk_text("SafeBelt C3 v1", 36.0, 66.0, 1.0)
silk_text("50 x 70 mm", 36.0, 68.0, 0.8)
silk_text("SafeBelt C3 v1 - sisi bawah", 25.0, 66.5, 1.0, layer=p.B_SilkS, mirror=True)

# ---------------------------------------------------------------- JALUR
# Daya (lebar 0,8 mm)
jalur("V5", [(2.8, 9.0), (5.0, 9.0), (8.0, 6.0), (12.5, 6.0), (14.5, 6.0), (14.5, UY0), (UXL, UY0)], 0.8)
jalur("V5", [(9.0, 6.0), (9.0, 10.0)], 0.6)
jalur("VBAT", [(28.5, 50.0), (28.5, 45.5), (7.0, 45.5), (5.5, 44.0), (5.5, 11.54), (2.8, 11.54)], 0.8)
# Baterai -> ADC
jalur("ADC_BAT", [(9.0, 20.16), (9.0, 22.7)])
jalur("ADC_BAT", [(9.0, 20.16), (12.5, 20.16), (14.2, 20.16), (14.2, 14.5), (15.9, UY0 + 4 * P), (UXL, UY0 + 4 * P)])
# I2C ke MPU (sisi atas)
# SDA (GPIO6): turun di luar, lalu pindah ke sisi bawah lewat via supaya tidak menyilang SCL
jalur("SDA", [(UXR, UY0 + 1 * P), (39.0, UY0 + 1 * P), (39.0, 26.5), (34.5, 26.5)])
via("SDA", 34.5, 26.5)
jalur("SDA", [(34.5, 26.5), (26.27, 26.5), (26.27, MY)], 0.4, p.B_Cu)
jalur("SCL", [(UXR, UY0 + 2 * P), (37.0, UY0 + 2 * P), (37.0, 24.5), (28.81, 24.5), (28.81, MY)])
# 3V3 ke VCC MPU (sisi bawah, menyeberang di bawah I2C)
jalur("3V3", [(UXL, UY0 + 2 * P), (15.3, 9.7), (14.0, 11.0), (14.0, 32.5), (33.89, 32.5), (33.89, MY)], 0.5, p.B_Cu)
# Tombol & buzzer (sisi bawah, menyeberang di bawah I2C)
jalur("BTN", [(UXR, UY0 + 4 * P), (41.5, UY0 + 4 * P), (41.5, 34.5), (40.5, 36.0)], 0.4, p.B_Cu)
jalur("BTN", [(40.5, 36.0), (47.0, 36.0)])   # kedua kaki tombol yang tersambung di dalam
jalur("BUZ", [(UXR, UY0 + 5 * P), (36.0, UY0 + 5 * P), (36.0, 50.0), (39.2, 53.2), (39.2, 56.0)], 0.5, p.B_Cu)

# ---------------------------------------------------------------- TEPI + GND
tepi = p.PCB_SHAPE(board)
tepi.SetShape(p.SHAPE_T_RECT)
tepi.SetStart(V(0, 0))
tepi.SetEnd(V(W, H))
tepi.SetLayer(p.Edge_Cuts)
tepi.SetWidth(mm(0.1))
board.Add(tepi)

batas = [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]
zona("GND", p.B_Cu, batas)
zona("GND", p.F_Cu, batas)

ds = board.GetDesignSettings()
ds.m_TrackMinWidth = mm(0.25)
ds.m_MinClearance = mm(0.25)

p.ZONE_FILLER(board).Fill(board.Zones())
p.SaveBoard(OUT, board)

pro = OUT.replace(".kicad_pcb", ".kicad_pro")
if not os.path.exists(pro):
    with open(pro, "w") as f:
        f.write('{\n  "meta": {"filename": "safebelt_c3.kicad_pro", "version": 1}\n}\n')
print("Tersimpan:", OUT)

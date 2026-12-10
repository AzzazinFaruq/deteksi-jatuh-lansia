// Casing SafeBelt (PCB lubang 5x7 cm + ESP32-C3 Super Mini), baterai di bawah PCB.
// Buka di OpenSCAD, ubah angka di bagian UKURAN, lalu F6 -> Export STL.
// Pilih bagian yang mau di-export lewat variabel `bagian`.
//
// Sumbu: X = lebar PCB (kolom A..R kiri->kanan), Y = panjang PCB (baris 24 di y kecil,
// baris 1/USB C3 di y besar), Z = tinggi. Semua dalam mm.

bagian = "semua";      // "kotak", "tutup", "tombol", "klip", atau "semua" (pratinjau)

// ---------------- UKURAN (ubah sesuai barangmu) ----------------
pcb_w = 50;            // lebar PCB
pcb_l = 70;            // panjang PCB
pcb_t = 1.6;           // tebal PCB
tinggi_isi = 24;       // tinggi tumpukan: baterai + PCB + komponen tertinggi
celah = 1.0;           // offset jaga-jaga tiap sisi
celah_atas = 2.0;      // offset jaga-jaga di atas komponen tertinggi
baterai_tebal = 8;     // tebal baterai LiPo (PCB ditopang di atasnya)
dinding = 2.0;
lantai = 2.0;
tutup_t = 2.0;
r_sudut = 3;

// Grid PCB lubang 5x7 (18 x 24 lubang, jarak 2,54). Margin = jarak lubang pertama ke tepi.
pitch = 2.54;
mx = (pcb_w - 17 * pitch) / 2;
my = (pcb_l - 23 * pitch) / 2;
function hx(kolom) = mx + (kolom - 1) * pitch;           // kolom 1 = A
function hy(baris) = pcb_l - (my + (baris - 1) * pitch); // baris 1 = dekat USB C3

// ---------------- turunan ----------------
dalam_w = pcb_w + 2 * celah;
dalam_l = pcb_l + 2 * celah;
dalam_h = tinggi_isi + celah_atas;
luar_w = dalam_w + 2 * dinding;
luar_l = dalam_l + 2 * dinding;
luar_h = lantai + dalam_h;
pcb_z = lantai + baterai_tebal + 0.5;     // bawah PCB
pcb_atas = pcb_z + pcb_t;
ox = dinding + celah;                     // posisi pojok PCB di dalam kotak
oy = dinding + celah;

// Posisi lubang tembus (relatif PCB) - sesuai peta pcb_lubang/
c3_usb   = [hx(9), 0];                    // USB-C C3: tengah kolom F..L, di tepi atas (baris 1)
c3_usb_z = pcb_atas + 8.5 + 1.0 + 1.6;    // header betina 8,5 + PCB modul + setengah USB
tp_usb_y = hy(21);                        // USB TP4056 di tepi kiri, baris 18-24
tp_usb_z = pcb_atas + 1 + 1.2 + 1.6;      // double tape + PCB modul + setengah USB
sw1_y    = hy(4);                         // saklar geser A3..A5 (dipasang rebah, tuas keluar dinding kiri)
sw1_z    = pcb_atas + 2.5;
tombol   = [hx(16.5), hy(14)];            // tombol 6x6 di O13..R15
tombol_t = 5.0;                           // tinggi tombol 6x6 dari PCB
buzzer   = [hx(15.5), hy(21)];            // buzzer N21..Q21

$fn = 48;

module kotak_bulat(w, l, h, r) {
    hull() for (x = [r, w - r], y = [r, l - r]) translate([x, y, 0]) cylinder(r = r, h = h);
}

module kotak() {
    difference() {
        kotak_bulat(luar_w, luar_l, luar_h, r_sudut);
        translate([dinding, dinding, lantai]) kotak_bulat(dalam_w, dalam_l, dalam_h + 1, max(r_sudut - dinding, 0.5));
        // USB-C C3 (dinding atas, untuk flash)
        translate([ox + c3_usb[0] - 6.5, luar_l - dinding - 1, c3_usb_z - 4]) cube([13, dinding + 2, 8]);
        // USB TP4056 (dinding kiri, untuk isi baterai)
        translate([-1, oy + tp_usb_y - 6, tp_usb_z - 3.5]) cube([dinding + 2, 12, 7]);
        // Saklar (dinding kiri)
        translate([-1, oy + sw1_y - 5, sw1_z - 2.5]) cube([dinding + 2, 10, 5]);
        // Lubang baut klip sabuk
        for (y = [luar_l / 2 - 15, luar_l / 2 + 15]) translate([luar_w / 2, y, -1]) cylinder(d = 3.4, h = lantai + 2);
    }
    // Rel penopang PCB di dua sisi panjang (di atas baterai)
    for (x = [dinding, luar_w - dinding - celah - 1.5])
        translate([x, dinding + 6, lantai]) cube([celah + 1.5, dalam_l - 12, pcb_z - lantai]);
    // Rel penopang di sisi bawah (dekat baris 24), sisi USB C3 dibiarkan bebas
    translate([dinding + 8, dinding, lantai]) cube([dalam_w - 16, celah + 1.5, pcb_z - lantai]);
}

module tutup() {
    difference() {
        union() {
            kotak_bulat(luar_w, luar_l, tutup_t, r_sudut);
            // bibir masuk ke kotak (rapat geser)
            translate([dinding + 0.25, dinding + 0.25, tutup_t])
                difference() {
                    kotak_bulat(dalam_w - 0.5, dalam_l - 0.5, 3, max(r_sudut - dinding, 0.5));
                    translate([1.5, 1.5, -1]) kotak_bulat(dalam_w - 3.5, dalam_l - 3.5, 5, 0.5);
                }
            // pena penekan PCB di 4 pojok (menahan PCB dari atas)
            for (x = [ox + 2, ox + pcb_w - 2], y = [oy + 2, oy + pcb_l - 2])
                translate([x, y, tutup_t]) cylinder(d = 3, h = luar_h - pcb_atas);
            // pemandu tombol
            translate([ox + tombol[0], oy + tombol[1], tutup_t]) cylinder(d = 10, h = 4);
        }
        // lubang tombol
        translate([ox + tombol[0], oy + tombol[1], -1]) cylinder(d = 6.6, h = 10);
        // lubang suara buzzer
        for (dx = [-3.5, 0, 3.5], dy = [-3.5, 0, 3.5])
            translate([ox + buzzer[0] + dx, oy + buzzer[1] + dy, -1]) cylinder(d = 2, h = tutup_t + 2);
        // teks
        translate([luar_w / 2, luar_l - 12, -0.01]) mirror([1, 0, 0])
            linear_extrude(0.6) text("SafeBelt", size = 6, halign = "center", font = "DejaVu Sans:style=Bold");
    }
}

// Tutup dipasang terbalik (sisi luar menghadap atas) -> posisi pada kotak
module tutup_terpasang() {
    translate([0, luar_l, luar_h + tutup_t]) rotate([180, 0, 0]) tutup();
}

// Pendorong tombol: menjembatani tutup ke tombol 6x6 di PCB
module tombol_pendorong() {
    panjang = luar_h - (pcb_atas + tombol_t) + tutup_t + 1;   // menonjol 1 mm di atas tutup
    cylinder(d = 6, h = panjang);
    cylinder(d = 9, h = 1.5);   // kerah, supaya tidak lepas ke atas
}

// Klip sabuk (sabuk lebar <= 40 mm), dibaut M3 ke lantai kotak
module klip() {
    lebar = 46; tebal = 3; celah_sabuk = 4.5;
    difference() {
        union() {
            translate([-lebar / 2, -20, 0]) cube([lebar, 40, tebal]);
            for (x = [-lebar / 2, lebar / 2 - 4]) translate([x, -20, 0]) cube([4, 40, tebal + celah_sabuk]);
            translate([-lebar / 2, -20, tebal + celah_sabuk]) cube([lebar, 40, tebal]);
        }
        for (y = [-15, 15]) translate([0, y, -1]) cylinder(d = 3.4, h = 20);
        for (y = [-15, 15]) translate([0, y, tebal + celah_sabuk - 0.5]) cylinder(d = 6.5, h = 10);
    }
}

if (bagian == "kotak") kotak();
else if (bagian == "tutup") tutup();
else if (bagian == "tombol") tombol_pendorong();
else if (bagian == "klip") klip();
else {
    kotak();
    color("lightblue", 0.6) tutup_terpasang();
    // pratinjau PCB & baterai
    color("green", 0.5) translate([ox, oy, pcb_z]) cube([pcb_w, pcb_l, pcb_t]);
    color("orange", 0.5) translate([ox + 5, oy + 10, lantai]) cube([34, 50, baterai_tebal]);
    color("gray") translate([ox + tombol[0], oy + tombol[1], pcb_atas + tombol_t]) tombol_pendorong();
    color("pink") translate([luar_w / 2, luar_l / 2, 0]) mirror([0, 0, 1]) klip();
}
q
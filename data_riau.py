# -*- coding: utf-8 -*-
"""
Data Provinsi Riau untuk dashboard_riau.py.

Semua angka ditanam di sini supaya dashboard bisa jalan tanpa internet. Angka berasal dari publikasi
resmi (BPS, Bank Indonesia, SK Gubernur Riau, SKK Migas, Kementan) atau liputan media yang mengutipnya.
Data yang tidak ditemukan ditandai n/a (NaN) beserta catatannya di NA_NOTES.

Jalankan  python data_riau.py  untuk menulis ulang file data gabungan di folder data/.
"""

import base64
import io
import json
import math
import zlib
from functools import lru_cache
from pathlib import Path

import pandas as pd

# ============================================================================
# 1. Utilitas format angka gaya Indonesia
# ============================================================================
def fmt(x, des=0, prefix="", suffix=""):
    """1234567.891 -> '1.234.567,89'. None/NaN -> 'n/a'."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    s = f"{x:,.{des}f}"
    s = s.replace(",", "\u0001").replace(".", ",").replace("\u0001", ".")
    return f"{prefix}{s}{suffix}"


def rp(x, des=0):
    return fmt(x, des, prefix="Rp")


def juta(x, des=2):
    return fmt(x / 1e6, des, suffix=" juta")


# ============================================================================
# 2. DATA (ditanam di script)
# ============================================================================
# ---- 2a. Indikator provinsi -------------------------------------------------
PROV = {
    "penduduk_2025": 6_811_160,          # BPS, proyeksi pertengahan 2025
    "penduduk_2020": 6_394_087,          # Sensus Penduduk 2020
    "penduduk_2010": 5_538_367,          # Sensus Penduduk 2010
    "kepadatan_2025": 75.73,             # jiwa/km2 (BPS)
    "luas_km2": 89_935.90,               # BPS (luas wilayah provinsi)
    "pdrb_adhb_tw3_2026": 351.08,        # triliun Rp, Tw III-2026
    "pdrb_adhk_tw3_2026": 159.88,        # triliun Rp
    "porsi_pdb_nasional": 5.28,          # % Tw III-2026, peringkat 6 nasional
    "growth_yoy_tw3_2026": 4.65,
    "growth_qtq_tw3_2026": 3.45,
    "growth_ctc_tw3_2026": 4.76,
    "growth_2025": 4.79,
    "growth_2024": 3.52,
    "ipm_2026": 76.91,
    "ipm_nas_2026": 76.59,
    "miskin_mar_2026": 6.19,
    "miskin_jiwa_mar_2026": 470_800,
    "tpt_agu_2026": 4.12,
    "tpak_agu_2026": 66.23,
    "inflasi_nov_2026": 3.37,
    "inflasi_nas_nov_2026": 3.01,
    "ump_2026": 3_780_496,
    "porsi_ekspor_pdrb": 33.15,          # % PDRB pengeluaran, Tw III-2026
}

# ---- 2b. Pertumbuhan ekonomi triwulanan (y-on-y, %) ------------------------
GROWTH = pd.DataFrame({
    "Triwulan": ["Tw I-2025", "Tw II-2025", "Tw III-2025", "Tw IV-2025",
                 "Tw I-2026", "Tw II-2026", "Tw III-2026"],
    "Riau": [4.65, 4.59, 4.98, 4.94, 4.89, 4.75, 4.65],
    "Nasional": [4.87, 5.12, 5.04, 5.39, 5.61, 5.29, 5.47],
})

# ---- 2c. Inflasi tahunan (y-on-y, %) ----------------------------------------
INFLASI = pd.DataFrame({
    "Periode": ["Mar 2025", "Jun 2025", "Sep 2025", "Des 2025",
                "Mar 2026", "Jun 2026", "Sep 2026", "Nov 2026"],
    "Riau": [0.68, 0.98, 5.08, 4.88, 3.65, 4.55, 2.79, 3.37],
})
SASARAN_INFLASI = (1.5, 3.5)  # 2,5 ± 1 %

# ---- 2d. IPM (metode baru) --------------------------------------------------
IPM_TREN = pd.DataFrame({
    "Tahun": [2020, 2021, 2022, 2023, 2024, 2025, 2026],
    "Riau": [73.67, 73.89, 74.45, 74.95, 75.67, 76.31, 76.91],
    "Nasional": [72.81, 73.16, 73.77, 74.39, 75.02, 75.90, 76.59],
})
IPM_KOMPONEN_2026 = {
    "Umur harapan hidup": "74,97 tahun",
    "Harapan lama sekolah": "13,45 tahun",
    "Rata-rata lama sekolah": "9,56 tahun",
    "Pengeluaran riil per kapita": "Rp12,814 juta/tahun",
}

# ---- 2e. Kemiskinan (%) -----------------------------------------------------
MISKIN_TREN = pd.DataFrame({
    "Periode": ["Sep 2024", "Mar 2025", "Sep 2025", "Mar 2026"],
    "Riau": [6.36, 6.16, 6.30, 6.19],
    "Nasional": [8.57, 8.47, 8.25, 8.07],
})

# ---- 2f. Ketenagakerjaan ----------------------------------------------------
TPT_TREN = pd.DataFrame({
    "Tahun": ["Agu 2022", "Agu 2023", "Agu 2024", "Agu 2025", "Agu 2026"],
    "TPT": [4.37, 4.23, 3.70, 4.16, 4.12],
})
TPT_GENDER = pd.DataFrame({"Periode":["Agu 2025"]*2,"Jenis kelamin":["Laki-laki","Perempuan"],"TPT":[3.81,4.80]})
TENAGA_KERJA = {"Penduduk usia kerja":5034095,"Bekerja":3210929,"Formal (%)":48,"Informal (%)":52,
    "TPAK Agu 2025 (%)":66.55,"Angkatan kerja":3390000,"Pengangguran":139830}
LAPANGAN_KERJA = pd.DataFrame({
    "Sektor": ["Pertanian, kehutanan & perikanan", "Perdagangan besar & eceran",
               "Industri pengolahan", "Lainnya"],
    "Persen": [36.22, 16.72, 8.32, round(100 - 36.22 - 16.72 - 8.32, 2)],
})

# ---- 2g. Struktur PDRB Tw III-2026 -----------------------------------------
STRUKTUR_PDRB = pd.DataFrame({
    "Lapangan usaha": ["Industri pengolahan", "Pertanian, kehutanan & perikanan",
                       "Pertambangan & penggalian", "Lainnya"],
    "Porsi": [28.96, 27.74, 19.00, round(100 - 28.96 - 27.74 - 19.00, 2)],
    "Tumbuh": [None, None, -0.26, None],
})
PENGELUARAN_PDRB = pd.DataFrame({
    "Komponen": ["Ekspor", "Konsumsi rumah tangga", "PMTB (investasi fisik)"],
    "Porsi": [33.15, 31.88, 29.47],
})

# ---- 2h. UMP ----------------------------------------------------------------
UMP = pd.DataFrame({
    "Tahun": ["2025", "2026"],
    "UMP": [3_508_776.22, 3_780_496],
})

# ---- 2i. Data 12 kabupaten/kota --------------------------------------------
KAB = pd.DataFrame([
    # nama, jenis, ibukota, lat, lon, luas, penduduk2025, kec, kel, desa, ipm2024,
    # miskin2025, umk2026, julukan
    ["Kuantan Singingi", "Kabupaten", "Teluk Kuantan", -0.53, 101.56, 5457.86, 352780, 15, 11, 218,
     74.00, 6.99, 3_949_467, "Negeri Jalur"],
    ["Indragiri Hulu", "Kabupaten", "Rengat", -0.38, 102.55, 7871.85, 474400, 14, 16, 178,
     72.75, 5.83, 3_988_406, "n/a"],
    ["Indragiri Hilir", "Kabupaten", "Tembilahan", -0.32, 103.16, 13521.26, 692190, 20, 39, 197,
     70.07, 4.95, 3_780_496, "Negeri Seribu Parit"],
    ["Pelalawan", "Kabupaten", "Pangkalan Kerinci", 0.39, 101.85, 13262.11, 421240, 12, 14, 104,
     75.25, 7.24, 3_894_261, "n/a"],
    ["Siak", "Kabupaten", "Siak Sri Indrapura", 0.79, 102.05, 7805.54, 490380, 14, 9, 122,
     76.52, 4.40, 4_001_327, "Negeri Istana"],
    ["Kampar", "Kabupaten", "Bangkinang", 0.34, 101.03, 10352.80, 908390, 21, 8, 242,
     76.29, 6.29, 3_898_211, "Serambi Mekkah Riau"],
    ["Rokan Hulu", "Kabupaten", "Pasir Pengaraian", 0.86, 100.27, 7658.15, 601630, 16, 6, 139,
     73.07, 8.71, 3_819_353, "Negeri Seribu Suluk"],
    ["Bengkalis", "Kabupaten", "Bengkalis", 1.47, 102.10, 8616.36, 598330, 11, 19, 136,
     76.37, 6.08, 4_155_318, "Negeri Junjungan"],
    ["Rokan Hilir", "Kabupaten", "Bagansiapiapi", 2.16, 100.81, 9068.46, 682620, 18, 25, 159,
     72.46, 7.16, 3_783_053, "Negeri Seribu Kubah"],
    ["Kepulauan Meranti", "Kabupaten", "Selatpanjang", 1.01, 102.71, 3623.56, 215590, 9, 5, 96,
     69.64, 20.51, 3_780_496, "Kota Sagu"],
    ["Pekanbaru", "Kota", "Pekanbaru", 0.51, 101.45, 638.33, 1036560, 15, 83, 0,
     84.26, 3.19, 3_998_179, "Kota Bertuah"],
    ["Dumai", "Kota", "Dumai", 1.67, 101.45, 2059.61, 337070, 7, 36, 0,
     77.03, 3.08, 4_431_175, "Kota Idaman"],
], columns=["Daerah", "Jenis", "Ibu kota", "Lat", "Lon", "Luas (km²)", "Penduduk 2025",
            "Kecamatan", "Kelurahan", "Desa", "IPM 2024", "Kemiskinan 2025 (%)",
            "UMK 2026 (Rp)", "Julukan"])
# ---- 2i-b. Tambahan dari "Provinsi Riau Dalam Angka" (BPS) -----------------
# Urutan baris = urutan KAB di atas (kode BPS 01–10, 71, 73).
RDA = pd.DataFrame({
    # Tabel 1.1.1 & 1.1.2 (RDA 2025): jumlah pulau, tinggi wilayah (mdpl), jarak ke ibu kota provinsi (km)
    "Pulau": [0, 4, 25, 43, 1, 4, 0, 19, 36, 12, 0, 0],
    "Tinggi (mdpl)": [57, 4, 3, 5, 5, 30, 91, 2, 5, 2, 10, 5],
    "Jarak ke Pekanbaru (km)": [164, 201, 293, 65, 100, 60, 180, 190, 250, 200, None, 176],
    # Tabel 2.1.2 (RDA 2025): desa (termasuk UPT) + kelurahan, kondisi 2024
    "Desa+Kelurahan 2024": [229, 194, 236, 118, 136, 250, 145, 155, 184, 101, 83, 36],
    # Tabel 3.1.1 (RDA 2025): penduduk Sensus 2020 & proyeksi 2024 (jiwa)
    "Penduduk 2020": [334_940, 444_550, 654_910, 390_050, 457_940, 841_330, 561_390, 565_570, 637_160,
                      206_120, 983_360, 316_780],
    "Laju penduduk 2020–2025 (%/th)": [1.10, 1.38, 1.17, 1.63, 1.45, 1.63, 1.47, 1.19, 1.46, 0.95, 1.12, 1.32],
    # Tabel 4.6.2 (RDA 2025): persentase penduduk miskin Maret 2024
    "Kemiskinan 2024 (%)": [7.89, 6.02, 5.66, 8.49, 5.08, 6.92, 9.62, 6.36, 7.01, 23.15, 3.15, 3.14],
    # Tabel 3.2.16 (RDA 2025): TPT & TPAK Agustus 2024 (%)
    "TPT Agu 2024 (%)": [2.48, 2.55, 1.86, 2.13, 4.53, 3.67, 2.73, 5.88, 4.31, 4.51, 4.63, 4.66],
    "TPAK Agu 2024 (%)": [65.49, 65.25, 68.19, 67.35, 67.16, 63.78, 68.13, 65.28, 65.58, 68.35, 67.20, 65.21],
    # Tabel 13.2.4 (RDA 2025): pertumbuhan PDRB ADHK 2024** (%)
    "Pertumbuhan PDRB 2024 (%)": [3.12, 3.74, 3.10, 4.36, 4.37, 2.72, 2.71, 0.93, 1.69, 3.33, 4.61, 5.02],
    # Tabel 5.3.1 & 5.3.2 (RDA 2025): perkebunan rakyat 2024* (ha, ton) — Dinas Perkebunan Riau
    "Sawit luas 2024 (ha)": [252_317, 202_899, 109_541, 188_294, 220_974, 402_861, 330_141, 282_964, 197_518,
                             249, 18_438, 90_283],
    "Sawit produksi 2024 (ton)": [550_411, 689_818, 271_483, 447_488, 645_001, 693_487, 810_660, 651_154,
                                  497_053, 1_134, 56_032, 127_319],
    "Kelapa luas 2024 (ha)": [529, 1_260, 341_070, 26_037, 106, 1_674, 962, 6_092, 4_602, 33_057, 10, 498],
    "Kelapa produksi 2024 (ton)": [491, 376, 312_019, 33_716, 41, 476, 488, 3_329, 3_451, 29_747, 7, 287],
    "Karet produksi 2024 (ton)": [71_232, 67_051, 4_549, 29_847, 6_000, 80_048, 33_779, 21_010, 18_744,
                                  13_089, 2_679, 1_495],
    # Tabel 5.1.1 (RDA 2025): padi 2024 (luas panen ha, produksi ton GKG)
    "Padi luas panen 2024 (ha)": [4_964.49, 919.55, 15_940.99, 7_690.02, 5_886.27, 2_189.29, 1_225.50,
                                  3_580.61, 8_169.71, 2_927.10, 5.09, 2_923.35],
    "Padi produksi 2024 (ton)": [23_355.66, 3_904.51, 57_345.37, 30_557.48, 25_987.43, 8_978.38, 5_365.22,
                                 13_847.16, 36_232.86, 9_574.63, 20.93, 6_886.08],
    # Tabel 13.2.5 (RDA 2025): PDRB per kapita ADHB 2024** (juta Rp)
    "PDRB per kapita 2024 (juta Rp)": [148.88, 129.13, 138.69, 187.22, 250.38, 130.11, 95.45, 296.91,
                                       152.22, 128.53, 166.86, 158.15],
})
KAB = pd.concat([KAB, RDA], axis=1)

# Seri waktu per kab/kota (urutan kolom = urutan KAB)
_NM = ["Kuantan Singingi", "Indragiri Hulu", "Indragiri Hilir", "Pelalawan", "Siak", "Kampar", "Rokan Hulu",
       "Bengkalis", "Rokan Hilir", "Kepulauan Meranti", "Pekanbaru", "Dumai"]
# IPM (metode UHH LF SP2020) — Tabel 4.6.5 RDA 2025
IPM_KAB = pd.DataFrame({
    2020: [72.12, 70.98, 68.43, 72.77, 74.72, 74.23, 70.95, 74.49, 70.42, 67.39, 82.67, 75.34],
    2021: [72.40, 71.25, 68.49, 73.28, 75.03, 74.41, 71.19, 74.60, 70.61, 67.59, 82.93, 75.67],
    2022: [72.78, 71.69, 69.12, 74.15, 75.53, 75.21, 71.70, 75.38, 71.35, 68.31, 83.38, 76.20],
    2023: [73.35, 72.28, 69.64, 74.69, 75.97, 75.59, 72.28, 75.96, 71.98, 68.96, 83.67, 76.45],
    2024: [74.00, 72.75, 70.07, 75.25, 76.52, 76.29, 73.07, 76.37, 72.46, 69.64, 84.26, 77.03],
    2025: [74.62, 73.48, 70.74, 75.80, 77.19, 76.97, 73.61, 77.02, 73.07, 70.20, 84.91, 77.58],
}, index=_NM)
# Persentase penduduk miskin Maret — Tabel 4.6.2 RDA 2020 (2018), 2021 (2019), 2022 (2020–21), 2024 (2022), 2025 (2023–24)
MISKIN_KAB = pd.DataFrame({
    2018: [9.92, 6.30, 7.05, 9.73, 5.44, 8.18, 10.95, 6.22, 7.06, 27.79, 2.85, 3.71],
    2019: [9.56, 6.06, 6.54, 9.62, 5.03, 7.71, 10.53, 6.27, 7.01, 26.93, 2.52, 3.56],
    2020: [8.91, 5.96, 5.93, 9.16, 5.09, 7.38, 10.31, 6.40, 6.72, 25.28, 2.62, 3.16],
    2021: [8.97, 6.18, 6.18, 9.63, 5.18, 7.82, 10.40, 6.64, 7.18, 25.68, 2.83, 3.42],
    2022: [8.24, 6.14, 5.98, 8.97, 5.07, 7.12, 9.95, 6.32, 6.73, 23.84, 3.06, 3.20],
    2023: [8.07, 6.06, 5.64, 8.15, 5.23, 7.04, 9.72, 6.31, 7.07, 22.98, 3.16, 3.21],
    2024: [7.89, 6.02, 5.66, 8.49, 5.08, 6.92, 9.62, 6.36, 7.01, 23.15, 3.15, 3.14],
}, index=_NM)
MISKIN_KAB_RIAU = {2018: 7.39, 2019: 7.08, 2020: 6.82, 2021: 7.12, 2022: 6.78, 2023: 6.68, 2024: 6.67}
# PDRB per kapita ADHB (juta Rp) — Tabel 13.2.5 RDA 2024 (2019) & RDA 2025 (2020–2024; 2023* sementara, 2024** sangat sementara)
PDRBKAP_KAB = pd.DataFrame({
    2019: [99.39, 96.00, 87.35, 100.47, 170.76, 90.43, 49.85, 250.07, 106.42, 98.38, 105.89, 119.45],
    2020: [100.87, 95.93, 99.28, 130.72, 168.91, 87.17, 64.53, 203.16, 106.89, 87.96, 117.66, 115.22],
    2021: [114.65, 106.18, 110.90, 145.72, 193.40, 101.40, 74.22, 244.87, 124.19, 101.51, 127.21, 124.69],
    2022: [131.36, 118.84, 124.22, 163.05, 227.50, 119.44, 85.14, 304.61, 146.80, 118.78, 143.75, 138.76],
    2023: [137.87, 122.20, 129.26, 172.62, 230.42, 121.39, 89.13, 288.31, 144.75, 120.91, 157.38, 149.08],
    2024: [148.88, 129.13, 138.69, 187.22, 250.38, 130.11, 95.45, 296.91, 152.22, 128.53, 166.86, 158.15],
}, index=_NM)
PDRBKAP_RIAU = {2019: 111.23, 2020: 114.17, 2021: 129.74, 2022: 151.26, 2023: 154.52, 2024: 165.35, 2025: 176.38}
# Persentase penduduk miskin Riau per semester — Tabel 4.6.1 RDA 2025 (2017–2024) & RDA 2021 (2013–2016)
MISKIN_PANJANG = pd.DataFrame({
    "Periode": ["Mar 2013", "Sep 2013", "Mar 2014", "Sep 2014", "Mar 2015", "Sep 2015", "Mar 2016", "Sep 2016",
                "Mar 2017", "Sep 2017", "Mar 2018", "Sep 2018", "Mar 2019", "Sep 2019", "Mar 2020", "Sep 2020",
                "Mar 2021", "Sep 2021", "Mar 2022", "Sep 2022", "Mar 2023", "Mar 2024", "Sep 2024"],
    "Kota": [6.15, 6.68, 6.90, 6.53, 6.79, 7.05, 6.40, 6.38, 6.79, 6.55, 6.35, 6.25, 6.28, 6.00, 6.12, 6.39,
             6.52, 6.72, 6.34, 6.49, 6.73, 6.76, 6.11],
    "Desa": [8.73, 9.55, 8.92, 8.93, 9.46, 9.95, 9.00, 8.51, 8.43, 7.99, 8.09, 7.86, 7.62, 7.51, 7.29, 7.47,
             7.51, 7.19, 7.08, 7.07, 6.65, 6.61, 6.52],
    "Riau": [7.72, 8.42, 8.12, 7.99, 8.42, 8.82, 7.98, 7.67, 7.78, 7.41, 7.39, 7.21, 7.08, 6.90, 6.82, 7.04,
             7.12, 7.00, 6.78, 6.84, 6.68, 6.67, 6.36],
})
# Periode publik. Seri lama tidak dipakai pada tampilan aktif.
AWAL = 2020
MISKIN_KAB = MISKIN_KAB.loc[:, AWAL:].copy()
MISKIN_KAB_RIAU = {t:v for t,v in MISKIN_KAB_RIAU.items() if t>=AWAL}
PDRBKAP_KAB = PDRBKAP_KAB.loc[:, AWAL:].copy()
PDRBKAP_RIAU = {t:v for t,v in PDRBKAP_RIAU.items() if t>=AWAL}
MISKIN_PANJANG = MISKIN_PANJANG[MISKIN_PANJANG.Periode.str[-4:].astype(int)>=AWAL].reset_index(drop=True)
# Profil Kemiskinan BPS Riau, Tabel 1. Satu sumber untuk grafik dan unduhan.
MISKIN_PANJANG = pd.concat([MISKIN_PANJANG, pd.DataFrame([
    ("Mar 2025",5.75,6.43,6.16), ("Sep 2025",5.61,6.76,6.30), ("Mar 2026",5.26,6.83,6.19)
],columns=["Periode","Kota","Desa","Riau"])],ignore_index=True)
KAB["UMK 2025 (Rp)"] = KAB.Daerah.map(dict(zip(_NM, [
    3692796.76,3703206,3508776.22,3616057.35,3691216.25,3634593.72,
    3579380.61,3933620,3548818.47,3508776.22,3675937.97,4118659])))
KAB["IPM 2025"] = KAB.Daerah.map(IPM_KAB[2025])
PROV["pdrb_kapita_2024"] = 165.35      # juta Rp, ADHB 2024** — Tabel 13.2.5 RDA 2025
PROV["pdrb_kapita_2023"] = 154.52

# Statistik Perkebunan Provinsi Riau 2024, bagian I, baris Rakyat.
# Tanda pisah di tabel sumber tidak dikonversi menjadi nol.
SAGU_RIAU = 286985
KAB["Sagu rakyat 2024 (ton)"] = KAB.Daerah.map({"Indragiri Hilir":14075, "Pelalawan":1138,
    "Siak":1411,"Bengkalis":3269,"Kepulauan Meranti":267092})
KAB["TPT Agu 2025 (%)"] = KAB.Daerah.map(dict(zip(_NM,[2.84,2.59,3.00,2.42,5.30,4.57,3.17,5.32,4.41,5.43,5.24,4.51])))
KAB["Nama lengkap"] = KAB.apply(
    lambda r: ("Kota " if r["Jenis"] == "Kota" else "Kabupaten ") + r["Daerah"], axis=1)
KAB["Kepadatan (jiwa/km²)"] = (KAB["Penduduk 2025"] / KAB["Luas (km²)"]).round(2)

# BPS menggunakan angka sebelum pembulatan dalam tabel kepadatan.
KAB.loc[KAB.Daerah=="Pekanbaru","Kepadatan (jiwa/km²)"]=1623.87
# ---- 2i-c. Seri tahunan untuk penggeser tahun 2020–2024 --------------------
TAHUN_GESER = [2020, 2021, 2022, 2023, 2024]
# Pertumbuhan ekonomi Riau setahun penuh (c-to-c, %) — BRS BPS Riau Pertumbuhan Ekonomi Tw IV tiap tahun
TUMBUH_TAHUNAN = {2020: -1.13, 2021: 3.36, 2022: 4.55, 2023: 4.21, 2024: 3.52}
# UMP Riau (Rp) — SK Gubernur Riau; UMP 2021 tidak naik dari 2020
UMP_TAHUNAN = {2020: 2_888_564, 2021: 2_888_564, 2022: 2_938_564, 2023: 3_191_663, 2024: 3_294_626}
# TPT Riau Agustus (%) — BRS Sakernas BPS Riau; Agustus 2020 bersumber dari BPS Tabel 3.1
TPT_TAHUNAN = {2020: 6.32, 2021: 4.42, 2022: 4.37, 2023: 4.23, 2024: 3.70}
IPM_RIAU_TAHUN = {int(t): v for t, v in zip(IPM_TREN["Tahun"], IPM_TREN["Riau"])}
MISKIN_MAR_RIAU = {int(p_[-4:]): v for p_, v in zip(MISKIN_PANJANG["Periode"], MISKIN_PANJANG["Riau"])
                   if p_.startswith("Mar")}
for _y in TAHUN_GESER:
    KAB[f"IPM {_y}"] = [IPM_KAB.loc[n, _y] if _y in IPM_KAB.columns else float("nan") for n in KAB["Daerah"]]
    KAB[f"Kemiskinan Mar {_y} (%)"] = [MISKIN_KAB.loc[n, _y] for n in KAB["Daerah"]]
    KAB[f"PDRB per kapita {_y} (juta Rp)"] = [PDRBKAP_KAB.loc[n, _y] for n in KAB["Daerah"]]

# Sumber per angka (tabel BPS dan edisinya) — muncul saat angka diarahkan kursor
_RDA25 = "BPS Riau, Provinsi Riau Dalam Angka 2025"
SB = {
    "sagu":"Dinas Perkebunan Riau · Statistik Perkebunan Provinsi Riau 2024, bagian I, produksi rakyat",
    "tpt25":"BPS · TPT menurut jenis kelamin dan kabupaten/kota 2025, kolom total",
    "pulau":"Rumah Data Riau · Jumlah Pulau di Provinsi Riau 2024, produsen BPS Riau",
    "adm":"LPPD Riau 2025, bagian D · Kepmendagri 300.2.2-2138 Tahun 2025",
    "ipm_kab": "BPS, IPM UHH LF SP2020 · Lampiran IPM 2023, Riau Dalam Angka 2025 tabel 4.6.5, tabel IPM BPS Riau 2025",
    "miskin_kab": "BPS Kota Pekanbaru, Kota Pekanbaru Dalam Angka 2025, Tabel 13.5 (Maret 2020–2024)",
    "miskin_kab25": "BPS Riau · Persentase Penduduk Miskin Menurut Kabupaten/Kota 2025",
    "pdrbkap_kab": "BPS Riau, Riau Dalam Angka 2024–2025, Tabel 13.2.5 (PDRB per kapita ADHB; 2024 angka sangat sementara)",
    "tumbuh_kab": f"{_RDA25}, Tabel 13.2.4 (pertumbuhan PDRB ADHK 2024, angka sangat sementara)",
    "tpt_kab": f"{_RDA25}, Tabel 3.2.16 (TPT dan TPAK Agustus 2024)",
    "umk": "Permenaker 18/2026, lampiran hlm. 8 · upah 2026 ke rupiah terdekat. Inhil dan Meranti memakai UMP.",
    "penduduk": "BPS Riau, Provinsi Riau Dalam Angka 2025, Tabel 3.1.1 · proyeksi dalam ribu jiwa × 1.000",
    "kepadatan": f"{_RDA25}, Tabel 3.1.1, kepadatan 2025",
    "luas": f"{_RDA25}, Tabel 1.1.1",
    "laju": f"{_RDA25}, Tabel 3.1.1",
    "sawit_kab": f"{_RDA25}, Tabel 5.3.2 (perkebunan rakyat 2024, data Dinas Perkebunan Riau)",
    "padi_kab": f"{_RDA25}, Tabel 5.1.1 (padi 2024)",
}
S_GABUNG = (f"{SB['ipm_kab']}; {SB['miskin_kab25']}; {SB['pdrbkap_kab']}; {SB['umk']}; {SB['penduduk']}")

KAB_CERITA = {
    "Kuantan Singingi": ("Tanah asal Pacu Jalur. Sungai Kuantan menjadi gelanggang lomba perahu "
                         "panjang setiap Agustus."),
    "Indragiri Hulu": ("Hulu Sungai Indragiri dengan Kota Rengat; sebagian kawasan Taman Nasional "
                       "Bukit Tiga Puluh berada di wilayah ini."),
    "Indragiri Hilir": ("Negeri pesisir dengan parit-parit pasang surut dan hamparan kebun kelapa "
                        "terluas di Riau."),
    "Pelalawan": ("Rumah Gelombang Bono di muara Sungai Kampar dan sebagian Taman Nasional "
                  "Tesso Nilo."),
    "Siak": ("Bekas pusat Kesultanan Siak Sri Inderapura, dengan Istana Asserayah Hasyimiah "
             "dan Danau Zamrud."),
    "Kampar": ("Negeri Candi Muara Takus dan budaya Ocu di sepanjang Sungai Kampar."),
    "Rokan Hulu": ("Dikenal dengan banyaknya rumah suluk (tempat tarekat), sehingga dijuluki "
                   "Negeri Seribu Suluk."),
    "Bengkalis": "Kabupaten dengan PDRB per kapita tertinggi di Riau pada 2024.",
    "Rokan Hilir": ("Bagansiapiapi di muara Sungai Rokan, terkenal dengan tradisi Bakar Tongkang."),
    "Kepulauan Meranti": ("Gugus pulau penghasil sagu; varietas Sagu Selatpanjang Meranti dilepas "
                          "sebagai varietas unggul nasional (2013)."),
    "Pekanbaru": ("Ibu kota provinsi dan kota dengan IPM tertinggi di Riau."),
    "Dumai": ("Kota pelabuhan dan kilang di pesisir timur; UMK tertinggi di Riau."),
}

# ---- 2j. Komoditas ----------------------------------------------------------
SAWIT_LUAS = pd.DataFrame({"Provinsi":['Riau', 'Kalimantan Tengah', 'Kalimantan Barat', 'Kalimantan Timur', 'Sumatera Utara'],"Luas (ha)":[3401607, 2171000, 2133412, 1490950, 1352225]})
SAWIT_LUAS_NASIONAL = 15928712
SAWIT_PROD = pd.DataFrame({"Provinsi":['Riau', 'Kalimantan Tengah', 'Kalimantan Barat', 'Sumatera Utara', 'Sumatera Selatan', 'Kalimantan Timur'],"Produksi (ton)":[9367600, 8473316, 5437403, 5057152, 3951370, 3944149]})
KOPRA = pd.DataFrame({"Provinsi":['Riau', 'Sulawesi Utara', 'Jawa Timur', 'Maluku Utara', 'Sulawesi Tengah'],"Produksi (ton)":[407736, 268558, 216600, 204271, 195051]})
KELAPA_PORSI = {
    "Porsi Riau dlm produksi kelapa dalam nasional (rata-rata 2021–2025)": 11.74,
    "Porsi Riau dlm produksi kelapa hibrida nasional (rata-rata 2021–2025)": 74.21,
    "Porsi Indragiri Hilir dlm kelapa dalam Riau (2023)": 78.63,
    "Porsi Indragiri Hilir dlm kelapa hibrida Riau (2023)": 91.62,
}
PADI = pd.DataFrame({
    "Tahun": ["2024 (ATAP)", "2025 (ATAP)"],
    "Luas panen (ribu ha)": [56.42, 59.50],
    "Produksi GKG (ribu ton)": [222.06, 232.07],
    "Beras (ribu ton)": [127.44, 133.19],
})
MIGAS = {
    "lifting_nasional": {2024:579660,2025:605860},
    "tumbuh_tambang": [("Tw I-2026", -2.41), ("Tw II-2026", -0.59), ("Tw III-2026", -0.26)],
    "harga_minyak_tw2_2026": 95.15,
    "penurunan_alamiah": "8–12% per tahun",
}


# ---- 2l. Batas wilayah 12 kab/kota (disederhanakan, untuk visualisasi) --------
# Sumber geometri: GeoJSON kab/kota Indonesia (repo eppofahmi/geojson-indonesia), disederhanakan
# (Douglas–Peucker, toleransi 0,007°) dan pulau sangat kecil dihapus. Bukan batas resmi.
_GEO_Z = (
    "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"
    "EO380UYvLfbp06f//g/Gqzy3"
)


@lru_cache(maxsize=None)
def muat_geo():
    """{nama daerah: [cincin [[lon, lat], ...], ...]} — cincin berlawanan jarum jam, tanpa titik penutup."""
    return json.loads(zlib.decompress(base64.b64decode("".join(_GEO_Z))).decode())


def _segitiga(ring):
    """Triangulasi ear-clipping sederhana untuk poligon tunggal (CCW). Mengembalikan indeks (i, j, k)."""
    n = len(ring)
    idx = list(range(n))
    tri = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def di_dalam(p, a, b, c):
        return cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0

    guard = 0
    while len(idx) > 3 and guard < 5 * n * n:
        guard += 1
        ketemu = False
        m = len(idx)
        for k in range(m):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]
            a, b, c = ring[i0], ring[i1], ring[i2]
            if cross(a, b, c) <= 1e-12:
                continue
            if any(di_dalam(ring[q], a, b, c) for q in idx if q not in (i0, i1, i2)):
                continue
            tri.append((i0, i1, i2))
            idx.pop(k)
            ketemu = True
            break
        if not ketemu:          # poligon tidak sempurna: tutup sisa dengan kipas
            for k in range(1, len(idx) - 1):
                tri.append((idx[0], idx[k], idx[k + 1]))
            idx = idx[:2]
            break
    if len(idx) == 3:
        tri.append(tuple(idx))
    return tri


@lru_cache(maxsize=None)
def segitiga_geo():
    return {nm: [_segitiga(r) for r in cincin] for nm, cincin in muat_geo().items()}


@lru_cache(maxsize=None)
def pusat_geo():
    """Titik label tiap daerah: pusat luasan (centroid) cincin terbesar, dengan sedikit geseran manual."""
    out = {}
    for nm, cincin in muat_geo().items():
        r = max(cincin, key=lambda c: abs(sum(c[i][0] * c[i - 1][1] - c[i - 1][0] * c[i][1] for i in range(len(c)))))
        A = cx = cy = 0.0
        for i in range(len(r)):
            x0, y0 = r[i - 1]
            x1, y1 = r[i]
            cr = x0 * y1 - x1 * y0
            A += cr
            cx += (x0 + x1) * cr
            cy += (y0 + y1) * cr
        out[nm] = [cx / (3 * A), cy / (3 * A)]
    geser = {"Pekanbaru": (0, 0.02), "Siak": (0.05, -0.05), "Bengkalis": (0.0, 0.08), "Pelalawan": (0.1, -0.1),
             "Kepulauan Meranti": (0.05, 0.02), "Indragiri Hilir": (-0.05, 0.0)}
    for nm, (dx, dy) in geser.items():
        if nm in out:
            out[nm] = [out[nm][0] + dx, out[nm][1] + dy]
    return out


def warna_skala(t, skala):
    """Interpolasi warna hex pada skala [[pos, '#rrggbb'], ...] untuk t di 0..1."""
    t = min(max(t, 0.0), 1.0)
    for (p0, c0), (p1, c1) in zip(skala, skala[1:]):
        if t <= p1:
            u = (t - p0) / (p1 - p0) if p1 > p0 else 0
            a = [int(c0[i:i + 2], 16) for i in (1, 3, 5)]
            b = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
            return "#" + "".join(f"{int(a[j] + (b[j] - a[j]) * u):02x}" for j in range(3))
    return skala[-1][1]


# ---- 2k. Sumber ---------------------------------------------------------------
# Daftar rujukan aktif dibentuk dari bukti.csv. Rujukan lama tersimpan di arsip.
NA_NOTES = [
    ("PDRB per kapita daerah", "Tabel 13.2.5 BPS 2025 memuat 2020–2024. Tahun 2024 sangat sementara. Tahun 2025 Kuantan Singingi tidak dipakai sendiri karena perbandingan memerlukan 12 wilayah."),
    ("Sakernas", "TPT total dan lapangan usaha sampai Agustus 2026. TPT menurut jenis kelamin, TPAK, usia kerja, jumlah bekerja, formal dan informal memakai Agustus 2025."),
    ("Perkebunan", "Luas sawit antarprovinsi 2023. Produksi minyak sawit dan kopra 2024 memakai angka sementara yang diterbitkan Kementan. Jangan menghitung produktivitas dari dua tahun berbeda."),
    ("Lifting", "LKPP 2025 memuat realisasi nasional tahun 2024 dan 2025. Angka khusus Blok Rokan dan porsinya dikeluarkan karena data lifting yang sebanding tidak terkonfirmasi."),
    ("Padi 2025", "Rilis BPS 2 Februari 2026 menggantikan angka sementara. Luas panen 59,50 ribu ha, produksi 232,07 ribu ton GKG dan 133,19 ribu ton beras."),
    ("Pertumbuhan Riau 2020", "Mengikuti angka seri yang diterbitkan kembali di Riau Dalam Angka 2025, pembuka Bab 13, yaitu −1,13%."),
    ("Upah Kampar 2026", "Lampiran Permenaker No. 18/2026 hlm. 8 mencatat Rp3.898.210,70 di kolom upah tahun 2026, ditampilkan sebagai Rp3.898.211."),
    ("Kepadatan Pekanbaru 2025", "Tabel 3.1.1 mencatat 1.623,87 jiwa/km². Menghitung ulang dari penduduk yang dibulatkan menghasilkan 1.623,86."),
    ("Penduduk dan luas", "Jumlah dari 12 baris berbeda dari angka provinsi sebesar 13 jiwa pada 2020, 20 jiwa pada 2025 dan 0,01 km². Angka daerah dibulatkan. Total Riau menggunakan angka provinsi."),
    ("Kemiskinan menurut tempat tinggal", "Persentase perkotaan dan perdesaan dilengkapi untuk Maret 2025, September 2025 dan Maret 2026 dari BPS Riau, Tabel 1. Grafik tahunan membandingkan bulan Maret."),
    ("Rentang", "Grafik dan unduhan aktif dimulai 2020. Nilai sebelum pemeriksaan tidak dipakai dalam versi ini."),
    ("IPM daerah", "Seri LF SP2020 lengkap untuk 12 wilayah pada 2020–2025. Nilai 2020 dan 2025 sudah dilengkapi dari BPS."),
    ("Data daerah 2026", "Belum terverifikasi satu set lengkap 12 wilayah untuk IPM, kemiskinan Maret dan PDRB per kapita. Nilai provinsi tidak disalin ke tiap daerah."),
    ("TPT Riau Agustus 2020", "6,32% menurut BPS, tabel TPT Agustus 2020 dan 2021. Cakupan Agustus dipakai secara konsisten."),
    ("IPM nasional", "BPS mencatat 72,81 pada 2020 dan 73,16 pada 2021. Seri ini memakai UHH LF SP2020."),
    ("Kemiskinan nasional", "BPS mencatat 8,57% pada September 2024 dan 8,25% pada September 2025. Grafik tahunan menggunakan bulan Maret."),
    ("PDRB per kapita Riau 2025", "BPS mencatat 176.384,66 ribu rupiah pada harga berlaku. Dashboard menampilkan Rp176,38 juta per orang."),
    ("TPAK Riau Agustus 2024", "66,33% untuk pembanding tingkat partisipasi angkatan kerja daerah."),
    ("Jumlah pulau 2024", "Tabel 1.1.1 Riau Dalam Angka 2025 menulis 40 untuk Indragiri Hulu tetapi total provinsi 144. Rumah Data Riau (produsen BPS) menulis 4. Versi ini memakai seri Rumah Data yang berjumlah 144."),
    ("Jarak ke Pekanbaru", "Tidak berlaku untuk Kota Pekanbaru sendiri. Dibiarkan kosong pada kolom jarak."),
    ("Julukan", "Julukan baku Indragiri Hulu dan Pelalawan belum terverifikasi. Tidak dipakai untuk analisis."),
    ("Produksi sawit 2024", "Enam provinsi memakai Tabel 4.1 Kementan 2025. Produksi minyak sawit Kalimantan Timur sebesar 3.944.149 ton (angka sementara). Cakupan seluruh perkebunan berbeda dari perkebunan rakyat."),
    ("Produksi sagu Meranti", "Tabel sagu Dinas Perkebunan memuat 267.092 ton di Meranti dari 286.985 ton perkebunan rakyat Riau. Tujuh tanda pisah dibiarkan kosong. Total seluruh jenis kebun 292.762 ton."),
    ("Kemiskinan September 2023", "BPS menandai periode ini dengan elipsis. Tidak disisipkan nilai rekaan."),
    ("Pertumbuhan setahun", "Pertumbuhan setahun penuh sampai 2025. Angka triwulanan 2026 dihitung terhadap triwulan yang sama setahun sebelumnya."),
    ("UMP Riau", "Tahun 2020 memakai tabel BPS nasional. Untuk 2021–2024 dipakai seri BPS Riau Dalam Angka 2025 tabel 14.6. Angka 2023 dan 2024 berbeda Rp1 dari versi lama. Tahun 2025 memakai nilai SK sampai sen."),
    ("Jumlah desa vs kelurahan 2024",
     "Gabungan 2024 dari BPS mencakup UPT menurut definisi statistik. Rincian 2025 dari LPPD memakai unit administratif. Contohnya Siak memiliki 136 pada tabel 2024 dan 131 pada rincian 2025."),
    ("Selisih angka padi 2024",
     "Tabel 5.1.1 mencatat 222.055,71 ton GKG, sedangkan infografis di buku yang sama menulis 225,84 ribu ton; "
     "dashboard memakai angka tabel."),
]




# ---- 2m. Geometri bantu: titik klik, batas tampilan --------------------------
def _di_dalam(x, y, rg):
    ada = False
    n = len(rg)
    for i_ in range(n):
        x1, y1 = rg[i_]
        x2, y2 = rg[(i_ + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-12) + x1:
            ada = not ada
    return ada


@lru_cache(maxsize=None)
def kisi_klik():
    """Titik-titik di dalam setiap wilayah, supaya seluruh bidang wilayah bisa diarahkan kursor dan diklik."""
    hasil = {}
    for nm, cincin in muat_geo().items():
        xs = [c[0] for rg in cincin for c in rg]
        ys = [c[1] for rg in cincin for c in rg]
        lebar = max(max(xs) - min(xs), max(ys) - min(ys))
        d = min(0.03, max(0.006, lebar / 30))
        px_, py_ = [], []
        y = min(ys) + d / 2
        while y < max(ys):
            x = min(xs) + d / 2
            while x < max(xs):
                if any(_di_dalam(x, y, rg) for rg in cincin):
                    px_.append(round(x, 4)); py_.append(round(y, 4))
                x += d
            y += d
        hasil[nm] = (px_, py_)
    return hasil


def batas_wilayah(nm, pad=0.35):
    xs = [c[0] for rg in muat_geo()[nm] for c in rg]
    ys = [c[1] for rg in muat_geo()[nm] for c in rg]
    w_, h_ = max(xs) - min(xs), max(ys) - min(ys)
    return (min(xs) - w_ * pad, max(xs) + w_ * pad, min(ys) - h_ * pad, max(ys) + h_ * pad)


# ---- 2n. Keterangan tambahan per daerah --------------------------------------
NAMA_WIL = list(KAB["Daerah"])
KODE_BPS = dict(zip(NAMA_WIL, ["1401", "1402", "1403", "1404", "1405", "1406", "1407", "1408", "1409", "1410",
                               "1471", "1473"]))
# Budaya dan ikon per daerah. Hanya hal yang sumbernya sudah dicek; tiap butir memuat sumbernya.
# (judul, isi singkat, nama sumber, alamat sumber)
_WIKI = "https://en.wikipedia.org/wiki/"
_RDA_KOM = f"{_RDA25}, Tabel 5.3.2"
BUDAYA = {
    "Kuantan Singingi": [
        ("Pacu Jalur", "Lomba perahu panjang di Batang Kuantan, Teluk Kuantan, biasanya akhir Agustus. Satu jalur "
         "panjangnya 25–40 m dengan 50–60 pendayung. Ditetapkan sebagai Warisan Budaya Takbenda Indonesia (2014).",
         "Wikipedia: Pacu Jalur", _WIKI + "Pacu_Jalur"),
    ],
    "Indragiri Hulu": [
        ("Suku Talang Mamak", "Masyarakat adat di sekitar Taman Nasional Bukit Tigapuluh, tersebar di enam kecamatan "
         "Indragiri Hulu. Hidup dari menyadap karet serta mengumpulkan madu, damar dan jernang.",
         "WWF Indonesia", "https://www.wwf.id/en/blog/talang-mamak-people-thirty-hills"),
    ],
    "Indragiri Hilir": [
        ("Negeri kelapa", "Produksi kelapa rakyat 2024 sebesar 312.019 ton, terbesar di Riau dan lebih dari "
         "80% produksi kelapa rakyat provinsi.", "BPS, " + _RDA_KOM, ""),
    ],
    "Pelalawan": [
        ("Gelombang Bono", "Ombak pasang (tidal bore) di Sungai Kampar, terlihat di Teluk Meranti dan sekitarnya. "
         "Tinggi 4–6 m, melaju hingga 40 km/jam sejauh sekitar 60 km ke hulu. Dipakai untuk selancar sungai.",
         "Wikipedia: Kampar River", _WIKI + "Kampar_River"),
    ],
    "Siak": [
        ("Istana Siak Sri Indrapura", "Dibangun 1889–1893 oleh Sultan Syarif Hasyim, sultan ke-11 Siak. Disebut juga "
         "Istana Asserayah Hasyimiah. Kini museum yang menyimpan alat musik Komet dan singgasana emas.",
         "Wikipedia: Siak Sri Indrapura Palace", _WIKI + "Siak_Sri_Indrapura_Palace"),
    ],
    "Kampar": [
        ("Candi Muara Takus", "Kompleks candi Buddha Mahayana dari sekitar abad ke-11–12 di Kecamatan XIII Koto Kampar. "
         "Candi Tua, bangunan utamanya, berdenah 32,80 × 21,80 m.",
         "Wikipedia: Muara Takus", _WIKI + "Muara_Takus"),
    ],
    "Rokan Hulu": [
        ("Istana Rokan", "Istana kayu Kerajaan Rokan, kediaman raja dan keluarganya. Umurnya sekitar dua abad dan kini "
         "dilindungi sebagai cagar budaya.", "Wikipedia: Rokan Hulu Palace", _WIKI + "Rokan_Hulu_Palace"),
    ],
    "Bengkalis": [
        ("Zapin Api", "Tari zapin Melayu yang memakai api, lahir di Pulau Rupat Utara, Bengkalis. "
         "Dihidupkan kembali di Bengkalis sejak 2013.", "Wikipedia: Zapin Api", _WIKI + "Zapin_Api"),
    ],
    "Rokan Hilir": [
        ("Bakar Tongkang", "Tradisi masyarakat Tionghoa Bagansiapiapi setiap hari ke-16 bulan ke-5 penanggalan Imlek. "
         "Bagansiapiapi dulu salah satu kota penghasil ikan terbesar di Indonesia.",
         "Wikipedia: Bagansiapiapi", _WIKI + "Bagansiapiapi"),
    ],
    "Kepulauan Meranti": [
        ("Festival Perang Air", "Perayaan Imlek di Selatpanjang: jalan utama kota menjadi arena permainan air, "
         "dengan pawai budaya dan pertunjukan. Tahun 2026 digelar 17–22 Februari.",
         "Indonesia.travel (Kemenpar)", "https://www.indonesia.travel/id-id/events/event-detail/festival-perang-air-2026/"),
    ],
    "Pekanbaru": [
        ("Kota terpadat di Riau", "Sekitar 1,04 juta penduduk tinggal di wilayah yang luasnya kurang dari 1% luas provinsi.",
         "BPS, proyeksi penduduk 2025", ""),
    ],
    "Dumai": [
        ("Pelabuhan minyak", "Pelabuhan Dumai beroperasi sejak 1958 dan menjadi jalur keluar minyak mentah dari "
         "ladang-ladang Riau, untuk kilang Pertamina dan kapal tanker.",
         "Chevron Indonesia (2018)",
         "https://indonesia.chevron.com/news/latest-news/2018/dumai-wharf-the-gate-of-indonesian-oil-distribution"),
    ],
}
# Ringkasan pendek untuk halaman daerah (dari BUDAYA, jadi selalu bersumber)
CIRI_KHAS = {k: [(j, i) for j, i, _s, _u in v] for k, v in BUDAYA.items()}

# ---- Tempat singgah video jelajah -------------------------------------------
# Hanya titik yang koordinatnya tercantum di sumbernya (Wikipedia, dibaca Desember 2026) atau ibu kota
# dari tabel KAB. Kolom: nama, bujur, lintang, keterangan, label angka, angka, sumber, alamat sumber.
def _pend(nm):
    v = int(KAB.set_index("Daerah").loc[nm, "Penduduk 2025"])
    return f"{v:,}".replace(",", ".") + " jiwa"


TEMPAT = {
    "Kuantan Singingi": [
        ("Teluk Kuantan", 101.5721, -0.5298,
         "Ibu kota kabupaten di tepi Batang Kuantan. Di sungai inilah Pacu Jalur digelar tiap Agustus.",
         "Penduduk kabupaten 2025", _pend("Kuantan Singingi"), "Wikipedia: Teluk Kuantan; BPS", _WIKI + "Teluk_Kuantan"),
    ],
    "Indragiri Hulu": [
        ("Rengat", 102.5469, -0.375,
         "Ibu kota kabupaten, dilalui Sungai Indragiri yang mengalir dari Sumatera Barat ke Selat Melaka.",
         "Panjang Sungai Indragiri", "500 km", "Wikipedia: Rengat; Indragiri River", _WIKI + "Rengat"),
        ("Taman Nasional Bukit Tigapuluh", 102.5, -1.0,
         "Hutan hujan dataran rendah di perbatasan Riau–Jambi, rumah harimau dan orangutan sumatera.",
         "Luas", "143.223 ha", "Wikipedia: Bukit Tigapuluh National Park", _WIKI + "Bukit_Tigapuluh_National_Park"),
    ],
    "Indragiri Hilir": [
        ("Tembilahan", 103.16, -0.32,
         "Ibu kota kabupaten di dataran pesisir, hanya 1–4 m di atas permukaan laut.",
         "Penduduk kabupaten 2025", _pend("Indragiri Hilir"), "Wikipedia: Tembilahan; BPS",
         "https://id.wikipedia.org/wiki/Tembilahan,_Indragiri_Hilir"),
    ],
    "Pelalawan": [
        ("Pangkalan Kerinci", 101.85, 0.40,
         "Ibu kota kabupaten. Pabrik pulp di sini beroperasi sejak 1995 dan pabrik kertas sejak 1998.",
         "Penduduk kabupaten 2025", _pend("Pelalawan"), "Wikipedia: Pangkalan Kerinci; BPS",
         _WIKI + "Pangkalan_Kerinci"),
        ("Taman Nasional Tesso Nilo", 101.6, -0.083,
         "Salah satu hutan dataran rendah tersisa terluas di Sumatera, habitat gajah dan harimau sumatera.",
         "Ditetapkan", "2004", "Wikipedia: Tesso Nilo National Park", _WIKI + "Tesso_Nilo_National_Park"),
        ("Muara Sungai Kampar", 103.145, 0.469,
         "Dari muara ini gelombang Bono naik ke hulu, terlihat di Teluk Meranti, dipakai untuk selancar sungai.",
         "Tinggi ombak Bono", "4–6 m", "Wikipedia: Kampar River", _WIKI + "Kampar_River"),
    ],
    "Siak": [
        ("Istana Siak Sri Indrapura", 102.049, 0.7948,
         "Istana Kesultanan Siak bergaya Moor di ibu kota kabupaten, kini museum.",
         "Dibangun", "1889–1893", "Wikipedia: Siak Sri Indrapura Palace", _WIKI + "Siak_Sri_Indrapura_Palace"),
    ],
    "Kampar": [
        ("Bangkinang", 101.0333, 0.35,
         "Ibu kota kabupaten, sekitar 60 km dari Pekanbaru.",
         "Penduduk kabupaten 2025", _pend("Kampar"), "Wikipedia: Bangkinang; BPS", _WIKI + "Bangkinang"),
        ("Candi Muara Takus", 100.6415, 0.3364,
         "Kompleks candi Buddha di Kecamatan XIII Koto Kampar, dikaitkan dengan masa Sriwijaya.",
         "Denah Candi Tua", "32,80 × 21,80 m", "Wikipedia: Muara Takus", _WIKI + "Muara_Takus"),
    ],
    "Rokan Hulu": [
        ("Pasir Pengaraian", 100.27, 0.86,
         "Ibu kota kabupaten, pusat pemerintahan dan ekonomi Rokan Hulu.",
         "Penduduk kabupaten 2025", _pend("Rokan Hulu"), "Wikipedia: Pasir Pengaraian; BPS",
         "https://id.wikipedia.org/wiki/Pasir_Pengaraian"),
    ],
    "Bengkalis": [
        ("Bengkalis", 102.10, 1.47,
         "Ibu kota kabupaten di bagian selatan Pulau Bengkalis, di tepi Selat Melaka.",
         "Penduduk kabupaten 2025", _pend("Bengkalis"), "Wikipedia: Bengkalis; BPS", _WIKI + "Bengkalis"),
        ("Pulau Rupat", 101.6, 1.9,
         "Pulau di seberang Dumai. Tari Zapin Api lahir di Rupat Utara.",
         "Luas pulau", "1.520,86 km²", "Wikipedia: Rupat; Zapin Api", _WIKI + "Rupat"),
    ],
    "Rokan Hilir": [
        ("Bagansiapiapi", 100.817, 2.167,
         "Ibu kota kabupaten dekat muara Sungai Rokan, tempat ritual Bakar Tongkang tiap tahun.",
         "Penduduk kabupaten 2025", _pend("Rokan Hilir"), "Wikipedia: Bagansiapiapi; BPS", _WIKI + "Bagansiapiapi"),
    ],
    "Kepulauan Meranti": [
        ("Selatpanjang", 102.71, 1.01,
         "Ibu kota kabupaten di Pulau Tebing Tinggi. Saat Imlek jalan utamanya jadi arena Festival Perang Air.",
         "Penduduk kabupaten 2025", _pend("Kepulauan Meranti"), "Wikipedia: Selatpanjang; BPS",
         _WIKI + "Selatpanjang"),
    ],
    "Pekanbaru": [
        ("Masjid Raya An-Nur", 101.4508, 0.5267,
         "Masjid raya Provinsi Riau, selesai dibangun 20 Oktober 1968.",
         "Daya tampung", "± 4.500 jamaah", "Wikipedia: An-Nur Great Mosque", _WIKI + "An-Nur_Great_Mosque"),
        ("Bandara Sultan Syarif Kasim II", 101.4444, 0.4594,
         "Gerbang udara Riau di selatan kota.",
         "Penumpang 2023", "2.752.561 orang", "Wikipedia: Sultan Syarif Kasim II International Airport",
         _WIKI + "Sultan_Syarif_Kasim_II_International_Airport"),
    ],
    "Dumai": [
        ("Pelabuhan Dumai", 101.45, 1.6667,
         "Pelabuhan utama Riau, berhadapan dengan Pulau Rupat. Jalur keluar minyak mentah sejak 1958.",
         "Penduduk kota 2025", _pend("Dumai"), "Wikipedia: Dumai; Chevron Indonesia (2018)", _WIKI + "Dumai"),
    ],
}


def tabel_tempat():
    """Titik singgah video jelajah, dengan koordinat dan sumbernya."""
    return pd.DataFrame([{"Kabupaten/Kota": nm, "Tempat": t[0], "Bujur": t[1], "Lintang": t[2], "Keterangan": t[3],
                          "Angka": f"{t[4]}: {t[5]}", "Sumber": t[6], "Alamat sumber": t[7]}
                         for nm, isi in TEMPAT.items() for t in isi])

# Nilai pembanding Provinsi Riau untuk indikator kab/kota (None = tidak tersedia dengan periode yang sama)
PROV_PEMBANDING = {
    "IPM 2025": 76.31, "IPM 2024": 75.67, "Kemiskinan 2024 (%)": 6.67, "Kemiskinan 2025 (%)": 6.16,
    "PDRB per kapita 2024 (juta Rp)": 165.35,
    "Pertumbuhan PDRB 2024 (%)": 3.52, "TPT Agu 2024 (%)": 3.70, "TPAK Agu 2024 (%)": 66.33,
    "UMK 2026 (Rp)": 3_780_496, "Kepadatan (jiwa/km²)": 75.73,
    "Penduduk 2025": 6_811_160, "Luas (km²)": 89_935.90,
}
PROV_PEMBANDING_KET = {
    "Kemiskinan 2025 (%)": "Riau Maret 2025", "UMK 2026 (Rp)": "UMP Riau 2026",
    "Kemiskinan 2024 (%)": "Riau Maret 2024",
}

# ---- 2o. Tabel gabungan untuk diunduh ------------------------------------------
# (kolom di KAB, nama kolom di file, satuan, periode, sumber)
KOLOM_GABUNGAN = [
    ("Jenis", "Jenis", "", "", "BPS"),
    ("Ibu kota", "Ibu kota", "", "", "BPS"),
    ("Julukan", "Julukan", "", "", "Julukan populer; n/a bila tidak ditemukan versi baku"),
    ("Luas (km²)", "Luas wilayah (km²)", "km²", "", SB["luas"]),
    ("Penduduk 2020", "Penduduk 2020 (jiwa)", "jiwa", "2020", f"{_RDA25}, Tabel 3.1.1 (Sensus Penduduk 2020)"),
    ("Penduduk 2025", "Penduduk 2025 (jiwa)", "jiwa", "2025", SB["penduduk"]),
    ("Laju penduduk 2020–2025 (%/th)", "Laju pertumbuhan penduduk 2020–2025 (%/tahun)", "%/tahun", "2020–2025",
     SB["laju"]),
    ("Kepadatan (jiwa/km²)", "Kepadatan penduduk 2025 (jiwa/km²)", "jiwa/km²", "2025", SB["kepadatan"]),
    ("Kecamatan", "Jumlah kecamatan", "", "2025", SB["adm"]),
    ("Kelurahan", "Jumlah kelurahan", "", "2025", SB["adm"]),
    ("Desa", "Jumlah desa", "", "2025", SB["adm"]),
    ("Desa+Kelurahan 2024", "Desa + kelurahan 2024", "", "2024", f"{_RDA25}, Tabel 2.1.2"),
    ("Pulau", "Jumlah pulau", "pulau", "2024", SB["pulau"]),
    ("Tinggi (mdpl)", "Tinggi wilayah (mdpl)", "m", "", f"{_RDA25}, Tabel 1.1.2"),
    ("Jarak ke Pekanbaru (km)", "Jarak ke Pekanbaru (km)", "km", "", f"{_RDA25}, Tabel 1.1.2"),
]
for _y in IPM_KAB.columns:
    KOLOM_GABUNGAN.append((f"IPM {_y}", f"IPM {_y}", "indeks", str(_y), SB["ipm_kab"]))
for _y in range(AWAL, 2025):
    KOLOM_GABUNGAN.append((("miskin", _y), f"Penduduk miskin Maret {_y} (%)", "%", f"Maret {_y}", SB["miskin_kab"]))
KOLOM_GABUNGAN.append(("Kemiskinan 2025 (%)", "Penduduk miskin 2025 (%)", "%", "2025", SB["miskin_kab25"]))
for _y in range(AWAL, 2025):
    KOLOM_GABUNGAN.append((("pdrbkap", _y), f"PDRB per kapita ADHB {_y} (juta Rp)", "juta Rp", str(_y),
                           SB["pdrbkap_kab"]))
KOLOM_GABUNGAN += [
    ("Pertumbuhan PDRB 2024 (%)", "Pertumbuhan PDRB ADHK 2024 (%)", "%", "2024", SB["tumbuh_kab"]),
    ("TPT Agu 2024 (%)", "Tingkat pengangguran terbuka Agustus 2024 (%)", "%", "Agustus 2024", SB["tpt_kab"]),
    ("TPT Agu 2025 (%)", "Tingkat pengangguran terbuka Agustus 2025 (%)", "%", "Agustus 2025", SB["tpt25"]),
    ("Sagu rakyat 2024 (ton)", "Sagu rakyat, produksi 2024 (ton)", "ton", "2024", SB["sagu"]),
    ("TPAK Agu 2024 (%)", "Tingkat partisipasi angkatan kerja Agustus 2024 (%)", "%", "Agustus 2024", SB["tpt_kab"]),
    ("UMK 2025 (Rp)", "UMK 2025 (Rp)", "Rp/bulan", "2025", "Disnakertrans Riau, Kpts. 3777/XII/2024"),
    ("UMK 2026 (Rp)", "UMK 2026 (Rp)", "Rp/bulan", "2026", SB["umk"]),

    ("Sawit luas 2024 (ha)", "Kelapa sawit rakyat, luas 2024 (ha)", "ha", "2024", f"{_RDA25}, Tabel 5.3.1"),
    ("Sawit produksi 2024 (ton)", "Kelapa sawit rakyat, produksi 2024 (ton)", "ton", "2024", SB["sawit_kab"]),
    ("Kelapa luas 2024 (ha)", "Kelapa rakyat, luas 2024 (ha)", "ha", "2024", f"{_RDA25}, Tabel 5.3.1"),
    ("Kelapa produksi 2024 (ton)", "Kelapa rakyat, produksi 2024 (ton)", "ton", "2024", SB["sawit_kab"]),
    ("Karet produksi 2024 (ton)", "Karet rakyat, produksi 2024 (ton)", "ton", "2024", SB["sawit_kab"]),
    ("Padi luas panen 2024 (ha)", "Padi, luas panen 2024 (ha)", "ha", "2024", SB["padi_kab"]),
    ("Padi produksi 2024 (ton)", "Padi, produksi 2024 (ton GKG)", "ton GKG", "2024", SB["padi_kab"]),
    ("Lat", "Lintang ibu kota (perkiraan)", "derajat", "", "Perkiraan koordinat, untuk visualisasi"),
    ("Lon", "Bujur ibu kota (perkiraan)", "derajat", "", "Perkiraan koordinat, untuk visualisasi"),
]


def tabel_kabupaten():
    """Satu baris per kabupaten/kota, satu kolom per indikator (nama kolom memuat tahun dan satuan)."""
    out = pd.DataFrame({"Kode wilayah BPS": [KODE_BPS[n] for n in KAB["Daerah"]],
                        "Kabupaten/Kota": KAB["Nama lengkap"]})
    for kol, nama, *_ in KOLOM_GABUNGAN:
        if isinstance(kol, tuple):
            jenis, th = kol
            src = MISKIN_KAB if jenis == "miskin" else PDRBKAP_KAB
            out[nama] = [src.loc[n, th] for n in KAB["Daerah"]]
        else:
            out[nama] = KAB[kol].values
    return out


def keterangan_kolom():
    baris = [("Kode wilayah BPS", "", "", "Kode wilayah BPS (provinsi 14)"),
             ("Kabupaten/Kota", "", "", "")]
    baris += [(nama, sat, per, sb) for _, nama, sat, per, sb in KOLOM_GABUNGAN]
    return pd.DataFrame(baris, columns=["Kolom", "Satuan", "Periode", "Sumber (tabel dan edisi)"])


def _pasang_status(out, daerah=False):
    bukti=pd.read_csv(Path(__file__).with_name("bukti.csv"),sep=";",dtype=str,keep_default_na=False)
    refs={(r.Indikator,r.Wilayah,r.Periode):r for r in bukti.itertuples()}
    sumber=[]
    status=[]
    for _,r in out.iterrows():
        if daerah:
            th=str(r.Tahun)
            nm=r["Kabupaten/Kota"].split(" ",1)[1]
            ind={"IPM":"IPM "+th,"Penduduk miskin Maret":"Penduduk miskin "+("" if th=="2025" else "Maret ")+th+" (%)",
                 "PDRB per kapita ADHB":f"PDRB per kapita ADHB {th} (juta Rp)"}[r.Indikator]
            key=ind,nm,("Maret "+th if "Maret" in ind else th)
        else:key=r.Indikator,r.Wilayah,str(r.Periode)
        ref=refs.get(key)
        if ref is None or not math.isclose(float(ref.Nilai),float(r.Nilai),rel_tol=1e-12):
            status.append("Perlu cek")
            sumber.append("Cocokkan kembali ke publikasi")
        else:
            status.append(ref.Status)
            sumber.append(ref.Sumber)
    out["Sumber" if daerah else "Sumber (tabel dan edisi)"]=sumber
    out["Status"]=status
    return out

def seri_kabupaten():
    """Format panjang: satu baris per daerah, indikator dan tahun."""
    baris = []
    for nama_ind, df, sat, sb in (("IPM", IPM_KAB, "indeks", SB["ipm_kab"]),
                                  ("Penduduk miskin Maret", MISKIN_KAB, "%", SB["miskin_kab"]),
                                  ("PDRB per kapita ADHB", PDRBKAP_KAB, "juta Rp", SB["pdrbkap_kab"])):
        for nm in df.index:
            for th in df.columns:
                baris.append((KODE_BPS[nm], KAB.loc[KAB["Daerah"] == nm, "Nama lengkap"].iloc[0], nama_ind, int(th),
                              df.loc[nm, th], sat, sb))
            # Gunakan nilai terakhir yang sama dengan pemutar waktu.
            tambahan = {"Penduduk miskin Maret": ("Kemiskinan 2025 (%)","miskin_kab25")}
            if nama_ind in tambahan and 2025 not in df.columns:
                col, sumber = tambahan[nama_ind]
                data = KAB.loc[KAB["Daerah"] == nm].iloc[0]
                baris.append((KODE_BPS[nm],data["Nama lengkap"],nama_ind,2025,data[col],sat,SB[sumber]))
    return _pasang_status(pd.DataFrame(baris, columns=["Kode wilayah BPS", "Kabupaten/Kota", "Indikator", "Tahun", "Nilai",
                                        "Satuan", "Sumber"]), daerah=True)


_S_IPM = "BPS, Berita Resmi Statistik IPM (seri metode baru); IPM Riau 2025–2026 dari rilis BPS Riau"
_S_TW = "BPS Riau, Berita Resmi Statistik PDRB triwulanan"
_S_INF = "BPS Riau, Berita Resmi Statistik inflasi (dikutip BI dan ANTARA Riau)"
_S_MSK = "BPS, Berita Resmi Statistik Profil Kemiskinan"
_S_SAK = "BPS Riau, Berita Resmi Statistik Keadaan Ketenagakerjaan (Sakernas Agustus)"


def seri_provinsi():
    """Indikator tingkat provinsi (dan nasional sebagai pembanding) dalam format panjang."""
    b = []

    def add(kel, ind, wil, per, nilai, sat, sb):
        if nilai is None or (isinstance(nilai, float) and math.isnan(nilai)):
            return
        b.append((kel, ind, wil, str(per), nilai, sat, sb))

    add("Wilayah", "Luas wilayah", "Riau", "", PROV["luas_km2"], "km²", SB["luas"])
    for th, k in ((2020, "penduduk_2020"), (2025, "penduduk_2025")):
        add("Penduduk", "Jumlah penduduk", "Riau", th, PROV[k], "jiwa",
            "BPS, Sensus Penduduk" if th < 2025 else SB["penduduk"])
    add("Penduduk", "Kepadatan penduduk", "Riau", 2025, PROV["kepadatan_2025"], "jiwa/km²", "BPS")
    for _, r in GROWTH.iterrows():
        add("Ekonomi", "Pertumbuhan ekonomi (y-on-y)", "Riau", r["Triwulan"], r["Riau"], "%", _S_TW)
        add("Ekonomi", "Pertumbuhan ekonomi (y-on-y)", "Nasional", r["Triwulan"], r["Nasional"], "%", "BPS")
    for th, v in TUMBUH_TAHUNAN.items():
        add("Ekonomi", "Pertumbuhan ekonomi setahun (c-to-c)", "Riau", th, v, "%",
            f"BPS Riau, Provinsi Riau Dalam Angka 2025, Bab 13, seri {th}")
    add("Ekonomi", "Pertumbuhan ekonomi setahun (c-to-c)", "Riau", 2025, PROV["growth_2025"], "%", _S_TW)
    add("Ekonomi", "PDRB ADHB", "Riau", "Tw III-2026", PROV["pdrb_adhb_tw3_2026"], "triliun Rp", _S_TW)
    add("Ekonomi", "PDRB ADHK", "Riau", "Tw III-2026", PROV["pdrb_adhk_tw3_2026"], "triliun Rp", _S_TW)
    add("Ekonomi", "Porsi terhadap PDB nasional", "Riau", "Tw III-2026", PROV["porsi_pdb_nasional"], "%", _S_TW)
    for th, v in PDRBKAP_RIAU.items():
        add("Ekonomi", "PDRB per kapita ADHB", "Riau", th, v, "juta Rp", "BPS, PDRB per kapita ADHB menurut provinsi 2025" if th==2025 else SB["pdrbkap_kab"])
    for _, r in STRUKTUR_PDRB.iterrows():
        add("Ekonomi", f"Struktur PDRB lapangan usaha: {r['Lapangan usaha']}", "Riau", "Tw III-2026", r["Porsi"], "%",
            _S_TW + " (lapangan usaha)")
    for _, r in PENGELUARAN_PDRB.iterrows():
        add("Ekonomi", f"Struktur PDRB pengeluaran: {r['Komponen']}", "Riau", "Tw III-2026", r["Porsi"], "%",
            _S_TW + " (pengeluaran)")
    for _, r in INFLASI.iterrows():
        add("Harga", "Inflasi (y-on-y)", "Riau", r["Periode"], r["Riau"], "%", _S_INF)
    add("Harga", "Inflasi (y-on-y)", "Nasional", "Nov 2026", PROV["inflasi_nas_nov_2026"], "%", "BPS")
    for _, r in IPM_TREN.iterrows():
        add("Pembangunan manusia", "IPM", "Riau", int(r["Tahun"]), r["Riau"], "indeks", _S_IPM)
        add("Pembangunan manusia", "IPM", "Nasional", int(r["Tahun"]), r["Nasional"], "indeks", _S_IPM)
    for _, r in MISKIN_PANJANG.iterrows():
        for kol, wil in (("Riau", "Riau"), ("Kota", "Riau perkotaan"), ("Desa", "Riau perdesaan")):
            add("Kemiskinan", "Persentase penduduk miskin", wil, r["Periode"], r[kol], "%",
                f"{_RDA25}, Tabel 4.6.1" if int(r["Periode"][-4:])<=2024 else "BPS Riau, Profil Kemiskinan Maret 2026, Tabel 1")
    for _, r in MISKIN_TREN.iterrows():
        add("Kemiskinan", "Persentase penduduk miskin", "Nasional", r["Periode"], r["Nasional"], "%", _S_MSK)
    add("Kemiskinan", "Jumlah penduduk miskin", "Riau", "Mar 2026", PROV["miskin_jiwa_mar_2026"], "jiwa", _S_MSK)
    for th, v in TPT_TAHUNAN.items():
        add("Ketenagakerjaan", "Tingkat pengangguran terbuka", "Riau", f"Agu {th}", v, "%", _S_SAK)
    for _, r in TPT_TREN.iterrows():
        if r["Tahun"] not in [f"Agu {t}" for t in TPT_TAHUNAN]:
            add("Ketenagakerjaan", "Tingkat pengangguran terbuka", "Riau", r["Tahun"], r["TPT"], "%", _S_SAK)
    for _, r in TPT_GENDER.iterrows():
        add("Ketenagakerjaan", f"Tingkat pengangguran terbuka, {r['Jenis kelamin'].lower()}", "Riau", r["Periode"],
            r["TPT"], "%", _S_SAK)
    add("Ketenagakerjaan", "Tingkat partisipasi angkatan kerja", "Riau", "Agu 2024", 66.33, "%", "BRIDA Riau · Sakernas Agustus 2024")
    add("Ketenagakerjaan", "Tingkat partisipasi angkatan kerja", "Riau", "Agu 2025", TENAGA_KERJA["TPAK Agu 2025 (%)"],
        "%", _S_SAK)
    for k in ("Penduduk usia kerja","Bekerja","Angkatan kerja","Pengangguran"):
        add("Ketenagakerjaan",k,"Riau","Agu 2025" if k in ("Penduduk usia kerja","Bekerja") else "Agu 2026",TENAGA_KERJA[k],"jiwa",_S_SAK)
    for k in ("Formal","Informal"):
        add("Ketenagakerjaan","Pekerja "+k.lower(),"Riau","Agu 2025",TENAGA_KERJA[k+" (%)"],"%",_S_SAK)
    for _, r in LAPANGAN_KERJA.iterrows():
        add("Ketenagakerjaan", f"Penduduk bekerja menurut lapangan usaha: {r['Sektor']}", "Riau", "Agu 2026",
            r["Persen"], "%", _S_SAK)
    for th, v in UMP_TAHUNAN.items():
        add("Upah", "Upah minimum provinsi", "Riau", th, v, "Rp/bulan",
            "BPS, Upah Minimum Regional/Provinsi 2020" if th==2020 else "BPS Riau, Provinsi Riau Dalam Angka 2025, Tabel 14.6")
    for _, r in UMP.iterrows():
        add("Upah", "Upah minimum provinsi", "Riau", int(r["Tahun"]), r["UMP"], "Rp/bulan", "SK Gubernur Riau")
    for _, r in PADI.iterrows():
        add("Pertanian", "Padi, luas panen", "Riau", r["Tahun"], r["Luas panen (ribu ha)"], "ribu ha",
            "BPS Riau, Berita Resmi Statistik luas panen dan produksi padi")
        add("Pertanian", "Padi, produksi", "Riau", r["Tahun"], r["Produksi GKG (ribu ton)"], "ribu ton GKG",
            "BPS Riau, Berita Resmi Statistik luas panen dan produksi padi")
        add("Pertanian", "Beras, produksi", "Riau", r["Tahun"], r["Beras (ribu ton)"], "ribu ton",
            "BPS Riau, Berita Resmi Statistik luas panen dan produksi padi")
    add("Perkebunan","Produksi sagu rakyat","Riau",2024,SAGU_RIAU,"ton",SB["sagu"])
    for _,r in SAWIT_LUAS.iterrows():
        add("Perkebunan","Luas kebun kelapa sawit",r.Provinsi,2023,r["Luas (ha)"],"ha","BPS")
    add("Perkebunan","Luas kebun kelapa sawit","Nasional",2023,SAWIT_LUAS_NASIONAL,"ha","BPS")
    for ind,table in [("Produksi minyak sawit (CPO)",SAWIT_PROD),("Produksi kelapa (kopra)",KOPRA)]:
        for _,r in table.iterrows():
            add("Perkebunan",ind,r.Provinsi,2024,r["Produksi (ton)"],"ton","Kementan")
    for th,v in MIGAS["lifting_nasional"].items():
        add("Migas","Lifting minyak nasional","Nasional",th,v,"barel/hari","LKPP 2025")
    for per, v in MIGAS["tumbuh_tambang"]:
        add("Migas", "Pertumbuhan sektor pertambangan dan penggalian (y-on-y)", "Riau", per, v, "%", _S_TW)
    return _pasang_status(pd.DataFrame(b, columns=["Kelompok", "Indikator", "Wilayah", "Periode", "Nilai", "Satuan",
                                    "Sumber (tabel dan edisi)"]))


def catatan_na():
    return pd.DataFrame(NA_NOTES, columns=["Data", "Catatan"])


def audit_angka():
    """Jejak pemeriksaan beku. Bila data berubah, jangan wariskan status lama."""
    bukti=pd.read_csv(Path(__file__).with_name("bukti.csv"),sep=";",dtype=str,keep_default_na=False)
    daerah=tabel_kabupaten()
    prov=seri_provinsi()
    nilai={(str(a),str(b),str(c)):v for a,b,c,v in zip(prov.Indikator,prov.Wilayah,prov.Periode,prov.Nilai)}
    fokus={x:i for i,x in enumerate(KAB.Daerah)}
    for idx,r in bukti.iterrows():
        if r.Kelompok=="Daerah":
            v=daerah.loc[fokus[r.Wilayah],r.Indikator]
        elif r.Kelompok=="Komponen IPM":
            v=IPM_KOMPONEN_2026[r.Indikator]
        elif r.Indikator in KELAPA_PORSI:
            v=KELAPA_PORSI[r.Indikator]
        elif r.Indikator=="Pertumbuhan ekonomi q-to-q":
            v=PROV["growth_qtq_tw3_2026"]
        elif r.Indikator=="Pertumbuhan ekonomi kumulatif":
            v=PROV["growth_ctc_tw3_2026"]
        else:v=nilai.get((r.Indikator,r.Wilayah,r.Periode))
        v="" if pd.isna(v) or str(v)=="n/a" else str(v)
        if v!=r.Nilai:
            try:sama=math.isclose(float(v),float(r.Nilai),rel_tol=1e-12)
            except ValueError:sama=False
            if not sama:
                bukti.loc[idx,["Status","Catatan"]]=["Perlu cek","Nilai berubah sejak pemeriksaan. Cocokkan kembali ke publikasi."]
        try:
            val=float(v)
            tulisan=fmt(val,0 if val.is_integer() else 2)
        except ValueError:tulisan=v
        bukti.at[idx,"Nilai"]=v if r.Indikator=="Kode wilayah BPS" else tulisan
    return bukti

def daftar_sumber():
    z=audit_angka()
    z=z[z.Tautan!=""][["Sumber","Tautan"]].drop_duplicates().sort_values("Sumber").reset_index(drop=True)
    z.insert(0,"No",range(1,len(z)+1))
    return z

SUMBER=list(daftar_sumber()[["Sumber","Tautan"]].itertuples(index=False,name=None))

def tabel_budaya():
    """Isi bab Budaya di mode Jelajah, satu baris per butir, lengkap dengan sumbernya."""
    return pd.DataFrame([dict(**{"Kabupaten/Kota": nm, "Judul": j, "Keterangan": i, "Sumber": s, "Alamat sumber": u})
                         for nm, isi in BUDAYA.items() for j, i, s, u in isi])


LEMBAR = [("Kabupaten_Kota", tabel_kabupaten), ("Keterangan_Kolom", keterangan_kolom),
          ("Seri_Kabupaten_Kota", seri_kabupaten), ("Provinsi", seri_provinsi), ("Catatan_na", catatan_na),
          ("Daftar_Sumber", daftar_sumber), ("Budaya_dan_Sumber", tabel_budaya),
          ("Tempat_Video", tabel_tempat), ("Audit_angka",audit_angka)]


def xlsx_bytes():
    """Satu file Excel berisi semua lembar data. Mengembalikan None bila openpyxl tidak terpasang."""
    try:
        import openpyxl  # noqa: F401
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        return None
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for nama, fn in LEMBAR:
            df = fn()
            df.to_excel(xw, sheet_name=nama, index=False)
            ws = xw.sheets[nama]
            ws.auto_filter.ref=ws.dimensions
            ws.freeze_panes = "C2" if nama == "Kabupaten_Kota" else "A2"
            for c in ws[1]:
                c.font = Font(bold=True,color="FFFFFF")
                c.fill = PatternFill("solid", fgColor="123C57")
                c.alignment = Alignment(wrap_text=True, vertical="top")
            ws.row_dimensions[1].height = 48 if nama == "Kabupaten_Kota" else 20
            for j, kol in enumerate(df.columns, 1):
                isi = [len(str(v)) for v in df[kol].head(200)] + [min(len(str(kol)), 28)]
                angka = pd.api.types.is_numeric_dtype(df[kol])
                lebar = min(max(isi) + 2, 18 if angka else 60)
                ws.column_dimensions[get_column_letter(j)].width = max(lebar, 10)
                if kol=="Tautan":
                    for cells in ws.iter_rows(min_row=2,min_col=j,max_col=j):
                        cell=cells[0]
                        if cell.value and cell.value.startswith("https://"):
                            cell.hyperlink=cell.value
                            cell.style="Hyperlink"
                if angka:
                    fmt_ = "#,##0" if all(float(v).is_integer() for v in df[kol].dropna()) else "#,##0.00"
                    for sel in ws.iter_rows(min_row=2, min_col=j, max_col=j):
                        sel[0].number_format = fmt_
    return buf.getvalue()


def csv_bytes(df):
    """CSV dengan pemisah titik koma dan koma desimal, supaya rapi di Excel berbahasa Indonesia."""
    return df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")


def tulis_semua(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    x = xlsx_bytes()
    if x:
        (folder / "data_riau_gabungan.xlsx").write_bytes(x)
    for nama, fn in LEMBAR:
        (folder / f"{nama.lower()}.csv").write_bytes(csv_bytes(fn()))
    return sorted(p.name for p in folder.iterdir())


if __name__ == "__main__":
    print("\n".join(tulis_semua(Path(__file__).resolve().parent / "data")))

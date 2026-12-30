"""Mode Jelajah Riau: peta 3D yang terbang antar daerah, bab-bab per daerah, daerah kembaran
dan video jelajah yang singgah di tempat-tempat nyata. Semua angka berasal dari data_riau.py (BPS dan sumber yang dicantumkan);
isi budaya hanya dari BUDAYA, yang tiap butirnya memuat sumber."""
import json
import math
import shutil
from pathlib import Path

from data_riau import (BUDAYA, IPM_KAB, KAB, KAB_CERITA, MISKIN_KAB, NAMA_WIL, PDRBKAP_KAB, PROV_PEMBANDING, TEMPAT,
                       muat_geo, pusat_geo, segitiga_geo)

FOLDER = Path(__file__).resolve().parent
STATIC = FOLDER / "static"
FILE_PLOTLY = "plotly-min.js.json"   # berekstensi .json supaya disajikan aman oleh semua versi Streamlit

# Batas peta 3D (sama dengan peta 3D di dashboard)
# RZ dinaikkan dari 1,15 ke 1,4 (aspek z ikut, jadi tinggi tampak sama) supaya penanda tempat di atas
# daerah tertinggi (Pekanbaru, Kampar) tidak terpotong.
RX, RY, RZ = (99.95, 103.95), (-1.2, 2.55), (0.0, 1.4)
ASPEK = dict(x=1.0, y=0.94, z=round(0.2 * 1.4 / 1.15, 4))
URUT_TUR = ["Rokan Hulu", "Rokan Hilir", "Dumai", "Bengkalis", "Kepulauan Meranti", "Siak", "Pekanbaru", "Kampar",
            "Kuantan Singingi", "Indragiri Hulu", "Pelalawan", "Indragiri Hilir"]


def siapkan_static():
    """Salin plotly.min.js dari paket plotly ke folder static/ bila belum ada. Tidak wajib berhasil:
    komponen punya cadangan dari CDN."""
    tujuan = STATIC / FILE_PLOTLY
    if tujuan.exists() and tujuan.stat().st_size > 1_000_000:
        return True
    try:
        import plotly
        asal = Path(plotly.__file__).resolve().parent / "package_data" / "plotly.min.js"
        STATIC.mkdir(exist_ok=True)
        shutil.copyfile(asal, tujuan)
        return True
    except Exception:
        return False


def _f(x, des=0):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    s = f"{x:,.{des}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


K = KAB.set_index("Daerah")

# ---- temuan satu baris per daerah ------------------------------------------------
# (label, kolom, des, satuan, kata tertinggi, kata terendah, periode, boleh-terendah)
_TEMU = [
    ("Produksi kelapa rakyat", "Kelapa produksi 2024 (ton)", 0, " ton", "terbesar", "terkecil", "2024", False),
    ("Penduduk miskin", "Kemiskinan 2025 (%)", 2, "%", "tertinggi", "terendah", "Maret 2025", True),
    ("IPM", "IPM 2024", 2, "", "tertinggi", "terendah", "2024", True),
    ("PDRB per kapita", "PDRB per kapita 2024 (juta Rp)", 1, " juta Rp", "tertinggi", "terendah", "2024", True),
    ("Kepadatan penduduk", "Kepadatan (jiwa/km²)", 0, " jiwa/km²", "tertinggi", "terendah", "2025", False),
    ("Wilayah", "Luas (km²)", 0, " km²", "terluas", "tersempit", "", False),
    ("Produksi sawit rakyat", "Sawit produksi 2024 (ton)", 0, " ton", "terbesar", "terkecil", "2024", False),
    ("Produksi padi", "Padi produksi 2024 (ton)", 0, " ton", "terbesar", "terkecil", "2024", False),
    ("Produksi karet rakyat", "Karet produksi 2024 (ton)", 0, " ton", "terbesar", "terkecil", "2024", False),
    ("Pengangguran terbuka", "TPT Agu 2024 (%)", 2, "%", "tertinggi", "terendah", "Agustus 2024", True),
    ("Pertumbuhan ekonomi", "Pertumbuhan PDRB 2024 (%)", 2, "%", "tertinggi", "terendah", "2024", True),
    ("Laju pertumbuhan penduduk", "Laju penduduk 2020–2025 (%/th)", 2, "% per tahun", "tertinggi", "terendah",
     "2020–2025", True),
    ("Partisipasi angkatan kerja", "TPAK Agu 2024 (%)", 2, "%", "tertinggi", "terendah", "Agustus 2024", True),
]


def temuan(nm):
    pakai = set()
    hasil = []
    for ujung in ("atas", "bawah"):
        for lbl, kol, des, sat, hi, lo, per, boleh_lo in _TEMU:
            s = K[kol].dropna()
            if nm not in s.index or kol in pakai:
                continue
            v = s[nm]
            if ujung == "atas" and v == s.max():
                kata = hi
            elif ujung == "bawah" and boleh_lo and v == s.min():
                kata = lo
            else:
                continue
            pakai.add(kol)
            sama = [n for n in s.index if n != nm and s[n] == v]
            ekor = f", sama dengan {' dan '.join(sama)}" if sama else ""
            hasil.append(dict(teks=f"{lbl} {kata} di Riau{ekor}", nilai=f"{_f(v, des)}{sat}", per=per))
    if not hasil:   # cadangan: indikator dengan urutan teratas
        calon = []
        for lbl, kol, des, sat, hi, lo, per, _b in _TEMU:
            s = K[kol].dropna()
            rk = int(s.rank(ascending=False, method="min")[nm])
            calon.append((rk, lbl, kol, des, sat, hi, per))
        rk, lbl, kol, des, sat, hi, per = min(calon, key=lambda c: c[0])
        hasil.append(dict(teks=f"{lbl} {hi} ke-{rk} di Riau", nilai=f"{_f(K.loc[nm, kol], des)}{sat}", per=per))
    return hasil


# ---- daerah kembaran ---------------------------------------------------------------
# (label, kolom, des, satuan, ubah log)
_KEMBAR = [
    ("IPM", "IPM 2024", 2, "", False),
    ("Penduduk miskin", "Kemiskinan 2025 (%)", 2, "%", False),
    ("PDRB per kapita", "PDRB per kapita 2024 (juta Rp)", 1, " juta Rp", True),
    ("Pengangguran terbuka", "TPT Agu 2024 (%)", 2, "%", False),
    ("Partisipasi angkatan kerja", "TPAK Agu 2024 (%)", 2, "%", False),
    ("Pertumbuhan ekonomi", "Pertumbuhan PDRB 2024 (%)", 2, "%", False),
    ("Kepadatan penduduk", "Kepadatan (jiwa/km²)", 0, " jiwa/km²", True),
    ("Laju pertumbuhan penduduk", "Laju penduduk 2020–2025 (%/th)", 2, "%/th", False),
]


def _z():
    out = {}
    for lbl, kol, des, sat, lg in _KEMBAR:
        s = K[kol].astype(float)
        if lg:
            s = s.apply(math.log)
        sd = s.std(ddof=0) or 1.0
        out[kol] = (s - s.mean()) / sd
    return out


_ZS = _z()


def kembaran(nm):
    """Daerah lain dengan jarak terdekat pada indikator yang sudah dibakukan (z-score)."""
    jarak = {}
    for lain in NAMA_WIL:
        if lain == nm:
            continue
        jarak[lain] = math.sqrt(sum((_ZS[kol][nm] - _ZS[kol][lain]) ** 2 for _l, kol, *_r in _KEMBAR))
    kb = min(jarak, key=jarak.get)
    beda = sorted(_KEMBAR, key=lambda t: -abs(_ZS[t[1]][nm] - _ZS[t[1]][kb]))
    mirip = sorted(_KEMBAR, key=lambda t: abs(_ZS[t[1]][nm] - _ZS[t[1]][kb]))

    def isi(t):
        lbl, kol, des, sat, _lg = t
        return dict(label=lbl, a=f"{_f(K.loc[nm, kol], des)}{sat}", b=f"{_f(K.loc[kb, kol], des)}{sat}")
    return dict(nama=kb, beda=isi(beda[0]), mirip=[isi(t) for t in mirip[:2]], n=len(_KEMBAR))


# ---- isi per daerah ----------------------------------------------------------------
_DATA_IND = [
    # (label, kolom, des, satuan, arah, periode)
    ("IPM", "IPM 2024", 2, "", "higher", "2024"),
    ("Penduduk miskin", "Kemiskinan 2025 (%)", 2, "%", "lower", "Maret 2025"),
    ("PDRB per kapita", "PDRB per kapita 2024 (juta Rp)", 1, " juta Rp", "higher", "2024"),
    ("Pengangguran terbuka", "TPT Agu 2024 (%)", 2, "%", "lower", "Agustus 2024"),
    ("Pertumbuhan ekonomi", "Pertumbuhan PDRB 2024 (%)", 2, "%", "higher", "2024"),
    ("UMK", "UMK 2026 (Rp)", 0, "", "higher", "2026"),
]
_KOMODITAS = [("Sawit", "Sawit produksi 2024 (ton)"), ("Kelapa", "Kelapa produksi 2024 (ton)"),
              ("Karet", "Karet produksi 2024 (ton)"), ("Padi", "Padi produksi 2024 (ton)")]


def _seri(df, nm, des, tambahan=None):
    th = [int(c) for c in df.columns]
    vals = [None if (v != v) else round(float(v), des) for v in df.loc[nm]]
    if tambahan:
        th.append(tambahan[0])
        vals.append(round(float(tambahan[1]), des))
    pasangan = [(t, v) for t, v in zip(th, vals) if v is not None]
    th, v = [p[0] for p in pasangan], [p[1] for p in pasangan]
    return dict(th=th, v=v, pth=[], pv=[])



# Butir budaya yang sudah tercakup oleh tempat singgah video (tidak dibuat adegan sendiri)
DI_TEMPAT = {"Pacu Jalur", "Gelombang Bono", "Istana Siak Sri Indrapura", "Candi Muara Takus", "Zapin Api",
             "Bakar Tongkang", "Festival Perang Air", "Pelabuhan minyak"}


def _di_dalam(lon, lat, cincin):
    c = False
    for ring in cincin:
        for i in range(len(ring)):
            (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % len(ring)]
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                c = not c
    return c


def isi_daerah(nm):
    r = K.loc[nm]
    ind = []
    for lbl, kol, des, sat, arah, per in _DATA_IND:
        s = K[kol]
        rk = int(s.rank(ascending=(arah == "lower"), method="min")[nm])
        riau = PROV_PEMBANDING.get(kol)
        nilai = ("Rp " + _f(r[kol], 0)) if kol.startswith("UMK") else f"{_f(r[kol], des)}{sat}"
        nriau = None if riau is None else (("Rp " + _f(riau, 0)) if kol.startswith("UMK") else f"{_f(riau, des)}{sat}")
        ind.append(dict(label=lbl, per=per, nilai=nilai, rk=rk, riau=nriau, v=float(r[kol]), des=des,
                        sat=sat, pre="Rp " if kol.startswith("UMK") else ""))
    kom = []
    for lbl, kol in _KOMODITAS:
        tot = K[kol].sum()
        kom.append(dict(label=lbl, nilai=_f(r[kol], 0) + " ton", porsi=round(float(r[kol] / tot * 100), 1),
                        rk=int(K[kol].rank(ascending=False, method="min")[nm])))
    kom.sort(key=lambda d: -d["porsi"])
    jul = r["Julukan"] if r["Julukan"] != "n/a" else ""
    return dict(
        nama=nm, lengkap=r["Nama lengkap"], jenis=r["Jenis"], jul=jul, ibukota=r["Ibu kota"],
        cerita=KAB_CERITA.get(nm, ""),
        fakta=[("Penduduk 2025", _f(r["Penduduk 2025"], 0) + " jiwa"), ("Luas", _f(r["Luas (km²)"], 0) + " km²"),
               ("Kepadatan", _f(r["Kepadatan (jiwa/km²)"], 0) + " jiwa/km²"), ("Ibu kota", r["Ibu kota"]),
               ("Kecamatan", _f(r["Kecamatan"], 0)), ("Desa dan kelurahan", _f(r["Desa"] + r["Kelurahan"], 0))],
        temuan=temuan(nm),
        budaya=[dict(judul=j, isi=i, sumber=s, url=u, film=j not in DI_TEMPAT) for j, i, s, u in BUDAYA.get(nm, [])],
        tempat=[dict(nama=t[0], lon=t[1], lat=t[2], isi=t[3], al=t[4], av=t[5], sumber=t[6], url=t[7])
                for t in TEMPAT.get(nm, [])],
        ind=ind,
        num=dict(penduduk=int(r["Penduduk 2025"]), luas=float(r["Luas (km²)"]), padat=float(r["Kepadatan (jiwa/km²)"]),
                 kec=int(r["Kecamatan"]), desa=int(r["Desa"] + r["Kelurahan"])),
        tren=[dict(label="Penduduk (ribu jiwa)", des=1, sat="", th=[2020, 2025],
                   v=[round(r["Penduduk 2020"] / 1000, 1), round(r["Penduduk 2025"] / 1000, 1)], pth=[], pv=[]),
              dict(label="IPM", des=2, sat="", **_seri(IPM_KAB, nm, 2)),
              dict(label="Penduduk miskin (%)", des=2, sat="%",
                   **_seri(MISKIN_KAB, nm, 2, (2025, r["Kemiskinan 2025 (%)"]))),
              dict(label="PDRB per kapita (juta Rp)", des=1, sat="",
                   **_seri(PDRBKAP_KAB, nm, 1))],
        kom=kom,
        orang=[dict(v=float(r["Kemiskinan 2025 (%)"]), dari="penduduk", kata="hidup di bawah garis kemiskinan",
                    per="Maret 2025"),
               dict(v=float(r["TPAK Agu 2024 (%)"]), dari="penduduk usia kerja",
                    kata="bekerja atau sedang mencari kerja", per="Agustus 2024"),
               dict(v=float(r["TPT Agu 2024 (%)"]), dari="angkatan kerja", kata="menganggur", per="Agustus 2024")],
        kembar=kembaran(nm),
    )


def _geo():
    geo, tri, pus = muat_geo(), segitiga_geo(), pusat_geo()
    hmax = KAB["Penduduk 2025"].max()
    out = {}
    for nm, cincin in geo.items():
        h = float(K.loc[nm, "Penduduk 2025"] / hmax * 0.9 + 0.03)
        xs = [p[0] for c in cincin for p in c]
        ys = [p[1] for c in cincin for p in c]
        dx = (max(xs) - min(xs)) / (RX[1] - RX[0]) * ASPEK["x"]
        dy = (max(ys) - min(ys)) / (RY[1] - RY[0]) * ASPEK["y"]
        out[nm] = dict(r=[[[round(p[0], 4), round(p[1], 4)] for p in c] for c in cincin],
                       t=[[list(t) for t in tt] for tt in tri[nm]], h=round(h, 4),
                       c=[round(pus[nm][0], 4), round(pus[nm][1], 4)], d=round(math.hypot(dx, dy), 4))
    return out


def payload():
    geo = _geo()
    wil = {nm: isi_daerah(nm) for nm in NAMA_WIL}
    for nm, w in wil.items():   # titik di dalam poligon daerah berdiri di atas "atap"; di luar (muara, pesisir) di permukaan laut
        for t in w["tempat"]:
            t["dalam"] = _di_dalam(t["lon"], t["lat"], geo[nm]["r"])
    return dict(geo=geo, urut=NAMA_WIL, tur=URUT_TUR, wil=wil,
                riau=dict(orang=[dict(v=PROV_PEMBANDING["Kemiskinan 2025 (%)"], dari="penduduk",
                                      kata="hidup di bawah garis kemiskinan", per="Maret 2025"),
                                 dict(v=PROV_PEMBANDING["TPT Agu 2024 (%)"], dari="angkatan kerja",
                                      kata="menganggur", per="Agustus 2024")]),
                rx=RX, ry=RY, rz=RZ, aspek=ASPEK)


_PAYLOAD_JSON = None


def html_jelajah(T, font, awal="", q=""):
    """HTML lengkap untuk st.iframe. T = palet tema, q = sufiks alamat (&tema=..)."""
    global _PAYLOAD_JSON
    if _PAYLOAD_JSON is None:
        _PAYLOAD_JSON = json.dumps(payload(), ensure_ascii=False, separators=(",", ":"))
    gelap = T["gelap"]

    def campur(a, b, t):
        a, b = a.lstrip("#"), b.lstrip("#")
        return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))
    tema = dict(latar=T["LATAR"], panel=T["PANEL"], panel2=T["PANEL2"], teks=T["TEKS"], teks2=T["TEKS2"],
                teks3=T["TEKS3"], garis=T["GARIS"], garis2=T["GARIS2"], aksen=T["AKSEN"], aksenL=T["AKSEN_L"],
                atap=campur(T["SKALA"][1], T["PANEL"], 0.35), atapRedup=campur(T["NETRAL"], T["LATAR"], 0.35),
                dinding=campur(campur(T["SKALA"][1], T["PANEL"], 0.35), "#000000", 0.22 if gelap else 0.13),
                dindingRedup=campur(T["NETRAL"], "#000000", 0.25 if gelap else 0.1),
                pilih=campur(T["AKSEN"], T["PANEL"], 0.22), pilihDinding=campur(T["AKSEN"], "#000000", 0.28),
                orangKosong=campur(T["GARIS2"], T["PANEL"], 0.1), gelap=gelap,
                panelA="rgba({},{},{},0.94)".format(*(int(T["PANEL"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))),
                panel0="rgba({},{},{},0)".format(*(int(T["PANEL"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))))
    konfig = json.dumps(dict(tema=tema, awal=awal if awal in NAMA_WIL else "", q=q,
                             plotly=f"app/static/{FILE_PLOTLY}"), ensure_ascii=False)
    return (_HTML.replace("__FONT__", font)
            .replace("/*__DATA__*/", "var DATA=" + _PAYLOAD_JSON.replace("</", "<\\/") + ";var KONF="
                     + konfig.replace("</", "<\\/") + ";"))


_HTML = r"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<style>
:root{--latar:#fff;--panel:#fff;--teks:#222;--teks2:#555;--teks3:#888;--garis:#ddd;--aksen:#9a6b12;--aksenL:#f0e5cb}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:transparent;color:var(--teks);font-family:__FONT__;-webkit-font-smoothing:antialiased}
.app{display:flex;height:100vh;gap:14px}
.peta-wrap{position:relative;flex:1;min-width:0;border:1px solid var(--garis);border-radius:10px;background:var(--panel);overflow:hidden}
#peta{position:absolute;inset:0}
.alat{position:absolute;left:12px;top:12px;display:flex;gap:6px;z-index:3}
.btn{font:inherit;font-size:12.5px;font-weight:600;border-radius:7px;border:1px solid var(--garis2);background:var(--panel);color:var(--teks);
 padding:6px 12px;cursor:pointer;transition:background .2s,border-color .2s,color .2s}
.btn:hover{border-color:var(--aksen);color:var(--aksen)}
.btn.utama{background:var(--aksen);border-color:var(--aksen);color:var(--panel)}
.btn.utama:hover{filter:brightness(1.08);color:var(--panel)}
.btn:disabled{opacity:.4;cursor:default}
.muat{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--teks3);font-size:13px}
.label-peta{position:absolute;right:14px;bottom:10px;font-size:11px;color:var(--teks3);z-index:2;pointer-events:none}
.panel{width:390px;flex:none;display:flex;flex-direction:column;border:1px solid var(--garis);border-radius:10px;background:var(--panel);overflow:hidden}
.kepala{padding:16px 20px 10px;flex:none}
.kicker{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--teks3);font-weight:600}
.nama{font-family:Georgia,'Times New Roman',serif;font-size:27px;line-height:1.15;margin:4px 0 2px;color:var(--teks)}
.jul{font-family:Georgia,serif;font-style:italic;color:var(--aksen);font-size:14px}
.isi{flex:1;overflow-y:auto;padding:6px 20px 16px;scrollbar-width:thin}
.bab{transition:opacity .28s ease,transform .28s ease}
.bab.keluar{opacity:0;transform:translateX(-14px)}
.bab.masuk{opacity:0;transform:translateX(14px)}
.bab-judul{font-size:12px;font-weight:700;color:var(--aksen);letter-spacing:.04em;text-transform:uppercase;margin:4px 0 10px}
.kaki{flex:none;border-top:1px solid var(--garis);padding:10px 14px;display:flex;align-items:center;gap:8px}
.titik{flex:1;display:flex;justify-content:center;gap:6px}
.titik button{width:8px;height:8px;border-radius:50%;border:none;padding:0;background:var(--garis2);cursor:pointer;transition:all .25s}
.titik button.on{background:var(--aksen);width:20px;border-radius:4px}
.teks{font-size:13.5px;line-height:1.55;color:var(--teks2);margin:0 0 12px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px 14px;margin:6px 0 14px}
.f .l{font-size:11px;color:var(--teks3)}.f .v{font-size:15px;font-weight:650;color:var(--teks)}
.temu{border-left:3px solid var(--aksen);background:var(--aksenL);padding:10px 12px;border-radius:0 8px 8px 0;margin:4px 0 12px}
.temu .t{font-size:13px;color:var(--teks2)}.temu .n{font-size:22px;font-weight:700;color:var(--teks);margin-top:2px}
.temu .p{font-size:11px;color:var(--teks3)}
.kartu{border:1px solid var(--garis);border-radius:9px;padding:12px 14px;margin-bottom:10px}
.kartu h4{font-family:Georgia,serif;font-weight:600;font-size:17px;margin:0 0 6px;color:var(--teks)}
.kartu p{font-size:13px;line-height:1.55;color:var(--teks2);margin:0 0 8px}
.sumber{font-size:11.5px;color:var(--teks3)}.sumber a{color:var(--aksen);text-decoration:none}.sumber a:hover{text-decoration:underline}
.baris{display:flex;align-items:baseline;gap:8px;padding:7px 0;border-bottom:1px solid var(--garis);font-size:13px}
.baris .l{flex:1;color:var(--teks2)}.baris .l small{color:var(--teks3);margin-left:4px}
.baris .v{font-weight:650;color:var(--teks)}
.rk{font-size:11px;font-weight:700;color:var(--teks3);min-width:38px;text-align:right}
.rk.top{color:var(--aksen)}
.tren{display:grid;grid-template-columns:1fr;gap:6px;margin-top:12px}
.tren .tl{font-size:11.5px;color:var(--teks3);display:flex;justify-content:space-between}
.garis-tren{fill:none;stroke:var(--aksen);stroke-width:2;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:600;stroke-dashoffset:600;animation:gambar 1.3s ease forwards}
@keyframes gambar{to{stroke-dashoffset:0}}
.kom{margin:4px 0 12px}.kom .h{display:flex;justify-content:space-between;font-size:13px}.kom .h b{font-weight:650}
.kom .h span{color:var(--teks3);font-size:12px}
.bar{height:7px;border-radius:4px;background:var(--garis);overflow:hidden;margin-top:5px}
.bar i{display:block;height:100%;width:0;background:var(--aksen);border-radius:4px;transition:width 1s cubic-bezier(.2,.7,.2,1)}
.orang{margin:4px 0 16px}.orang .judul{font-size:13px;color:var(--teks2);margin-bottom:6px;line-height:1.45}
.orang .judul b{color:var(--teks);font-size:15px}
.orang svg .o{fill:var(--orangKosong)}
.orang svg .o.isi{animation:isi .35s ease forwards}
@keyframes isi{to{fill:var(--aksen)}}
.orang .cat{font-size:11px;color:var(--teks3);margin-top:4px}
.kembar{display:grid;grid-template-columns:1fr auto 1fr;gap:8px;align-items:center;margin:4px 0 12px;text-align:center}
.kembar .k{border:1px solid var(--garis);border-radius:9px;padding:10px 6px}
.kembar .k b{display:block;font-family:Georgia,serif;font-size:16px;font-weight:600}
.kembar .k span{font-size:11px;color:var(--teks3)}
.kembar .sama{font-size:20px;color:var(--aksen)}
.banding{font-size:13px}.banding .r{display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:6px;padding:6px 0;border-bottom:1px solid var(--garis)}
.banding .r div:first-child{color:var(--teks2)}.banding .r div{text-align:right}.banding .r div:first-child{text-align:left}
.banding .r.kepala-r{font-size:11px;color:var(--teks3);border-bottom:1px solid var(--garis2)}
.chip{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:8px 0 14px}
.chip button{font:inherit;font-size:12.5px;text-align:left;border:1px solid var(--garis);background:transparent;color:var(--teks);
 border-radius:7px;padding:7px 10px;cursor:pointer;transition:border-color .2s,color .2s}
.chip button:hover{border-color:var(--aksen);color:var(--aksen)}
.maju{height:3px;background:var(--garis);border-radius:2px;overflow:hidden;margin:12px 0 4px}
.maju i{display:block;height:100%;width:0;background:var(--aksen)}
.tautan{font:inherit;font-size:12.5px;background:none;border:none;color:var(--aksen);cursor:pointer;padding:0;font-weight:600}
.tautan:hover{text-decoration:underline}
.aksi{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.tempat{display:flex;gap:10px;align-items:flex-start;padding:10px 0;border-bottom:1px solid var(--garis)}
.tempat .no{flex:none;width:22px;height:22px;border-radius:50%;background:var(--aksenL);color:var(--aksen);font-size:11.5px;font-weight:700;display:flex;align-items:center;justify-content:center;margin-top:2px}
.tempat b{display:block;font-size:14px;color:var(--teks)}.tempat p{margin:2px 0 4px;font-size:12.5px;line-height:1.5;color:var(--teks2)}
.tempat .ang{font-size:12px;color:var(--teks3)}.tempat .ang em{font-style:normal;color:var(--teks);font-weight:650}
/* ---------- video pembuka ---------- */
.app.film .panel{display:none}
.app.film .alat,.app.film .label-peta{display:none}
#film{position:absolute;inset:0;z-index:4;display:none;pointer-events:none}
.app.film #film{display:block}
#film .atas{position:absolute;left:0;right:0;top:0;pointer-events:auto;z-index:2}
.seg{display:flex;gap:5px;padding:10px 18px 0}
.seg button{flex:1;height:4px;border:none;padding:0;background:var(--garis2);border-radius:2px;overflow:hidden;cursor:pointer;position:relative}
.seg button:hover{height:5px;margin-top:-1px}
.seg button i{position:absolute;left:0;top:0;bottom:0;width:0;background:var(--aksen)}
.seg button.lewat i{width:100%}
.kartu-f{position:absolute;left:22px;bottom:66px;width:410px;max-width:calc(100% - 44px);padding:18px 20px 16px;border-radius:12px;
 background:var(--panelA);border:1px solid var(--garis);box-shadow:0 10px 30px rgba(0,0,0,.10);pointer-events:auto;z-index:2;
 transition:opacity .35s ease,transform .35s ease}
.kartu-f.kosong{opacity:0;transform:translateY(8px)}
.adegan{max-width:100%}
.adegan.pergi{opacity:0;transform:translateY(-8px);transition:opacity .35s ease,transform .35s ease}
.mg{opacity:0;transform:translateY(16px);animation:mgIn .75s cubic-bezier(.2,.7,.2,1) forwards}
@keyframes mgIn{to{opacity:1;transform:none}}
#film.jeda .mg,#film.jeda .f-garis,#film.jeda .orang svg .o.isi,#film.jeda .garis-tren,#film.jeda .garis-proy{animation-play-state:paused}
.f-kick{font-size:11.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--teks3);font-weight:650}
.f-nama{font-family:Georgia,'Times New Roman',serif;font-size:38px;line-height:1.05;color:var(--teks);margin:8px 0 10px}
.f-garis{height:2px;width:0;background:var(--aksen);animation:garisIn .9s .55s cubic-bezier(.2,.7,.2,1) forwards;margin-bottom:12px}
@keyframes garisIn{to{width:76px}}
.f-jul{font-family:Georgia,serif;font-style:italic;color:var(--aksen);font-size:18px}
.f-sub{font-size:14px;color:var(--teks2);margin-top:8px}
.f-lbl{font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--aksen);font-weight:700;margin-bottom:12px}
.f-besar{font-size:54px;font-weight:700;color:var(--teks);font-variant-numeric:tabular-nums;line-height:1;letter-spacing:-.01em}
.f-besar small{font-size:17px;font-weight:500;color:var(--teks2);margin-left:6px;letter-spacing:0}
.f-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px 22px;margin-top:22px}
.f-mini .v{font-size:20px;font-weight:650;color:var(--teks);font-variant-numeric:tabular-nums}.f-mini .l{font-size:11.5px;color:var(--teks3);margin-top:2px}
.f-judul{font-family:Georgia,serif;font-size:26px;line-height:1.15;color:var(--teks);margin:0 0 8px}
.f-isi{font-size:14px;line-height:1.55;color:var(--teks2)}
.f-angka{display:flex;align-items:baseline;gap:10px;margin-top:14px;padding-top:12px;border-top:1px solid var(--garis)}
.f-angka b{font-size:24px;font-weight:700;color:var(--teks);font-variant-numeric:tabular-nums;white-space:nowrap}
.f-angka span{font-size:12px;color:var(--teks3)}
.f-rute{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
.f-rute span{font-size:12px;border:1px solid var(--garis2);border-radius:999px;padding:3px 10px;color:var(--teks2)}
.f-rute span:before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--aksen);margin-right:6px;vertical-align:1px}
.f-sumber{font-size:11.5px;color:var(--teks3);margin-top:14px}
.f-proy{font-size:12.5px;color:var(--teks2);border-left:2px dotted var(--aksen);padding:2px 0 2px 10px;margin-top:20px;line-height:1.5}
.f-proy b{color:var(--teks)}
.f-ind{display:grid;grid-template-columns:1fr auto;gap:2px 14px;padding:7px 0;border-bottom:1px solid var(--garis)}
.f-ind .l{font-size:13px;color:var(--teks2)}.f-ind .l small{color:var(--teks3);margin-left:4px}
.f-ind .v{font-size:17px;font-weight:650;color:var(--teks);text-align:right;font-variant-numeric:tabular-nums}
.pita{grid-column:1/3;display:flex;gap:3px;align-items:center;margin-top:5px}
.pita span{width:14px;height:5px;border-radius:2px;background:var(--garis)}
.pita span.on{background:var(--aksen)}
.pita em{font-style:normal;font-size:11px;color:var(--teks3);margin-left:8px}
.f-bar{height:9px;border-radius:5px;background:var(--garis);overflow:hidden;margin:18px 0 6px}
.f-bar i{display:block;height:100%;width:0;background:var(--aksen);border-radius:5px;transition:width 1.6s cubic-bezier(.2,.7,.2,1) .4s}
.kontrol{position:absolute;z-index:2;left:22px;bottom:18px;display:flex;gap:6px;align-items:center;pointer-events:auto}
.kontrol .btn:not(.utama){background:var(--panelA)}
.kontrol .no{font-size:11.5px;color:var(--teks3);margin-left:8px;font-variant-numeric:tabular-nums}
.f-kredit{position:absolute;right:16px;bottom:12px;font-size:11px;color:var(--teks3)}
.putar-ulang{font:inherit;font-size:12px;background:none;border:1px solid var(--garis2);border-radius:6px;color:var(--teks2);cursor:pointer;padding:3px 9px;margin-top:8px}
.putar-ulang:hover{border-color:var(--aksen);color:var(--aksen)}
.garis-proy{fill:none;stroke:var(--aksen);stroke-width:1.8;stroke-dasharray:2 4;stroke-linecap:round;opacity:0;animation:muncul .6s 1.2s forwards}
@keyframes muncul{to{opacity:1}}
.muncul{opacity:0;animation:muncul .6s 1.2s forwards}
#film.jeda .muncul{animation-play-state:paused}
@media (max-width:820px){.kartu-f{left:10px;right:10px;width:auto;max-width:none;bottom:60px}.f-nama{font-size:30px}}
@media (max-width:820px){.app{flex-direction:column;height:auto}.peta-wrap{height:380px;flex:none}.panel{width:auto;height:560px}}
@media (prefers-reduced-motion:reduce){*{animation-duration:.01s!important;transition-duration:.01s!important}}

/* Riau editorial: larger map area, clean reading panel, authentic textile strip. */
.app{gap:12px}
.panel{width:min(39%,400px);border-radius:5px;border-top:3px solid #c9a96e}
.peta-wrap{border-radius:5px;border-color:var(--garis2)}
.kepala{padding:18px 20px 12px;border-bottom:1px solid var(--garis)}
.nama{font-size:30px;letter-spacing:-.035em}
.isi{padding:15px 20px 14px}
.bab-judul{letter-spacing:.055em;font-size:11px}
.btn,.chip button{border-radius:4px}
.kartu,.kembar .k{border-radius:4px;}
.temu{border-radius:0 4px 4px 0;}
.kartu-f{border-radius:5px;box-shadow:none;border-left:4px solid #c9a96e;}
.f-nama,.f-judul{letter-spacing:-.035em;}
.btn:focus-visible,.chip button:focus-visible,.tautan:focus-visible{outline:2px solid var(--aksen);outline-offset:2px;}
@media (max-width:820px){html,body{overflow-y:auto}.panel{width:auto;height:540px}.peta-wrap{height:360px}.app{height:auto}}

/* Edisi atlas: garis tipis dan warna kertas, tanpa bingkai kartu yang berat. */
.app{gap:16px}
.peta-wrap,.panel{border-radius:0;border:0;border-top:2px solid var(--teks);border-bottom:1px solid var(--garis)}
.peta-wrap{background:var(--panel)}
.panel{background:transparent}
.kepala{border-bottom:1px solid var(--garis);padding:13px 16px 8px}
.kepala h1,.nama{font-family:Georgia,serif;font-weight:400;letter-spacing:-.035em}
.btn,.chip button,.kartu,.kembar .k{border-radius:2px}
.kartu{border-left:0;border-right:0;border-bottom:0;background:transparent;padding-left:0;padding-right:0}
.kartu-f{border-radius:2px;box-shadow:none}
.bab-judul{font-size:11px;color:var(--teks2)}
.isi{padding:12px 16px}
.teks{font-size:13px;line-height:1.45}
@media(max-width:820px){.panel{width:auto}.app{gap:10px}}
</style></head><body>
<div class="app">
 <div class="peta-wrap"><div id="peta"></div><div class="muat" id="muat">Memuat peta…</div>
  <div class="alat"><button class="btn utama" id="bTur">Mulai jelajah</button><button class="btn" id="bSemua">Semua daerah</button></div>
  <div class="label-peta" id="lblPeta">Tinggi = penduduk 2025 · seret untuk memutar</div>
  <div id="film" aria-live="polite"><div class="atas"><div class="seg" id="fSeg"></div></div>
   <div class="kartu-f kosong" id="fKartu"><div class="adegan" id="fAdegan"></div></div>
   <div class="kontrol"><button class="btn" id="fJeda">Jeda</button><button class="btn" id="fUlang">Ulang</button>
    <button class="btn utama" id="fLewati">Lewati</button><span class="no" id="fNo"></span></div>
   <div class="f-kredit">Data: BPS dan BPS Riau · tempat: Wikipedia</div></div>
 </div>
 <aside class="panel"><div class="kepala" id="kepala"></div>
  <div class="isi"><div class="bab" id="isi"></div></div><div class="kaki" id="kaki"></div></aside>
</div>
<script>/*__DATA__*/</script>
<script>
(function(){
"use strict";
var C=KONF.tema, G=DATA.geo, W=DATA.wil, NAMA=DATA.urut;
var root=document.documentElement.style;
[["--latar",C.latar],["--panel",C.panel],["--teks",C.teks],["--teks2",C.teks2],["--teks3",C.teks3],["--garis",C.garis],
 ["--garis2",C.garis2],["--aksen",C.aksen],["--aksenL",C.aksenL],["--orangKosong",C.orangKosong],["--panelA",C.panelA],["--panel0",C.panel0]].forEach(function(p){root.setProperty(p[0],p[1])});
var REDUKSI=window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches;
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]})}
function $(id){return document.getElementById(id)}
var BAB=["Sekilas","Tempat dan budaya","Data dan arah","Komoditas","Daerah kembaran"];
var S={mode:"awal",nm:null,bab:0,tur:false,ti:0,timer:null};

/* ---------- muat plotly: file lokal (static) lalu CDN ---------- */
function muatPlotly(cb){
  if(window.Plotly){cb();return}
  function cdn(){var s=document.createElement("script");s.src="https://cdn.plot.ly/plotly-2.35.2.min.js";s.onload=cb;
    s.onerror=function(){$("muat").textContent="Peta 3D tidak bisa dimuat. Bab daerah tetap bisa dibuka dari daftar."};document.head.appendChild(s)}
  fetch(KONF.plotly).then(function(r){if(!r.ok)throw 0;return r.text()}).then(function(t){
    var s=document.createElement("script");s.src=URL.createObjectURL(new Blob([t],{type:"text/javascript"}));
    s.onload=function(){window.Plotly?cb():cdn()};s.onerror=cdn;document.head.appendChild(s)}).catch(cdn);
}

/* ---------- koordinat ---------- */
var RX=DATA.rx,RY=DATA.ry,RZ=DATA.rz,AS=DATA.aspek;
function nx(v){return (v-(RX[0]+RX[1])/2)/(RX[1]-RX[0])*AS.x}
function ny(v){return (v-(RY[0]+RY[1])/2)/(RY[1]-RY[0])*AS.y}
function nz(v){return (v-(RZ[0]+RZ[1])/2)/(RZ[1]-RZ[0])*AS.z}
var KAM_AWAL={center:{x:0.02,y:0.02,z:-0.12},eye:{x:-0.22,y:-0.98,z:0.86},up:{x:0,y:0,z:1}};
function kamDaerah(nm,az,el,mul){
  var g=G[nm],hn=g.h/(RZ[1]-RZ[0])*AS.z,c={x:nx(g.c[0]),y:ny(g.c[1]),z:nz(g.h*0.55)};
  var d=Math.max(0.3,hn*2.5,Math.min(0.95,g.d*1.9))*(mul||1),a=az*Math.PI/180,e=Math.max(el,30+hn*120)*Math.PI/180;
  return {center:c,eye:{x:c.x+d*Math.cos(e)*Math.sin(a),y:c.y-d*Math.cos(e)*Math.cos(a),z:c.z+d*Math.sin(e)},up:{x:0,y:0,z:1}};
}

/* ---------- peta ---------- */
var gd=$("peta"),siap=false,kurva=[],IDX={},cam=JSON.parse(JSON.stringify(KAM_AWAL)),raf=null,naik={};
function bangunPeta(){
  var tr=[],datar={ambient:1,diffuse:0,specular:0,roughness:1,fresnel:0};
  NAMA.forEach(function(nm){
    var g=G[nm];IDX[nm]={atap:[],dinding:[],garis:[],n:[]};
    g.r.forEach(function(rg,k){
      var n=rg.length,xa=rg.map(function(p){return p[0]}),ya=rg.map(function(p){return p[1]}),t=g.t[k];
      var z1=[];for(var q=0;q<n;q++)z1.push(g.h);
      tr.push({type:"mesh3d",x:xa,y:ya,z:z1,i:t.map(function(v){return v[0]}),j:t.map(function(v){return v[1]}),k:t.map(function(v){return v[2]}),
        color:C.atap,lighting:datar,flatshading:true,hoverinfo:"none",showlegend:false});
      IDX[nm].atap.push(tr.length-1);kurva[tr.length-1]=nm;IDX[nm].n.push(n);
      var WI=[],WJ=[],WK=[],z2=[];for(q=0;q<n;q++){var q2=(q+1)%n;WI.push(q,q2);WJ.push(q2,q2+n);WK.push(q2+n,q+n)}
      for(q=0;q<n;q++)z2.push(0);for(q=0;q<n;q++)z2.push(g.h);
      tr.push({type:"mesh3d",x:xa.concat(xa),y:ya.concat(ya),z:z2,i:WI,j:WJ,k:WK,color:C.dinding,lighting:datar,
        hoverinfo:"none",showlegend:false});
      IDX[nm].dinding.push(tr.length-1);kurva[tr.length-1]=nm;
      var zl=[];for(q=0;q<=n;q++)zl.push(g.h+0.002);
      tr.push({type:"scatter3d",mode:"lines",x:xa.concat([xa[0]]),y:ya.concat([ya[0]]),z:zl,hoverinfo:"skip",showlegend:false,
        line:{color:C.panel,width:2}});
      IDX[nm].garis.push(tr.length-1);
    });
  });
  tr.push({type:"scatter3d",mode:"text",x:NAMA.map(function(n){return G[n].c[0]}),y:NAMA.map(function(n){return G[n].c[1]}),
    z:NAMA.map(function(n){return G[n].h+0.07}),text:NAMA.map(function(n){return n}),hoverinfo:"skip",showlegend:false,
    textfont:{color:C.teks2,size:11}});
  var LBL=tr.length-1;IDX._lbl=LBL;
  /* penanda tempat singgah: rute, tiang, kepala, penanda aktif (diisi saat video atau bab tempat) */
  tr.push({type:"scatter3d",mode:"lines",x:[],y:[],z:[],hoverinfo:"skip",showlegend:false,line:{color:C.aksen,width:2,dash:"dot"}});IDX._rute=tr.length-1;
  tr.push({type:"scatter3d",mode:"lines",x:[],y:[],z:[],hoverinfo:"skip",showlegend:false,line:{color:C.aksen,width:4}});IDX._tiang=tr.length-1;
  tr.push({type:"scatter3d",mode:"markers",x:[],y:[],z:[],hoverinfo:"skip",showlegend:false,
    marker:{size:6,color:C.panel,line:{color:C.aksen,width:2}}});IDX._kepala=tr.length-1;
  tr.push({type:"scatter3d",mode:"markers+text",x:[],y:[],z:[],text:[],textposition:"top center",hoverinfo:"skip",showlegend:false,
    marker:{size:10,color:C.aksen,line:{color:C.panel,width:2}},textfont:{color:C.teks,size:13}});IDX._aktif=tr.length-1;
  var ax={visible:false,showbackground:false,showgrid:false,zeroline:false,showspikes:false};
  var lay={paper_bgcolor:"rgba(0,0,0,0)",margin:{l:0,r:0,t:0,b:0},showlegend:false,
    scene:{xaxis:Object.assign({range:RX},ax),yaxis:Object.assign({range:RY},ax),zaxis:Object.assign({range:RZ},ax),
      aspectmode:"manual",aspectratio:AS,camera:cam,dragmode:"turntable",bgcolor:"rgba(0,0,0,0)"}};
  Plotly.newPlot(gd,tr,lay,{displayModeBar:false,responsive:true,scrollZoom:false}).then(function(){
    siap=true;$("muat").style.display="none";
    gd.on("plotly_click",function(ev){var p=ev&&ev.points&&ev.points[0];if(!p)return;var nm=kurva[p.curveNumber];if(nm){hentikanTur();putarFilm(nm)}});
    gd.on("plotly_hover",function(){gd.style.cursor="pointer"});gd.on("plotly_unhover",function(){gd.style.cursor=""});
    gd.on("plotly_relayout",function(e){if(e&&e["scene.camera"]&&!raf)cam=JSON.parse(JSON.stringify(e["scene.camera"]))});
    mulai();
  });
}
var TIANG=0.26;
function puncak(nm){return G[nm].h+0.07+0.004}
function dasarTitik(nm,t){return t.dalam?puncak(nm):0.004}  /* titik di luar poligon (muara, pesisir) berdiri dari permukaan laut */
function ujungTitik(nm,t){return puncak(nm)+TIANG}
function pasangPin(nm,aktif){
  if(!siap)return;var T=(nm&&W[nm].tempat)||[],tx=[],ty=[],tz=[],kx=[],ky=[],kz=[],rx=[],ry=[],rz=[],ax=[],ay=[],az=[],at=[];
  T.forEach(function(t,j){var z0=dasarTitik(nm,t),z1=ujungTitik(nm,t);
    tx.push(t.lon,t.lon,null);ty.push(t.lat,t.lat,null);tz.push(z0,z1,null);
    rx.push(t.lon);ry.push(t.lat);rz.push(z1);
    if(j===aktif){ax.push(t.lon);ay.push(t.lat);az.push(z1);at.push(t.nama)}else{kx.push(t.lon);ky.push(t.lat);kz.push(z1)}});
  if(T.length<2){rx=[];ry=[];rz=[]}
  Plotly.restyle(gd,{x:[rx,tx,kx,ax],y:[ry,ty,ky,ay],z:[rz,tz,kz,az],text:[[],[],[],at]},[IDX._rute,IDX._tiang,IDX._kepala,IDX._aktif]);
  /* nama daerah disembunyikan selama penanda aktif tampil, supaya tidak bertumpuk */
  Plotly.restyle(gd,{text:[NAMA.map(function(n){return (aktif>=0&&n===nm)?"":n})]},[IDX._lbl]);
}
function kamTitik(nm,t,az,el,d){
  var z=puncak(nm)+TIANG*0.4,c={x:nx(t.lon),y:ny(t.lat),z:nz(z)},a=az*Math.PI/180,e=el*Math.PI/180;
  return {center:c,eye:{x:c.x+d*Math.cos(e)*Math.sin(a),y:c.y-d*Math.cos(e)*Math.cos(a),z:c.z+d*Math.sin(e)},up:{x:0,y:0,z:1}};
}
function geser(c,f){ /* daerah tampil sedikit ke kanan, menjauh dari kartu keterangan di kiri bawah */
  var vx=c.center.x-c.eye.x,vy=c.center.y-c.eye.y,dh=Math.sqrt(vx*vx+vy*vy)||1,rx=vy/dh,ry=-vx/dh,
      jar=Math.sqrt(vx*vx+vy*vy+Math.pow(c.center.z-c.eye.z,2)),off=jar*f;
  c.center.x-=rx*off;c.center.y-=ry*off;c.eye.x-=rx*off;c.eye.y-=ry*off;return c;
}
function ease(t){return t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2}
function lerp(a,b,t){return a+(b-a)*t}
function terbang(tujuan,ms,lengkung,selesai,linear){
  if(raf){cancelAnimationFrame(raf);raf=null}
  if(!siap){cam=tujuan;if(selesai)selesai();return}
  if(REDUKSI)ms=1;
  var dari=JSON.parse(JSON.stringify(cam)),t0=performance.now();
  function langkah(now){
    var t=Math.min(1,(now-t0)/ms),e=linear?t:ease(t),c={up:{x:0,y:0,z:1},center:{},eye:{}};
    ["x","y","z"].forEach(function(k){c.center[k]=lerp(dari.center[k],tujuan.center[k],e);c.eye[k]=lerp(dari.eye[k],tujuan.eye[k],e)});
    if(lengkung){var s=lengkung*Math.sin(Math.PI*e);c.eye.z+=s;c.eye.y-=s*0.4}
    cam=c;Plotly.relayout(gd,{"scene.camera":c});
    if(t<1){raf=requestAnimationFrame(langkah)}else{raf=null;if(selesai)selesai()}
  }
  raf=requestAnimationFrame(langkah);
}
function sorot(nm){
  if(!siap)return;
  var warna=[],idx=[];
  NAMA.forEach(function(n){
    var on=(n===nm),redup=(nm&&!on);
    IDX[n].atap.forEach(function(i){idx.push(i);warna.push(on?C.pilih:(redup?C.atapRedup:C.atap))});
    IDX[n].dinding.forEach(function(i){idx.push(i);warna.push(on?C.pilihDinding:(redup?C.dindingRedup:C.dinding))});
  });
  Plotly.restyle(gd,{color:warna},idx);
  var gi=[],gc=[],gw=[];NAMA.forEach(function(n){IDX[n].garis.forEach(function(i){gi.push(i);gc.push(n===nm?C.aksen:C.panel);gw.push(n===nm?5:2)})});
  Plotly.restyle(gd,{"line.color":gc,"line.width":gw},gi);
  Plotly.restyle(gd,{"textfont.color":[NAMA.map(function(n){return nm&&n!==nm?C.teks3:C.teks})],
    "textfont.size":[NAMA.map(function(n){return n===nm?13:10.5})]},[IDX._lbl]);
  angkat(nm);
}
var tinggiKini={};
function angkat(nm){ /* daerah terpilih naik sedikit, yang lain kembali */
  NAMA.forEach(function(n){
    var mau=(n===nm)?0.07:0,kini=tinggiKini[n]||0;if(Math.abs(mau-kini)<1e-4)return;
    var t0=performance.now(),ms=REDUKSI?1:520;
    (function langkah(now){
      var t=Math.min(1,((now||performance.now())-t0)/ms),d=lerp(kini,mau,ease(t)),h=G[n].h+d,u={z:[]},ix=[],uw={z:[]},iw=[],ul={z:[]},il=[];
      IDX[n].atap.forEach(function(i,k){var m=IDX[n].n[k],a=[];for(var q=0;q<m;q++)a.push(h);u.z.push(a);ix.push(i)});
      IDX[n].dinding.forEach(function(i,k){var m=IDX[n].n[k],a=[];for(var q=0;q<m;q++)a.push(0);for(q=0;q<m;q++)a.push(h);uw.z.push(a);iw.push(i)});
      IDX[n].garis.forEach(function(i,k){var m=IDX[n].n[k],a=[];for(var q=0;q<=m;q++)a.push(h+0.002);ul.z.push(a);il.push(i)});
      Plotly.restyle(gd,u,ix);Plotly.restyle(gd,uw,iw);Plotly.restyle(gd,ul,il);tinggiKini[n]=d;
      if(t<1)requestAnimationFrame(langkah);
    })();
  });
}

/* ---------- komponen kecil ---------- */
function grid100(v,uk){
  var n=Math.round(v),s=uk||13,g=3,w=10*(s+g),h=10*(s+g)+2,out="<svg width='"+w+"' height='"+h+"' viewBox='0 0 "+w+" "+h+"' role='img' aria-label='"+n+" dari 100'>";
  for(var i=0;i<100;i++){var r=Math.floor(i/10),c=i%10,x=c*(s+g),y=r*(s+g),on=i<n;
    out+="<g class='o"+(on?" isi":"")+"' style='"+(on?"animation-delay:"+(REDUKSI?0:(180+i*28))+"ms":"")+"'>"+
      "<circle cx='"+(x+s/2)+"' cy='"+(y+s*0.24)+"' r='"+(s*0.22)+"'/><rect x='"+(x+s*0.2)+"' y='"+(y+s*0.5)+"' width='"+(s*0.6)+"' height='"+(s*0.5)+"' rx='"+(s*0.22)+"'/></g>"}
  return out+"</svg>";
}
function fmt(v,d){return Number(v).toLocaleString("id-ID",{minimumFractionDigits:d,maximumFractionDigits:d})}
function blokOrang(o,uk){
  var n=Math.round(o.v);
  return "<div class='orang'><div class='judul'>Dari 100 "+esc(o.dari)+", <b>"+n+"</b> "+esc(o.kata)+".</div>"+grid100(o.v,uk)+
    "<div class='cat'>Angka sebenarnya "+fmt(o.v,2)+"% ("+esc(o.per)+"), dibulatkan ke orang terdekat.</div></div>";
}
function trenSvg(s){
  var w=330,h=62,p=6,v=s.v,pv=s.pv||[],th=s.th,pth=s.pth||[],semua=v.concat(pv),mn=Math.min.apply(null,semua),mx=Math.max.apply(null,semua);
  if(mx===mn){mx+=1;mn-=1}
  var t0=th[0],t1=(pth.length?pth[pth.length-1]:th[th.length-1]),rentang=Math.max(1,t1-t0);
  function X(t){return p+(t-t0)/rentang*(w-2*p-34)}function Y(y){return h-p-(y-mn)/(mx-mn)*(h-2*p-12)}
  var pts=v.map(function(y,i){return [X(th[i]),Y(y)]});
  var d=pts.map(function(q,i){return (i?"L":"M")+q[0].toFixed(1)+" "+q[1].toFixed(1)}).join(" ");
  var a=pts[0],b=pts[pts.length-1],proy="",ujung="";
  if(pv.length){var pp=[b].concat(pv.map(function(y,i){return [X(pth[i]),Y(y)]}));
    proy="<path class='garis-proy' d='"+pp.map(function(q,i){return (i?"L":"M")+q[0].toFixed(1)+" "+q[1].toFixed(1)}).join(" ")+"'/>";
    var z=pp[pp.length-1];ujung="<circle cx='"+z[0].toFixed(1)+"' cy='"+z[1].toFixed(1)+"' r='3' fill='none' stroke='"+C.aksen+"' stroke-width='1.5' class='muncul'/>"+
      "<text x='"+(z[0]+5).toFixed(1)+"' y='"+(z[1]+4).toFixed(1)+"' font-size='10' fill='"+C.teks3+"' class='muncul'>"+pth[pth.length-1]+"</text>"}
  var kanan=th[0]+": "+fmt(v[0],s.des)+" → "+th[th.length-1]+": <b style='color:var(--teks)'>"+fmt(v[v.length-1],s.des)+"</b>"+
    (pv.length?" <span title='Proyeksi dari tren, bukan angka BPS'>· "+pth[pth.length-1]+"*: "+fmt(pv[pv.length-1],s.des)+"</span>":"");
  return "<div><div class='tl'><span>"+esc(s.label)+"</span><span>"+kanan+"</span></div>"+
    "<svg width='100%' viewBox='0 0 "+w+" "+h+"' preserveAspectRatio='none' style='height:"+h+"px;overflow:visible'><path class='garis-tren' d='"+d+"'/>"+proy+
    "<circle cx='"+a[0]+"' cy='"+a[1]+"' r='2.5' fill='"+C.teks3+"'/><circle cx='"+b[0]+"' cy='"+b[1]+"' r='3.5' fill='"+C.aksen+"'/>"+ujung+"</svg></div>";
}

/* ---------- isi panel ---------- */
function kepala(k,nama,jul,video){$("kepala").innerHTML="<div class='kicker'>"+esc(k)+"</div><div class='nama'>"+esc(nama)+"</div>"+(jul?"<div class='jul'>"+esc(jul)+"</div>":"")+
  (video?"<button class='putar-ulang' id='pv'>▶ Putar video</button>":"");if(video)$("pv").onclick=function(){putarFilm(nama)}}
function gantiIsi(html,arah){
  var el=$("isi");
  if(REDUKSI){el.innerHTML=html;pasangIsi();return}
  el.classList.add("keluar");
  setTimeout(function(){el.innerHTML=html;el.parentNode.scrollTop=0;el.classList.remove("keluar");el.classList.add("masuk");
    void el.offsetWidth;el.classList.remove("masuk");pasangIsi()},230);
}
function pasangIsi(){
  setTimeout(function(){document.querySelectorAll(".bar i[data-w]").forEach(function(b){b.style.width=b.getAttribute("data-w")+"%"})},60);
  document.querySelectorAll("[data-buka]").forEach(function(b){b.onclick=function(){hentikanTur();putarFilm(b.getAttribute("data-buka"))}});
  document.querySelectorAll("[data-tempat]").forEach(function(b){b.onclick=function(){
    var j=+b.getAttribute("data-tempat"),t=W[S.nm].tempat[j];pasangPin(S.nm,j);terbang(kamTitik(S.nm,t,-20+j*24,58,0.6),1800,0.08)}});
}
function babHtml(nm,i){
  var w=W[nm],h="<div class='bab-judul'>"+BAB[i]+"</div>";
  if(i===0){
    var t=w.temuan[0];
    h+="<div class='temu'><div class='t'>"+esc(t.teks)+"</div><div class='n'>"+esc(t.nilai)+"</div>"+(t.per?"<div class='p'>"+esc(t.per)+" · BPS</div>":"")+"</div>";
    if(w.cerita)h+="<p class='teks'>"+esc(w.cerita)+"</p>";
    h+="<div class='grid2'>"+w.fakta.map(function(f){return "<div class='f'><div class='l'>"+esc(f[0])+"</div><div class='v'>"+esc(f[1])+"</div></div>"}).join("")+"</div>";
    if(w.temuan.length>1)h+="<p class='teks' style='font-size:12.5px'>Juga: "+w.temuan.slice(1,3).map(function(t){return esc(t.teks.replace(" di Riau",""))+" ("+esc(t.nilai)+")"}).join("; ")+".</p>";
  }else if(i===1){
    if(w.tempat.length){
      h+=w.tempat.map(function(t,j){return "<div class='tempat'><div class='no'>"+(j+1)+"</div><div><b>"+esc(t.nama)+"</b><p>"+esc(t.isi)+"</p>"+
        "<div class='ang'>"+esc(t.al)+": <em>"+esc(t.av)+"</em> · <button class='tautan' data-tempat='"+j+"'>Lihat di peta</button></div></div></div>"}).join("");
      h+="<p class='sumber' style='margin:6px 0 14px'>Letak dari Wikipedia; ibu kota dari tabel daerah.</p>";
    }
    w.budaya.forEach(function(b){
      h+="<div class='kartu'><h4>"+esc(b.judul)+"</h4><p>"+esc(b.isi)+"</p><div class='sumber'>Sumber: "+
        (b.url?"<a href='"+esc(b.url)+"' target='_blank' rel='noopener noreferrer'>"+esc(b.sumber)+"</a>":esc(b.sumber))+"</div></div>";
    });
  }else if(i===2){
    w.ind.forEach(function(d){h+="<div class='baris'><div class='l'>"+esc(d.label)+"<small>"+esc(d.per)+"</small></div><div class='v'>"+esc(d.nilai)+"</div>"+
      "<div class='rk"+(d.rk<=3?" top":"")+"' title='Peringkat di antara 12 kabupaten/kota (1 = terbaik)'>#"+d.rk+"/12</div></div>"});
    h+="<div class='tren'>"+w.tren.map(trenSvg).join("")+"</div><p class='sumber' style='margin-top:8px'>Peringkat memakai nilai terendah untuk kemiskinan dan pengangguran serta tertinggi untuk indikator lain.</p>";
  }else if(i===3){
    w.kom.forEach(function(k){h+="<div class='kom'><div class='h'><b>"+esc(k.label)+"</b><span>"+esc(k.nilai)+" · #"+k.rk+" di Riau</span></div>"+
      "<div class='bar'><i data-w='"+Math.max(0.6,k.porsi)+"'></i></div><div class='sumber' style='margin-top:3px'>"+fmt(k.porsi,1)+"% dari produksi Riau</div></div>"});
    h+="<p class='sumber'>Produksi 2024. Sawit, kelapa dan karet: perkebunan rakyat. Sumber: BPS, Riau Dalam Angka 2025.</p>";
  }else{
    var k=w.kembar,b=W[k.nama];
    h+="<div class='kembar'><div class='k'><b>"+esc(nm)+"</b><span>"+esc(w.jenis)+"</span></div><div class='sama'>≈</div>"+
      "<div class='k'><b>"+esc(k.nama)+"</b><span>"+esc(b.jenis)+"</span></div></div>";
    h+="<p class='teks'>Dari "+k.n+" indikator ekonomi dan sosial, "+esc(k.nama)+" paling mirip dengan "+esc(nm)+". Paling mirip di "+
      esc(k.mirip[0].label.toLowerCase())+", paling berbeda di "+esc(k.beda.label.toLowerCase())+".</p>";
    h+="<div class='banding'><div class='r kepala-r'><div></div><div>"+esc(nm)+"</div><div>"+esc(k.nama)+"</div></div>"+
      k.mirip.concat([k.beda]).map(function(r,j){return "<div class='r'"+(j===k.mirip.length?" style='font-weight:650'":"")+"><div>"+esc(r.label)+"</div><div>"+esc(r.a)+"</div><div>"+esc(r.b)+"</div></div>"}).join("")+"</div>";
    h+="<div class='aksi'><button class='btn' data-buka='"+esc(k.nama)+"'>Jelajahi "+esc(k.nama)+"</button></div>";
    h+="<p class='sumber' style='margin-top:10px'>Cara hitung: tiap indikator dibakukan (z-score), lalu dicari daerah dengan jarak terdekat.</p>";
  }
  return h;
}
var SUDUT=[[-12,50,1],[18,42,0.9],[-35,58,1.05],[40,46,0.95],[-55,40,1],[8,62,1.15]];
function bukaDaerah(nm,bab,arah){
  keluarFilm();var baru=(S.nm!==nm||(S.mode!=="daerah"&&S.mode!=="selesai"));S.mode="daerah";S.nm=nm;S.bab=bab||0;
  var w=W[nm];kepala((w.jenis==="Kota"?"Kota":"Kabupaten")+" · Provinsi Riau",nm,w.jul,true);
  gantiIsi(babHtml(nm,S.bab),arah);kakiDaerah();
  if(baru)sorot(nm);
  pasangPin(S.bab===1?nm:null,-1);
  var s=SUDUT[S.bab];terbang(kamDaerah(nm,s[0],s[1],s[2]),baru?2100:1300,baru?0.22:0);
  $("bSemua").disabled=false;$("bTur").textContent=S.ti>0?"Lanjutkan jelajah":"Mulai jelajah";
}
function kakiDaerah(){
  var d="";for(var i=0;i<BAB.length;i++)d+="<button class='"+(i===S.bab?"on":"")+"' data-i='"+i+"' title='"+BAB[i]+"' aria-label='"+BAB[i]+"'></button>";
  $("kaki").innerHTML="<button class='btn' id='kmb' "+(S.bab===0?"disabled":"")+">← Kembali</button><div class='titik'>"+d+"</div>"+
    (S.bab<BAB.length-1?"<button class='btn utama' id='lnj'>Lanjut →</button>":"<button class='btn utama' id='lnj'>Halaman data</button>");
  $("kmb").onclick=function(){if(S.bab>0)bukaDaerah(S.nm,S.bab-1,-1)};
  $("lnj").onclick=function(){if(S.bab<BAB.length-1)bukaDaerah(S.nm,S.bab+1,1);else bukaHalaman(S.nm)};
  document.querySelectorAll(".titik button").forEach(function(b){b.onclick=function(){bukaDaerah(S.nm,+b.getAttribute("data-i"))}});
}
function bukaHalaman(nm){
  var url="?daerah="+encodeURIComponent(nm)+KONF.q;
  try{var D=window.parent.document,a=D.createElement("a");a.href=url;a.target="_self";D.body.appendChild(a);a.click()}
  catch(e){window.open(url,"_top")}
}
function awal(){
  keluarFilm();hentikanTur();S.mode="awal";S.nm=null;
  kepala("","Pilih daerah","");
  var h="<p class='teks'>Klik peta atau pilih daerah untuk melihat tempat, budaya, dan statistiknya.</p>"+
    "<div class='bab-judul'>Pilih daerah</div><div class='chip'>"+NAMA.map(function(n){return "<button data-buka='"+esc(n)+"'>"+esc(n)+"</button>"}).join("")+"</div>";
  gantiIsi(h);$("kaki").innerHTML="<span class='sumber'>Data BPS dan BPS Riau · budaya dari sumber yang dicantumkan</span>";
  sorot(null);pasangPin(null,-1);terbang(JSON.parse(JSON.stringify(KAM_AWAL)),1800,0);$("bSemua").disabled=true;$("bTur").textContent="Mulai jelajah";
}

/* ---------- video pembuka per daerah ---------- */
var F={nm:null,i:0,sc:[],mulai:0,sisa:0,jeda:false,timer:null,kamAkhir:null};
function pangkasKalimat(t,n){if(t.length<=n)return t;var k=t.slice(0,n),j=k.lastIndexOf(". ");return (j>60?k.slice(0,j+1):k.replace(/\s+\S*$/,"")+"…")}
function pita(rk){var o="<div class='pita'>";for(var i=1;i<=12;i++)o+="<span class='"+(i===rk?"on":"")+"'></span>";return o+"<em>#"+rk+" dari 12</em></div>"}
function mg(html,ms,tag){return "<"+(tag||"div")+" class='mg' style='animation-delay:"+(REDUKSI?0:ms)+"ms'>"+html+"</"+(tag||"div")+">"}
function adeganDaerah(nm){
  /* Video jelajah: masuk dari langit Riau, singgah di tempat-tempat nyata, lalu ringkasan angka. */
  var w=W[nm],n=w.num,sc=[],kota=w.jenis==="Kota",T=w.tempat;
  sc.push({d:5600,ms:3000,lengkung:0.3,k0:geser(kamDaerah(nm,-24,50,1.5),0.16),k1:geser(kamDaerah(nm,-6,47,1.4),0.16),pin:-1,h:
    mg("<div class='f-kick'>"+(kota?"Kota":"Kabupaten")+" · Provinsi Riau</div>",300)+
    mg("<div class='f-nama'>"+esc(nm)+"</div>",550)+"<div class='f-garis'></div>"+
    (w.jul?mg("<div class='f-jul'>"+esc(w.jul)+"</div>",1000):"")+
    mg("<div class='f-sub'>Ibu kota "+esc(w.ibukota)+" · <span data-hitung='"+n.penduduk+"' data-des='0'>0</span> jiwa (2025)</div>",1250)+
    (T.length?mg("<div class='f-rute'>"+T.map(function(t){return "<span>"+esc(t.nama)+"</span>"}).join("")+"</div>",1700):"")});
  T.forEach(function(t,j){
    var a0=-28+j*26,jd=Math.max(0.2,Math.min(0.44,G[nm].d*1.25));  /* kota kecil: kamera lebih dekat */
    sc.push({d:6800,ms:2300,lengkung:0.08,k0:geser(kamTitik(nm,t,a0,58,jd),0.12),k1:geser(kamTitik(nm,t,a0+24,52,jd*0.84),0.12),pin:j,h:
      mg("<div class='f-lbl'>Singgah "+(j+1)+" dari "+T.length+"</div>",350)+mg("<div class='f-judul'>"+esc(t.nama)+"</div>",550)+
      mg("<div class='f-isi'>"+esc(t.isi)+"</div>",850)+
      mg("<div class='f-angka'><b>"+esc(t.av)+"</b><span>"+esc(t.al)+"</span></div>",1250)+
      mg("<div class='f-sumber'>Sumber: "+esc(t.sumber)+"</div>",1500)});
  });
  w.budaya.filter(function(b){return b.film}).forEach(function(b,j){
    sc.push({d:6200,ms:2200,lengkung:0.1,k0:geser(kamDaerah(nm,30-j*20,58,1.25),0.16),k1:geser(kamDaerah(nm,48-j*20,54,1.2),0.16),pin:-1,h:
      mg("<div class='f-lbl'>Melintas di atas "+esc(nm)+"</div>",300)+mg("<div class='f-judul'>"+esc(b.judul)+"</div>",500)+
      mg("<div class='f-isi'>"+esc(pangkasKalimat(b.isi,200))+"</div>",800)+mg("<div class='f-sumber'>Sumber: "+esc(b.sumber)+"</div>",1200)});
  });
  var ko=w.kom.slice().sort(function(a,b){return a.rk-b.rk||b.porsi-a.porsi})[0],pilih=w.ind.slice(0,3);
  if(sc.length<4){ /* daerah dengan sedikit tempat bersumber: satu lintasan di atas wilayah dengan temuan data utamanya */
    var tm=w.temuan.filter(function(t){return t.teks.toLowerCase().indexOf(ko.label.toLowerCase())<0&&
      !w.budaya.some(function(b){return b.isi.indexOf(t.nilai)>=0||b.judul.toLowerCase()===t.teks.toLowerCase()})})[0];
    if(tm)sc.push({d:6000,ms:2400,lengkung:0.12,k0:geser(kamDaerah(nm,40,56,1.3),0.16),k1:geser(kamDaerah(nm,58,52,1.25),0.16),pin:-1,h:
      mg("<div class='f-lbl'>Melintas di atas "+esc(nm)+"</div>",300)+mg("<div class='f-judul'>"+esc(tm.teks)+"</div>",500)+
      mg("<div class='f-angka'><b>"+esc(tm.nilai)+"</b><span>"+esc(tm.per||"")+"</span></div>",850)+
      mg("<div class='f-sumber'>Sumber: BPS dan BPS Riau</div>",1150)});
  }
  sc.push({d:7200,ms:2400,lengkung:0.2,k0:geser(kamDaerah(nm,14,58,1.45),0.2),k1:geser(kamDaerah(nm,30,54,1.4),0.2),pin:-2,h:
    mg("<div class='f-lbl'>"+esc(nm)+" dalam angka</div>",300)+
    pilih.map(function(d,i){return mg("<div class='f-ind'><div class='l'>"+esc(d.label)+"<small>"+esc(d.per)+"</small></div>"+
      "<div class='v'>"+esc(d.pre)+"<span data-hitung='"+d.v+"' data-des='"+d.des+"'>0</span>"+esc(d.sat)+"</div>"+pita(d.rk)+"</div>",550+i*250)}).join("")+
    (ko.rk<=6?mg("<div class='f-angka' style='border-top:none;margin-top:8px;padding-top:0'><b>"+esc(ko.label)+"</b><span>"+esc(ko.nilai)+" (2024) · peringkat "+ko.rk+" dari 12 di Riau</span></div>",1400):"")+
    mg("<div class='f-sumber'>Peringkat 1 = terbaik di antara 12 daerah · BPS dan BPS Riau</div>",1700)});
  return sc;
}
function hitung(el){
  var target=+el.getAttribute("data-hitung"),des=+el.getAttribute("data-des"),dur=REDUKSI?1:1500,jalan=0,lalu=performance.now();
  (function langkah(now){
    if(!document.body.contains(el))return;
    if(!F.jeda)jalan+=now-lalu;lalu=now;var t=Math.min(1,jalan/dur),e=1-Math.pow(1-t,3);
    el.textContent=fmt(target*e,des);if(t<1)requestAnimationFrame(langkah);
  })(lalu);
}
function masukFilm(){
  var app=document.querySelector(".app");if(app.classList.contains("film"))return;
  app.classList.add("film");if(siap)Plotly.Plots.resize(gd)
}
function keluarFilm(){
  var app=document.querySelector(".app");if(!app.classList.contains("film"))return;pasangPin(null,-1);
  clearTimeout(F.timer);F.jeda=false;$("film").classList.remove("jeda");app.classList.remove("film");
  if(siap)Plotly.Plots.resize(gd)
}
function putarFilm(nm){
  if(!W[nm])return;hentikanTur();S.mode="film";S.nm=nm;F.nm=nm;F.sc=adeganDaerah(nm);
  masukFilm();sorot(nm);
  $("fSeg").innerHTML=F.sc.map(function(a,i){return "<button data-s='"+i+"' aria-label='Adegan "+(i+1)+"'><i></i></button>"}).join("");
  document.querySelectorAll("#fSeg button").forEach(function(b){b.onclick=function(){mainkan(+b.getAttribute("data-s"))}});
  mainkan(0);
}
function isiSeg(){
  document.querySelectorAll("#fSeg button").forEach(function(b,j){var i=b.firstChild;b.className=j<F.i?"lewat":"";i.style.transition="none";i.style.width=j<F.i?"100%":"0"});
}
function jalankanSeg(ms){
  var i=document.querySelectorAll("#fSeg button")[F.i].firstChild;void i.offsetWidth;
  i.style.transition="width "+ms+"ms linear";i.style.width="100%";
}
function mainkan(i){
  if(S.mode!=="film")return;
  clearTimeout(F.timer);F.i=i;F.jeda=false;$("film").classList.remove("jeda");$("fJeda").textContent="Jeda";
  var a=F.sc[i],el=$("fAdegan"),kartu=$("fKartu");
  kartu.classList.add("kosong");pasangPin(F.nm,a.pin===-2?-1:a.pin);
  setTimeout(function(){
    if(F.i!==i||S.mode!=="film")return;
    el.innerHTML=a.h;kartu.classList.remove("kosong");
    el.querySelectorAll("[data-hitung]").forEach(hitung);
    setTimeout(function(){el.querySelectorAll(".f-bar i[data-w]").forEach(function(b){b.style.width=b.getAttribute("data-w")+"%"})},60);
  },i===0?700:Math.min(900,a.ms*0.45));
  $("fNo").textContent=(i+1)+" / "+F.sc.length;
  isiSeg();jalankanSeg(a.d);
  if(i===0&&siap&&!REDUKSI){cam=JSON.parse(JSON.stringify(KAM_AWAL));Plotly.relayout(gd,{"scene.camera":cam})}
  F.kamAkhir=a.k1;
  terbang(a.k0,a.ms,a.lengkung,function(){if(F.i===i&&!F.jeda&&S.mode==="film"&&!REDUKSI)terbang(F.kamAkhir,Math.max(400,a.d-a.ms),0,null,true)});
  F.mulai=performance.now();F.sisa=a.d;F.timer=setTimeout(lanjutFilm,a.d);
}
function lanjutFilm(){if(F.i<F.sc.length-1)mainkan(F.i+1);else selesaiFilm()}
function jedaFilm(){
  if(F.jeda||S.mode!=="film")return;F.jeda=true;clearTimeout(F.timer);F.sisa-=performance.now()-F.mulai;
  if(raf){cancelAnimationFrame(raf);raf=null}
  var i=document.querySelectorAll("#fSeg button")[F.i].firstChild,lebar=getComputedStyle(i).width;i.style.transition="none";i.style.width=lebar;
  $("film").classList.add("jeda");$("fJeda").textContent="Putar";
}
function lanjutkanFilm(){
  if(!F.jeda)return;F.jeda=false;$("film").classList.remove("jeda");$("fJeda").textContent="Jeda";
  F.mulai=performance.now();F.timer=setTimeout(lanjutFilm,Math.max(50,F.sisa));jalankanSeg(Math.max(50,F.sisa));
  if(!REDUKSI)terbang(F.kamAkhir,Math.max(300,F.sisa),0,null,true);
}
function selesaiFilm(){if(S.mode!=="film"||!W[F.nm])return;var nm=F.nm;keluarFilm();S.mode="selesai";bukaDaerah(nm,0)}
$("fJeda").onclick=function(){F.jeda?lanjutkanFilm():jedaFilm()};
$("fUlang").onclick=function(){if(S.mode==="film")mainkan(0)};
$("fLewati").onclick=selesaiFilm;

/* ---------- tur ---------- */
var DIAM=7200;
function tampilTur(i){
  keluarFilm();S.mode="tur";S.ti=i;var nm=DATA.tur[i],w=W[nm],t=w.temuan[0];S.nm=nm;
  kepala("Jelajah · "+(i+1)+" dari "+DATA.tur.length,nm,w.jul);
  var h="<div class='temu'><div class='t'>"+esc(t.teks)+"</div><div class='n'>"+esc(t.nilai)+"</div>"+(t.per?"<div class='p'>"+esc(t.per)+" · BPS</div>":"")+"</div>";
  if(w.budaya.length)h+="<p class='teks'>Dikenal dengan <b style='color:var(--teks)'>"+esc(w.budaya[0].judul)+"</b>.</p>";
  h+="<div class='maju'><i id='majuI'></i></div><div class='aksi'><button class='btn utama' data-buka='"+esc(nm)+"'>Jelajahi "+esc(nm)+"</button></div>";
  gantiIsi(h);
  var d="";DATA.tur.forEach(function(n,j){d+="<button class='"+(j===i?"on":"")+"' data-j='"+j+"' title='"+esc(n)+"' aria-label='"+esc(n)+"'></button>"});
  $("kaki").innerHTML="<button class='btn' id='tPrev'>←</button><div class='titik'>"+d+"</div><button class='btn' id='tNext'>→</button>";
  $("tPrev").onclick=function(){lompat(i-1)};$("tNext").onclick=function(){lompat(i+1)};
  document.querySelectorAll(".titik button").forEach(function(b){b.onclick=function(){lompat(+b.getAttribute("data-j"))}});
  sorot(nm);pasangPin(nm,-1);var az=-20+(i%5)*14;
  terbang(kamDaerah(nm,az,46,1.45),2300,0.26,function(){if(S.tur&&S.mode==="tur"&&S.ti===i&&!REDUKSI)terbang(kamDaerah(nm,az+10,44,1.38),DIAM-2600,0,null,true)});
  setTimeout(function(){var m=$("majuI");if(m){m.style.transition="width "+(DIAM-300)+"ms linear";m.style.width="100%"}},280);
  clearTimeout(S.timer);S.timer=setTimeout(function(){if(S.tur)lompat(i+1)},DIAM);
}
function lompat(i){var n=DATA.tur.length;i=(i+n)%n;if(!S.tur){S.tur=true;$("bTur").textContent="Jeda"}tampilTur(i)}
function hentikanTur(){S.tur=false;clearTimeout(S.timer);$("bTur").textContent=S.mode==="tur"?"Lanjutkan":"Mulai jelajah";var m=$("majuI");if(m){m.style.transition="none"}}
$("bTur").onclick=function(){
  if(S.tur){hentikanTur();if(raf){cancelAnimationFrame(raf);raf=null}return}
  S.tur=true;$("bTur").textContent="Jeda";tampilTur(S.mode==="awal"?0:(S.mode==="tur"?(S.ti+1)%DATA.tur.length:S.ti));
};
$("bSemua").onclick=awal;
document.addEventListener("keydown",function(e){
  if(S.mode==="film"){
    if(e.key===" "||e.key==="k"){e.preventDefault();F.jeda?lanjutkanFilm():jedaFilm()}
    else if(e.key==="Escape")selesaiFilm();else if(e.key==="ArrowRight")lanjutFilm();else if(e.key==="ArrowLeft"&&F.i>0)mainkan(F.i-1);
    return;
  }
  if(S.mode==="daerah"){if(e.key==="ArrowRight"&&S.bab<BAB.length-1)bukaDaerah(S.nm,S.bab+1,1);if(e.key==="ArrowLeft"&&S.bab>0)bukaDaerah(S.nm,S.bab-1,-1)}
});
function mulai(){if(KONF.awal&&W[KONF.awal])putarFilm(KONF.awal);else awal()}
awal()
muatPlotly(bangunPeta);
})();
</script></body></html>"""

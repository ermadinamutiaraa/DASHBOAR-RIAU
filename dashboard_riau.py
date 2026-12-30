# -*- coding: utf-8 -*-
"""
Dashboard Statistik Provinsi Riau
Streamlit + Plotly. Data ada di data_riau.py (satu folder dengan file ini).

Jalankan:  streamlit run dashboard_riau.py

Dashboard independen, BUKAN situs resmi Pemerintah Provinsi Riau. Angka diambil dari publikasi resmi
(BPS, Bank Indonesia, SK Gubernur Riau, SKK Migas, Kementan) atau liputan media yang mengutip lembaga
tersebut. Data yang tidak ditemukan ditandai "n/a" beserta catatannya.
"""

import base64
import functools
import interpretasi as arti
import html
import io
import math
from collections import deque
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

from data_riau import *  # noqa: F401,F403  (data, sumber, geometri)
from data_riau import _RDA25  # noqa: F401
from jelajah_riau import kembaran
from timeline_riau import html_timeline, build_payload, ringkasan_kelompok

st.set_page_config(page_title="Riau | Dashboard Statistik", page_icon=str(Path(__file__).parent / "logo_riau.png"),
                   layout="wide", initial_sidebar_state="auto")

LOGO_PATH = Path(__file__).resolve().parent / "logo_riau.png"


# ============================================================================
# 1. Tema warna (tenang, satu warna aksen)
# ============================================================================
TEMA = {
    "Terang": dict(kode="putih", gelap=False, LATAR="#F3F6FA", PANEL="#FFFFFF", PANEL2="#EBF2F9",
                   TEKS="#162743", TEKS2="#344B69", TEKS3="#526780", GARIS="#DDE5F2", GARIS2="#B8C7E0",
                   AKSEN="#2864D6", AKSEN_L="#E8F0FF", POS="#12854F", NEG="#D04848", PEMBANDING="#C97932",
                   NETRAL="#E4E9F2", MERAH="#D04848", HIJAU="#0C938F",
                   SKALA=["#E0EDFA", "#B4D1F0", "#81AFE4", "#4D85D8", "#2458B2"]),
    "Gelap": dict(kode="gelap", gelap=True, LATAR="#101A2C", PANEL="#162339", PANEL2="#20314C",
                   TEKS="#F4F7FF", TEKS2="#C9D8ED", TEKS3="#9EADC7", GARIS="#344864", GARIS2="#5A7498",
                   AKSEN="#82A6FF", AKSEN_L="#273F6A", POS="#79DFAB", NEG="#FF9C91", PEMBANDING="#F4B067",
                   NETRAL="#344662", MERAH="#FF9C91", HIJAU="#49DCCA",
                   SKALA=["#233E77", "#3E65B4", "#668AF0", "#9FB8FF", "#DCE7FF"]),
}
KODE_TEMA = {v["kode"]: k for k, v in TEMA.items()}
KODE_TEMA.update({"hitam": "Gelap", "songket": "Gelap", "selat": "Gelap"})  # alamat lama

if "tema" not in st.session_state:
    st.session_state["tema"] = KODE_TEMA.get(st.query_params.get("tema", ""), "Terang")
T = TEMA[st.session_state["tema"]]
GELAP = T["gelap"]
LATAR, PANEL, PANEL2, TEKS, TEKS2, TEKS3 = T["LATAR"], T["PANEL"], T["PANEL2"], T["TEKS"], T["TEKS2"], T["TEKS3"]
GARIS, GARIS2, AKSEN, AKSEN_L, POS, NEG = T["GARIS"], T["GARIS2"], T["AKSEN"], T["AKSEN_L"], T["POS"], T["NEG"]
PEMBANDING, NETRAL = T["PEMBANDING"], T["NETRAL"]
MERAH, HIJAU = T["MERAH"], T["HIJAU"]


_TM = "gelap" if GELAP else "terang"
SKALA = [[i / (len(T["SKALA"]) - 1), c] for i, c in enumerate(T["SKALA"])]
FONT = "Plex Riau, 'Segoe UI', Helvetica, Arial, sans-serif"


def rgba(hexw, a):
    h = hexw.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


# ============================================================================
# 2. Format angka gaya Indonesia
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


def tanda(x, des=2, suffix=""):
    """Selisih bertanda: +1,23 / −0,45."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if abs(x) < 0.5 * 10 ** (-des):
        return fmt(0, des, suffix=suffix)
    return ("+" if x > 0 else "−") + fmt(abs(x), des, suffix=suffix)


e = html.escape


# ============================================================================
# 3. Logo dan halaman
# ============================================================================
@st.cache_data(show_spinner=False)
def load_logo_bytes():
    """PNG dengan latar putih dibuat transparan, atau None bila logo tidak ada."""
    if Image is None or not LOGO_PATH.exists():
        return None
    im = Image.open(LOGO_PATH).convert("RGBA")
    w, h = im.size
    px_ = im.load()
    if not (px_[0, 0][3] < 10 and px_[w - 1, h - 1][3] < 10):
        seen = bytearray(w * h)
        q = deque()
        for x in range(w):
            q.append((x, 0)); q.append((x, h - 1))
        for y in range(h):
            q.append((0, y)); q.append((w - 1, y))
        while q:
            x, y = q.popleft()
            i = y * w + x
            if seen[i]:
                continue
            r, g, b, a = px_[x, y]
            if not (r > 200 and g > 200 and b > 200):
                continue
            seen[i] = 1
            px_[x, y] = (r, g, b, 0)
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx]:
                    q.append((nx, ny))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


LOGO_BYTES = load_logo_bytes()
if LOGO_BYTES:
    LOGO_SRC = "data:image/png;base64," + base64.b64encode(LOGO_BYTES).decode()
else:
    _svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 120'><path d='M10 5 H90 V80 Q90 108 50 116 "
            f"Q10 108 10 80 Z' fill='none' stroke='{AKSEN}' stroke-width='6'/><text x='50' y='70' font-size='22' "
            f"text-anchor='middle' fill='{AKSEN}' font-family='Arial' font-weight='700'>RIAU</text></svg>")
    LOGO_SRC = "data:image/svg+xml;base64," + base64.b64encode(_svg.encode()).decode()



# ============================================================================
# 4. CSS: gaya laporan statistik
# ============================================================================
st.markdown(f"""
<style>
:root {{ --latar:{LATAR}; --panel:{PANEL}; --panel2:{PANEL2}; --teks:{TEKS}; --teks2:{TEKS2}; --teks3:{TEKS3};
        --garis:{GARIS}; --garis2:{GARIS2}; --aksen:{AKSEN}; --aksen-l:{AKSEN_L}; --pos:{POS}; --neg:{NEG}; }}
html, body, .stApp, [data-testid="stAppViewContainer"] {{ background: var(--latar) !important; color: var(--teks);
        font-family: {FONT}; }}
.stApp p, .stApp li, .stApp label, .stApp div,
.stApp span:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded) {{ font-family: {FONT}; }}
[data-testid="stIconMaterial"] {{ font-family: "Material Symbols Rounded" !important; }}
[data-testid="stHeader"] {{ background: transparent !important; }}
[data-testid="stToolbar"] button, [data-testid="stHeader"] button {{ color: var(--teks2) !important; }}
.block-container {{ padding-top: 2.2rem !important; padding-bottom: 3rem !important; max-width: 1320px; }}
.stApp [data-testid="stMarkdownContainer"] p, .stApp [data-testid="stMarkdownContainer"] li {{ color: var(--teks); }}
[data-testid="stWidgetLabel"] p {{ color: var(--teks2) !important; font-size: .8rem !important; font-weight: 600 !important; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: var(--teks3) !important; }}
a {{ color: var(--aksen); }}

/* sidebar */
section[data-testid="stSidebar"] {{ background: var(--panel) !important; border-right: 1px solid var(--garis); }}
section[data-testid="stSidebar"] * {{ color: var(--teks); }}
.sb-kepala {{ display:flex; gap:.7rem; align-items:center; padding:.2rem 0 .9rem; border-bottom:1px solid var(--garis);
        margin-bottom:.9rem; }}
.sb-kepala img {{ width:40px; height:auto; }}
.sb-kepala b {{ display:block; font-size:1rem; }}
.sb-kepala span {{ font-size:.78rem; color:var(--teks2) !important; }}
.sb-judul {{ font-size:.7rem; letter-spacing:.08em; text-transform:uppercase; color:var(--teks3) !important;
        font-weight:700; margin:1.1rem 0 .3rem; }}
.sb-catatan {{ font-size:.75rem; color:var(--teks3) !important; line-height:1.45; border-top:1px solid var(--garis);
        padding-top:.8rem; margin-top:1.2rem; }}

/* kontrol */
[data-baseweb="select"] > div {{ background: var(--panel) !important; border-color: var(--garis2) !important;
        color: var(--teks) !important; border-radius: 6px !important; }}
[data-baseweb="select"] svg {{ fill: var(--teks2) !important; }}
[data-testid="stSelectbox"] > div > div {{ background: var(--panel) !important; border-color: var(--garis2) !important;
        border-radius: 6px !important; }}
[data-testid="stSelectbox"] input {{ color: var(--teks) !important; -webkit-text-fill-color: var(--teks) !important; }}
[data-testid="stSelectbox"] svg {{ fill: var(--teks2) !important; color: var(--teks2) !important; }}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="menu"], [role="listbox"], [role="option"],
[data-testid="stSelectboxVirtualDropdown"] {{ background: var(--panel) !important; color: var(--teks) !important; }}
[role="option"] * {{ color: var(--teks) !important; }}
[role="option"]:hover, [role="option"][aria-selected="true"] {{ background: var(--panel2) !important; }}
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] {{ background: var(--panel2) !important; }}
[data-testid="stRadio"] label p, [data-testid="stRadioOption"] p {{ color: var(--teks) !important; font-size:.86rem; }}
.stButton > button, .stDownloadButton > button, [data-testid="stLinkButton"] a {{ background: var(--panel) !important;
        color: var(--teks) !important; border: 1px solid var(--garis2) !important; border-radius: 6px !important;
        font-weight: 600 !important; box-shadow:none !important; }}
.stButton > button:hover, .stDownloadButton > button:hover {{ border-color: var(--aksen) !important;
        color: var(--aksen) !important; }}
.stButton > button p, .stDownloadButton > button p {{ color: inherit !important; }}
[data-testid="stSlider"] [data-testid="stTickBar"] div, [data-testid="stSlider"] div[data-testid] p {{ color: var(--teks2) !important; }}
[data-testid="stExpander"] {{ background: var(--panel) !important; border:1px solid var(--garis) !important; border-radius:8px !important; }}
[data-testid="stExpander"] summary p {{ color: var(--teks) !important; font-weight:600; }}
[data-testid="stExpander"] summary, [data-testid="stExpander"] details[open] > summary {{ background: transparent !important; color: var(--teks) !important; }}
[data-testid="stExpander"] summary:hover {{ background: var(--panel2) !important; }}
[data-testid="stExpander"] summary:hover p {{ color: var(--aksen) !important; }}
[data-testid="stExpander"] summary [data-testid="stIconMaterial"] {{ color: var(--teks3) !important; }}

/* tab */
.stTabs [data-baseweb="tab-list"] {{ gap: 1.6rem; border-bottom: 1px solid var(--garis); }}
.stTabs [role="tab"] {{ background: transparent !important; padding: .55rem 0 !important; height:auto; }}
.stTabs [role="tab"] p {{ color: var(--teks2) !important; font-weight: 600 !important; font-size: .92rem !important; }}
.stTabs [role="tab"][aria-selected="true"] p {{ color: var(--teks) !important; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: var(--aksen) !important; height: 2px !important; }}
.stTabs [data-baseweb="tab-border"] {{ background: transparent !important; }}

/* kepala halaman */
.kepala {{ display:flex; align-items:flex-end; justify-content:space-between; gap:1.5rem; padding-bottom:.7rem;
        margin-bottom:0; flex-wrap:wrap; }}
.kepala .kiri {{ display:flex; align-items:center; gap:1rem; }}
.kepala img {{ width:52px; height:auto; }}
.kicker {{ font-size:.72rem; font-weight:700; letter-spacing:.09em; text-transform:uppercase; color:var(--aksen); }}
.kepala h1, .det-nama {{ font-size:2rem; line-height:1.15; font-weight:700; color:var(--teks); margin:.15rem 0 .2rem;
        padding:0; letter-spacing:-.01em; }}
.kepala .sub {{ color:var(--teks2); font-size:.92rem; }}
.kepala .kanan {{ text-align:right; color:var(--teks3); font-size:.78rem; line-height:1.5; }}
.fakta-baris {{ display:flex; flex-wrap:wrap; gap:0; margin:0 0 1.2rem; border:1px solid var(--garis);
        border-radius:8px; background:var(--panel); }}
.fakta-baris > div {{ flex:1 1 140px; padding:.65rem .9rem; border-right:1px solid var(--garis); }}
.fakta-baris > div:last-child {{ border-right:none; }}
.fakta-baris .l {{ font-size:.72rem; color:var(--teks3); }}
.fakta-baris .v {{ font-size:1rem; font-weight:650; color:var(--teks); font-variant-numeric:tabular-nums; }}

/* kartu angka */
.kpi {{ background:var(--panel); border:1px solid var(--garis); border-radius:8px; padding:.85rem 1rem .6rem;
        min-height:148px; position:relative; display:flex; flex-direction:column; }}
.kpi svg {{ margin-top:auto !important; }}
.kpi .l {{ font-size:.78rem; color:var(--teks2); font-weight:600; }}
.kpi .v {{ font-size:1.6rem; font-weight:700; color:var(--teks); margin:.15rem 0 .05rem;
        font-variant-numeric:tabular-nums; letter-spacing:-.01em; }}
.kpi .s {{ font-size:.75rem; color:var(--teks3); min-height:2.1rem; line-height:1.4; }}
.kpi svg {{ display:block; margin-top:.35rem; }}
.naik-baik {{ color:var(--pos); font-weight:600; }}
.naik-buruk {{ color:var(--neg); font-weight:600; }}

/* keterangan sumber saat kursor diarahkan */
.ada-tip {{ position:relative; }}
.ada-tip .tip {{ visibility:hidden; opacity:0; position:absolute; z-index:50; left:0; right:0; top:calc(100% + 6px);
        background:var(--panel); color:var(--teks2); border:1px solid var(--garis2); border-radius:6px;
        padding:.5rem .65rem; font-size:.74rem; line-height:1.4; box-shadow:0 6px 18px rgba(0,0,0,.14);
        transition:opacity .12s; }}
.ada-tip .tip b {{ display:block; color:var(--teks); font-size:.7rem; text-transform:uppercase; letter-spacing:.06em; }}
.ada-tip:hover .tip {{ visibility:visible; opacity:1; }}

/* judul seksi dan kartu grafik */
.seksi {{ font-size:1.12rem; font-weight:700; color:var(--teks); margin:1.6rem 0 .15rem; }}
.seksi-sub {{ font-size:.85rem; color:var(--teks2); margin-bottom:.7rem; }}
.g-judul {{ font-size:.95rem; font-weight:650; color:var(--teks); margin:.9rem 0 0; }}
.g-sub {{ font-size:.78rem; color:var(--teks3); margin:.05rem 0 .1rem; }}
.g-sumber {{ font-size:.7rem; color:var(--teks3); margin:-.4rem 0 .8rem; line-height:1.4; white-space:nowrap;
        overflow:hidden; text-overflow:ellipsis; opacity:.85; }}
.catatan {{ font-size:.82rem; color:var(--teks2); background:var(--panel2); border-radius:6px; padding:.55rem .8rem;
        margin:.3rem 0 .8rem; line-height:1.5; }}
.petunjuk {{ font-size:.82rem; color:var(--teks2); margin:.2rem 0 .3rem; }}

/* tabel */
.tbl-wrap {{ overflow-x:auto; border:1px solid var(--garis); border-radius:8px; background:var(--panel); }}
table.tbl {{ width:100%; border-collapse:collapse; font-size:.84rem; font-variant-numeric:tabular-nums; }}
table.tbl th {{ text-align:left; font-weight:650; color:var(--teks2); font-size:.74rem; background:var(--panel2);
        padding:.55rem .7rem; border-bottom:1px solid var(--garis); white-space:nowrap; position:sticky; top:0; }}
table.tbl td {{ padding:.5rem .7rem; border-bottom:1px solid var(--garis); color:var(--teks); vertical-align:middle; }}
table.tbl tr:last-child td {{ border-bottom:none; }}
table.tbl tr:hover td {{ background:var(--panel2); }}
table.tbl td.n, table.tbl th.n {{ text-align:right; white-space:nowrap; }}
table.tbl td.r {{ color:var(--teks2); white-space:nowrap; }}
table.tbl td.src {{ color:var(--teks3); font-size:.74rem; min-width:160px; }}
table.tbl a.buka {{ color:var(--aksen); font-weight:650; text-decoration:none; white-space:nowrap; }}
table.tbl a.buka:hover {{ text-decoration:underline; }}
table.tbl tr.sorot td {{ background:var(--aksen-l); }}
table.tbl td.nama {{ font-weight:600; white-space:nowrap; }}
.pos {{ color:var(--pos); }} .neg {{ color:var(--neg); }}

/* halaman daerah */
.det-kepala {{ padding-bottom:.2rem; margin-top:.6rem; }}
.det-jul {{ color:var(--teks2); font-size:.95rem; font-style:italic; }}
.det-cerita {{ color:var(--teks2); font-size:.92rem; margin-top:.45rem; max-width:860px; line-height:1.55; }}
.det-grid {{ display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); border:1px solid var(--garis);
        border-radius:8px; background:var(--panel); overflow:hidden; }}
.det-grid > div {{ padding:.7rem .9rem; border-right:1px solid var(--garis); border-bottom:1px solid var(--garis); }}
.det-grid > div:nth-child(3n) {{ border-right:none; }}
.det-grid .l {{ font-size:.72rem; color:var(--teks3); }}
.det-grid .v {{ font-size:1.05rem; font-weight:650; color:var(--teks); font-variant-numeric:tabular-nums; }}
.det-grid .k {{ font-size:.72rem; color:var(--teks3); }}
.ciri {{ border:1px solid var(--garis); border-radius:8px; background:var(--panel); padding:.7rem .9rem; margin-bottom:.6rem; }}
.ciri b {{ display:block; color:var(--teks); font-size:.92rem; }}
.ciri span {{ color:var(--teks2); font-size:.84rem; }}
.ciri-sb {{ display:block; font-style:normal; font-size:.74rem; color:var(--teks3); margin-top:.35rem; }}
.ciri-sb a {{ color:var(--aksen); text-decoration:none; }}
.kb-nama {{ font-family: Georgia, serif; font-size:1.15rem !important; margin:.15rem 0 .4rem; }}
.kb-t {{ width:100%; border-collapse:collapse; font-size:.8rem; }}
.kb-t th {{ color:var(--teks3); font-weight:600; text-align:right; padding:.2rem .3rem; font-size:.72rem; }}
.kb-t td {{ padding:.28rem .3rem; border-top:1px solid var(--garis); text-align:right; color:var(--teks); }}
.kb-t td:first-child, .kb-t th:first-child {{ text-align:left; color:var(--teks2); }}
.kb-t tr.kb-beda td {{ font-weight:650; }}
.kb-t, .kb-t tr, .kb-t td, .kb-t th {{ border:none !important; background:transparent !important; }}
.kb-t td {{ border-top:1px solid var(--garis) !important; }}
.kb-nama a, .kb-nama a:visited {{ color:var(--aksen) !important; text-decoration:none !important; }}
.kb-nama a:hover {{ text-decoration:underline !important; }}
.jelajah-kepala h1 {{ font-size:1.9rem !important; }}
.semboyan {{ font-family: Georgia, 'Times New Roman', serif; font-style:italic; color:var(--aksen); font-size:.95rem; }}
.berjalan {{ display:flex; align-items:stretch; border:1px solid var(--garis); border-radius:8px; background:var(--panel);
        overflow:hidden; margin:0 0 1.1rem; }}
.berjalan .label {{ background:var(--aksen); color:var(--latar); font-size:.7rem; font-weight:800; letter-spacing:.12em;
        padding:.55rem .9rem; display:flex; align-items:center; white-space:nowrap; }}
.berjalan .jalur {{ overflow:hidden; flex:1; position:relative; mask-image:linear-gradient(90deg,transparent,#000 3%,#000 97%,transparent);
        -webkit-mask-image:linear-gradient(90deg,transparent,#000 3%,#000 97%,transparent); }}
.berjalan .isi {{ display:inline-flex; white-space:nowrap; padding:.55rem 0; animation: jalan 75s linear infinite;
        font-size:.86rem; color:var(--teks2); }}
.berjalan:hover .isi {{ animation-play-state:paused; }}
.berjalan .isi span {{ padding:0 1.1rem; }}
.berjalan .isi b {{ color:var(--teks); font-weight:650; }}
.berjalan .isi i {{ display:inline-block; width:6px; height:6px; background:var(--aksen); transform:rotate(45deg);
        vertical-align:middle; font-style:normal; }}
@keyframes jalan {{ from {{ transform:translateX(0); }} to {{ transform:translateX(-50%); }} }}
@media (prefers-reduced-motion: reduce) {{ .berjalan .isi {{ animation-duration:240s; }} }}
.seksi::before {{ content:""; display:inline-block; width:8px; height:8px; background:var(--aksen); transform:rotate(45deg);
        margin:0 .6rem .15rem .1rem; vertical-align:middle; }}
.sb-semboyan {{ font-family: Georgia, 'Times New Roman', serif; font-style:italic; color:var(--aksen) !important;
        font-size:.9rem; margin-top:.4rem; }}
table.tbl td.lebih {{ color:var(--aksen); font-weight:700; }}
table.tbl .ind {{ display:block; font-weight:600; }}
table.tbl .per {{ display:block; font-size:.72rem; color:var(--teks3); }}
table.tbl .rk {{ font-weight:700; }}
table.tbl .rk-top {{ color:var(--aksen); }}
table.tbl .rk-dari {{ color:var(--teks3); font-size:.75rem; }}
table.tbl-ind td {{ padding:.6rem .8rem; }}
.kaki {{ margin-top:2.4rem; padding-top:.9rem; border-top:1px solid var(--garis); color:var(--teks3); font-size:.76rem;
        line-height:1.55; }}
</style>
""", unsafe_allow_html=True)


# Penyempurnaan visual dipisahkan agar mudah dirawat.
@st.cache_data(show_spinner=False)
def font_atlas():
    folder = Path(__file__).parent / "static" / "fonts"
    faces = [("Plex Riau", 400, "Plex-Regular.woff"), ("Plex Riau", 700, "Plex-Bold.woff"),
             ("Fraunces Riau", 400, "Fraunces-Regular.woff")]
    return "".join("@font-face{font-family:'%s';font-weight:%s;src:url(data:font/woff;base64,%s) format('woff');font-display:swap;}" %
                   (family, weight, base64.b64encode((folder / file).read_bytes()).decode()) for family, weight, file in faces)

rail_css = (":root{--rail:#162339;--rail-text:#EAF1FF;--rail-muted:#A8B9D0;--rail-line:#344864;--rail-active:#283E68;--rail-active-ink:#DCE8FF;--rail-hover:#243652;--rail-select:#21324D;--rail-outline:#516D98;--rail-filter:#1B2B42;--stat-fill:#24334F;--header-strip:#82A6FF;}"
            if GELAP else ":root{--rail:#FFFFFF;--rail-text:#263B56;--rail-muted:#586E86;--rail-line:#E1E7F0;--rail-active:#EAF1FC;--rail-active-ink:#2056BD;--rail-hover:#F2F6FC;--rail-select:#FFFFFF;--rail-outline:#D1DBE8;--rail-filter:#F6F8FB;--stat-fill:#F4F7FD;--header-strip:#2864D6;}")
st.markdown("<style>" + font_atlas() + (Path(__file__).parent / "design.css").read_text(encoding="utf-8")
            + rail_css + "</style>", unsafe_allow_html=True)

# ============================================================================
# 5. Komponen
# ============================================================================
import panduan as guide
# Use the same local iframe bridge as the 3D map and scrolling controls.
_ui_script="<script>((window,document)=>{"+guide.JS+"})(window.parent,window.parent.document)</script>"
if hasattr(st,"iframe"):
    st.iframe(_ui_script,height=1)
else:
    components.html(_ui_script,height=0)

PLOT_CFG = {"displaylogo": False, "modeBarButtons": [["toImage"]],
            "toImageButtonOptions": {"format": "png", "filename": "riau", "scale": 2}}
WARNA_SERI = [AKSEN, PEMBANDING, "#05A89B" if not GELAP else "#49DCCA", "#A05AD7"]



def warna_ramp(vals, dasar=None, minimum=.38):
    """Graduated hue by relative magnitude, not judgement of good/bad.
    Same value receives the same shade, including ties."""
    dasar = dasar or AKSEN
    c = dasar.lstrip("#")
    bg = PANEL.lstrip("#")
    rgb = tuple(int(c[i:i+2], 16) for i in (0,2,4))
    base = tuple(int(bg[i:i+2], 16) for i in (0,2,4))
    vals = list(vals)
    if not vals:
        return []
    lo, hi = min(vals), max(vals)
    out = []
    for v in vals:
        t = 1 if hi == lo else minimum + (1-minimum)*(v-lo)/(hi-lo)
        out.append("#"+"".join(f"{round(a*t+b*(1-t)):02x}" for a,b in zip(rgb,base)))
    return out


def gaya(fig, tinggi=320, legenda=False):
    fig.update_layout(
        template="plotly_dark" if GELAP else "plotly_white",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=TEKS2, size=12), height=tinggi,
        margin=dict(l=12, r=28, t=32 if legenda else 14, b=26), separators=",.", showlegend=legenda,
        legend=dict(orientation="h", yanchor="bottom", y=1.015, xanchor="left", x=0, title_text="",
                    bgcolor="rgba(0,0,0,0)", font=dict(size=11, color=TEKS2)),
        hoverlabel=dict(bgcolor=PANEL, bordercolor=GARIS2, font=dict(color=TEKS, family=FONT, size=12)),
        colorway=WARNA_SERI,
    )
    horizontal = any(tr.type == "bar" and tr.orientation == "h" for tr in fig.data)
    bars = any(tr.type == "bar" for tr in fig.data)
    fig.update_xaxes(gridcolor=GARIS, griddash="dot", zerolinecolor=GARIS2, linecolor=GARIS2,
                     tickfont=dict(color=TEKS3,size=11), exponentformat="none", separatethousands=True,
                     showline=False, showgrid=horizontal, automargin=True)
    fig.update_yaxes(gridcolor=GARIS, griddash="dot", zerolinecolor=GARIS2, linecolor=GARIS2,
                     tickfont=dict(color=TEKS3,size=11), exponentformat="none", separatethousands=True,
                     showline=False, showgrid=not horizontal, automargin=True)
    if horizontal:
        fig.update_yaxes(ticklabelstandoff=6)
    if bars:
        fig.update_layout(barcornerradius=6, bargap=.36)
        fig.update_traces(marker_line_width=0, selector=dict(type="bar"))
    return fig


def _tempel_sumber(fig, sumber):
    baris = f"<br><span style='font-size:11px;opacity:.75'>Sumber: {sumber}</span>"
    for tr in fig.data:
        if getattr(tr, "hoverinfo", None) in ("skip", "none"):
            continue
        ht = getattr(tr, "hovertemplate", None)
        if isinstance(ht, str) and ht:
            tr.hovertemplate = ht.replace("<extra></extra>", baris + "<extra></extra>") if "<extra>" in ht else ht + baris


def klik_tahun(key):
    hasil = st.session_state.get(key, {}).get("selection", {}).get("points", [])
    if not hasil:
        return
    nilai = str(hasil[-1].get("x", "")).split()[-1:]
    if nilai and nilai[0] in {str(y) for y in TAHUN_AKTIF}:
        st.session_state["tahun_data"] = nilai[0]
        dari_periode()


def tampil(fig, sumber=None):
    if sumber:
        _tempel_sumber(fig, sumber)
    meta=fig.layout.meta
    if isinstance(meta,dict) and "tahunan" in meta:
        key="tahun_"+BAGIAN+"_"+meta["tahunan"]
        st.plotly_chart(fig,width="stretch",config=PLOT_CFG,theme=None,key=key,
                        on_select=functools.partial(klik_tahun,key),selection_mode="points")
        return
    if isinstance(meta,dict) and "wilayah" in meta:
        key="bar_"+str(BAGIAN)+"_"+meta["wilayah"]
        st.plotly_chart(fig,width="stretch",config=PLOT_CFG,theme=None,key=key,
                        on_select=functools.partial(klik_grafik,key),selection_mode="points")
        return
    try:
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG, theme=None)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, config=PLOT_CFG, theme=None)


def grafik(judul, sub, fig, sumber, tinggi=None):
    """Panel grafik dengan sumber yang tetap dapat dibaca."""
    if BAGIAN in ("Ekonomi","Sosial & kesejahteraan") and judul in {
            "Upah minimum provinsi", "Indeks Pembangunan Manusia",
            "Penduduk miskin Riau", "Tingkat pengangguran terbuka Riau"}:
        fig.update_layout(meta={"tahunan":judul})
        x = f"Agu {TAHUN}" if judul.startswith("Tingkat pengangguran") else TAHUN
        if TAHUN and any(t.x is not None and x in t.x for t in fig.data):
            fig.add_vline(x=x,line_width=1.8,line_dash="dot",line_color=TEKS3)
    with st.container(border=True):
        st.markdown(f"<div class='chart-head ri-zone ri-anchor'>{guide.info(judul,sub,fig,sumber,TAHUN,GELAP,SOROT)}<div class='g-judul'>{judul}</div><div class='g-sub'>{sub}</div></div>", unsafe_allow_html=True)
        if tinggi:
            fig.update_layout(height=tinggi)
        tampil(fig, sumber)


def grafik_area(judul, sub, fig, sumber, metrik=None, key=None):
    """Area analisis bersama. Angka headline melekat pada grafik yang menjelaskan nilainya."""
    with st.container(key=key):
        st.markdown(f"<div class='insight-heading ri-zone ri-anchor'>{guide.info(judul,sub,fig,sumber,TAHUN,GELAP,SOROT)}<div class='insight-title' role='heading' aria-level='3'>{e(judul)}</div><span>{e(sub)}</span></div>", unsafe_allow_html=True)
        if metrik:
            st.markdown("<div class='macro-metrics'>" + "".join(
                f"<div style='--metric-color:{color}'><small>{e(label)}</small><strong>{e(value)}</strong>"
                f"<span>{e(keterangan)}</span></div>" for label,value,keterangan,color in metrik
            ) + "</div>", unsafe_allow_html=True)
        tampil(fig, sumber)


def sumber_ringkas(sumber):
    st.markdown(f"<details class='source-note'><summary title='{e(sumber)}'>Sumber data</summary><div>{e(sumber)}</div></details>", unsafe_allow_html=True)


def ringkas_angka(items):
    """Angka pembuka yang dapat dipindai, bukan paragraf panjang."""
    st.markdown("<div class='editorial-stats'>" + "".join(
        f"<div><small>{e(label)}</small><strong>{e(value)}</strong><span>{e(ket)}</span></div>" for label,value,ket in items
    ) + "</div>", unsafe_allow_html=True)


def detail_catatan(label, teks):
    st.markdown(f"<details class='source-note note'><summary>{e(label)}</summary><div>{teks}</div></details>", unsafe_allow_html=True)


def seksi(judul, sub=""):
    st.markdown(f"<div class='seksi'>{judul}</div>" + (f"<div class='seksi-sub'>{sub}</div>" if sub else ""),
                unsafe_allow_html=True)


def catatan(teks):
    st.markdown(f"<div class='catatan'>{teks}</div>", unsafe_allow_html=True)


def tip(sumber):
    return f"<div class='tip'><b>Sumber</b>{e(sumber)}</div>" if sumber else ""


def sparkline(vals, w=220, h=36, tandai=None, warna=None, uid="spark"):
    """KPI mini-chart: plot only real contiguous observations; never bridge missing values."""
    warna = warna or AKSEN
    pos = [i for i, x in enumerate(vals) if x is not None and x == x]
    v = [vals[i] for i in pos]
    if len(v) < 2:
        return f"<svg class='kpi-spark' width='100%' height='{h}' aria-hidden='true'></svg>"
    lo, hi = min(v), max(v)
    rng = (hi - lo) or 1
    pts = [(5 + i * (w - 10) / max(1,len(vals) - 1), h - 5 - (x - lo) / rng * (h - 12)) for i,x in zip(pos,v)]
    k = pos.index(tandai) if tandai in pos else len(pts) - 1

    def segments(limit):
        lines, seq, prev = [], [], None
        for j,(i, point) in enumerate(zip(pos,pts)):
            if j > limit:
                break
            if prev is not None and i != prev+1 and seq:
                lines.append(seq)
                seq=[]
            seq.append(point)
            prev=i
        if seq:
            lines.append(seq)
        return lines

    def points_str(seq):
        return " ".join(f"{x:.1f},{y:.1f}" for x,y in seq)

    def paths(limit, stroke):
        return "".join(
            f"<polyline points='{points_str(line)}' fill='none' stroke='{stroke}' stroke-width='1.85' "
            f"stroke-linecap='round' stroke-linejoin='round' vector-effect='non-scaling-stroke'/>"
            for line in segments(limit) if len(line) > 1
        )

    area = "".join(
        f"<polygon points='{line[0][0]:.1f},{h} {points_str(line)} {line[-1][0]:.1f},{h}' fill='url(#{uid})'/>"
        for line in segments(k) if len(line) > 1
    )
    return (f"<svg class='kpi-spark' width='100%' height='{h}' viewBox='0 0 {w} {h}' preserveAspectRatio='none' aria-hidden='true'>"
            f"<defs><linearGradient id='{uid}' x1='0' x2='0' y1='0' y2='1'>"
            f"<stop offset='0%' stop-color='{warna}' stop-opacity='.24'/><stop offset='100%' stop-color='{warna}' stop-opacity='.025'/>"
            f"</linearGradient></defs>{area}"
            f"{paths(len(pts)-1,GARIS2)}{paths(k,warna)}"
            f"<circle cx='{pts[k][0]:.1f}' cy='{pts[k][1]:.1f}' r='3.1' fill='{warna}' stroke='{PANEL}' stroke-width='1.4' vector-effect='non-scaling-stroke'/></svg>")


def kpi(col, label, nilai, sub, vals, sumber, tandai=None, angka=None):
    KPI_SOURCES.append(f"<b>{e(label)}</b> — {e(sumber)}")
    # Three topic hues; the numeric values use ink colour and the delta retains its meaning.
    palette = ["#2864D6", "#078B85", "#078B85", "#7352C3", "#2864D6", "#7352C3"] if not GELAP else ["#82A6FF","#49DCCA","#49DCCA","#BBABFF","#82A6FF","#BBABFF"]
    index = len(KPI_HTML)
    color = palette[index % len(palette)]
    if label=="Pertumbuhan ekonomi" and not lokal:
        color="#078B85" if not GELAP else "#49DCCA"
    if label=="IPM":
        color="#2864D6" if not GELAP else "#82A6FF"
    if label=="Penduduk miskin":
        color="#b85b10" if not GELAP else "#FFB574"
    if label=="Pengangguran terbuka" and not lokal:
        color="#078B85" if not GELAP else "#49DCCA"
    periode, _, perbandingan = sub.partition(" · ")
    value = e(nilai)
    if nilai.endswith("%"):
        value = f"{e(nilai[:-1])}<span class='kpi-unit'>%</span>"
    elif nilai.startswith("Rp") and nilai.endswith(" jt"):
        value = f"<span class='kpi-unit kpi-currency'>Rp</span>{e(nilai[2:-3])} <span class='kpi-unit'>jt</span>"
    if angka is None and len(vals):angka=vals[tandai if tandai is not None else -1]
    btn=guide.kartu(label,nilai,periode,perbandingan,(SOROT or "Median "+jenis.lower()) if lokal else "Riau",bool(lokal),sumber,GELAP,angka)
    KPI_HTML.append(
        f"<article class='kpi ada-tip' style='--series:{color}' >{btn}"
        f"<div class='kpi-heading'><div class='l'>{e(label)}</div><div class='kpi-period'>{e(periode)}</div></div>"
        f"<div class='v'>{value}</div><div class='s'>{perbandingan}</div>"
        f"{sparkline(vals if nilai != 'n/a' else [], h=36, tandai=tandai, warna=color, uid=f'kpi-area-{index}')}"
        f"{tip(sumber)}</article>"
    )


def ubah(v, v0, arah, des=2, satuan=" poin", persen=False):
    """Perubahan dari tahun sebelumnya; hijau = membaik, merah = memburuk."""
    if v is None or v0 is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    d = v - v0
    if abs(d) < 1e-9:
        return "tetap"
    baik = (d > 0) == (arah == "higher")
    teks = (tanda(d / v0 * 100, 2, "%") if persen and v0 != 0 else tanda(d, des, satuan))
    kelas = "netral" if arah == "neutral" else ("naik-baik" if baik else "naik-buruk")
    return f"<span class='{kelas}'>{teks}</span>"


def tabel_html(df, kolom_angka=(), tinggi=None, kelas_baris=None, html_kolom=()):
    head = "".join(f"<th class='{'n' if c in kolom_angka else ''}'>{e(str(c))}</th>" for c in df.columns)
    rows = []
    for i, (_, r) in enumerate(df.iterrows()):
        sel = []
        for c in df.columns:
            v = r[c]
            isi = str(v) if c in html_kolom else e("" if v is None else str(v))
            sel.append(f"<td class='{'n' if c in kolom_angka else ''}'>{isi}</td>")
        kls = kelas_baris[i] if kelas_baris else ""
        rows.append(f"<tr class='{kls}'>{''.join(sel)}</tr>")
    gaya_t = f"max-height:{tinggi}px;overflow-y:auto;" if tinggi else ""
    st.markdown(f"<div class='tbl-wrap' style='{gaya_t}'><table class='tbl'><thead><tr>{head}</tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table></div>", unsafe_allow_html=True)


def peringkat(kol, arah):
    """Peringkat 1–12 di antara seluruh kabupaten/kota (bukan hanya yang tersaring)."""
    return KAB[kol].rank(ascending=(arah == "lower"), method="min")


def bar_kab(kol, f_lbl, sumber, garis=None, garis_lbl="", tinggi=356, df=None, warna_utama=None, hover_unit="",
            xmin=None, skala=1):
    """Batang horizontal 12 kabupaten/kota, diurutkan; garis pembanding opsional (mis. angka provinsi).
    skala membagi nilai (mis. 1000 untuk ton -> ribu ton) agar sumbu dan label memakai satuan yang sama."""
    d = (df if df is not None else DFV).dropna(subset=[kol]).sort_values(kol)
    if skala != 1:
        d = d.assign(**{kol: d[kol] / skala})
    # IPM memakai titik, bukan batang terpotong. Batang lain tetap mulai dari nol.
    warna = warna_utama or AKSEN
    labels = [f_lbl(v) for v in d[kol]]
    colors = (warna_ramp(d[kol], warna, minimum=.53) if SOROT is None else
              [warna if n == SOROT else NETRAL for n in d["Daerah"]])
    hover = "<b>%{y}</b>: %{text}" + hover_unit + "<extra></extra>"
    if xmin is not None:
        fig = go.Figure(go.Scatter(x=d[kol], y=d["Daerah"], mode="markers+text",
                                   marker=dict(size=10, color=colors), text=labels, textposition="middle right",
                                   cliponaxis=False, textfont=dict(color=TEKS2, size=11), hovertemplate=hover))
    else:
        fig = go.Figure(go.Bar(x=d[kol], y=d["Daerah"], orientation="h", marker_color=colors,
                               text=labels, textposition="outside", cliponaxis=False,
                               textfont=dict(color=TEKS2, size=11), hovertemplate=hover))
    fig.update_layout(meta={"wilayah":kol})
    if d.empty:
        fig.add_annotation(text="Data tidak tersedia pada pilihan ini", xref="paper", yref="paper",
                           x=.5, y=.5, showarrow=False, font=dict(color=TEKS2, size=13))
    if garis is not None and not d.empty:
        fig.add_vline(x=garis, line_color=PEMBANDING, line_dash="dash", line_width=1.3,
                      annotation_text=garis_lbl, annotation_position="top", annotation_font=dict(color=TEKS2, size=11))
    gaya(fig, tinggi)
    if d.empty:
        return fig
    if xmin is not None:
        fig.update_xaxes(range=[xmin, xmin + (d[kol].max() - xmin) * 1.15])
    elif d[kol].min() >= 0:
        fig.update_xaxes(range=[0, d[kol].max() * 1.24])
    fig.update_xaxes(showgrid=True, showline=False)
    fig.update_yaxes(showgrid=False, tickfont=dict(color=TEKS))
    if garis is not None and not d.empty:
        fig.update_layout(margin=dict(t=26))
    return fig


# ============================================================================
# 6. Navigasi: halaman ringkasan <-> halaman daerah
# ============================================================================
TREN_BANDING = components.declare_component("tren_banding_riau", path=str(Path(__file__).parent / "tren_banding"))
PETA_SAWIT = components.declare_component("peta_sawit_riau", path=str(Path(__file__).parent / "peta_sawit"))
PETA_PROFIL = components.declare_component("peta_profil_riau", path=str(Path(__file__).parent / "peta_profil"))
PANEL_WAKTU = components.declare_component("panel_riau",path=str(Path(__file__).parent / "sambungan"))
PETA_TAHUN = ["Indeks Pembangunan Manusia", "Penduduk miskin (%)", "PDRB per kapita (juta Rp)"]
PROVINSI = "Provinsi Riau"
DATA_TAHUN = build_payload()
SB["umk25"]="Disnakertrans Riau, SK Kpts. 3777/XII/2024 · UMK 2025"
TAHUN_AKTIF = sorted({int(y) for group in (*DATA_TAHUN["groups"].values(),*DATA_TAHUN["regions"].values())
                      for metrik in group for y,v in metrik["data"].items() if v is not None})
KAB = KAB.copy()
TAHUN_DAERAH = sorted(set.intersection(*(
    {int(y) for y,v in m["data"].items() if v is not None}
    for grup in DATA_TAHUN["regions"].values() for m in grup[:2]
)) & set(PDRBKAP_RIAU) & set(MISKIN_MAR_RIAU) & set(IPM_RIAU_TAHUN))
for _y in TAHUN_AKTIF:
    for _i,_pola in enumerate(("IPM {}", "Kemiskinan Mar {} (%)", "PDRB per kapita {} (juta Rp)")):
        _kol = _pola.format(_y)
        if _kol not in KAB:
            KAB[_kol] = pd.Series([DATA_TAHUN["regions"][n][_i]["data"].get(str(_y)) for n in KAB["Daerah"]], dtype=float)
S = st.session_state

def fokus_nama(nama):
    nama = nama if nama in NAMA_WIL else PROVINSI
    if nama!=PROVINSI:
        if S.get("jenis_filter","Semua") not in ("Semua", DATA_TAHUN["types"][nama]):
            S["jenis_filter"]="Semua"
        S["banding_a"]=nama
        if S.get("banding_b")==nama:
            S["banding_b"]=next(n for n in NAMA_WIL if n!=nama)
        S["profil_pilihan"]=nama
    S["fokus"]=nama
    S["stat_sorot"]=nama if nama!=PROVINSI else "Tidak ada"

def atur_periode_2024():
    S.tahun_data="2024"
    dari_periode()

def dari_fokus():
    fokus_nama(S["fokus"])
    dari_periode()

def dari_jenis():
    fokus_nama(PROVINSI)
    S["waktu"]={}

def dari_periode():
    for key in ("waktu","waktu_profil"):
        cfg=S.get(key,{})
        S[key]={k:v for k,v in cfg.items() if k in ("group","view","metric","pair","speed")}

def dari_sumbu():
    if S.stat_x in PETA_TAHUN: S["indikator_peta"]=S.stat_x
    if S.stat_x in PETA_TAHUN and S.stat_y in PETA_TAHUN and S.stat_x!=S.stat_y:
        a,b=PETA_TAHUN.index(S.stat_x),PETA_TAHUN.index(S.stat_y)
        pair=f"{a},{b}"
        S["waktu"]={**S.get("waktu",{}),"pair":pair,"metric":a}

def dari_indikator():
    nama=S["indikator_peta"]
    S["stat_x"]=nama
    if S.get("stat_y",PETA_TAHUN[1])==nama:
        S["stat_y"]=next(n for n in PETA_TAHUN if n!=nama)
    if nama in PETA_TAHUN:
        S["waktu"]={**S.get("waktu",{}),"metric":PETA_TAHUN.index(nama)}

def dari_panel(kunci,profil):
    v=S.get(kunci)
    if not isinstance(v,dict):return
    th=v.get("year")
    if th in TAHUN_AKTIF:S["tahun_data"]=str(int(th))
    nm=v.get("scope")
    if not profil:
        fokus_nama(nm)
    elif nm in NAMA_WIL and nm!=S.get("daerah"):
        buka_daerah(nm)
    cfg={k:v[k] for k in ("view","group","metric","start","end","speed","pair") if k in v}
    if not profil and cfg.get("view")=="map" and cfg.get("metric") in (0,1,2):
        S["indikator_peta"]=PETA_TAHUN[cfg["metric"]]
        dari_indikator()
    if not profil and cfg.get("view")=="scatter" and cfg.get("pair") in ("0,1","2,0","2,1","1,0","0,2","1,2"):
        S["stat_x"],S["stat_y"]=[PETA_TAHUN[int(i)] for i in cfg["pair"].split(",")]
        S["indikator_peta"]=S["stat_x"]
    S["waktu_profil" if profil else "waktu"]=cfg

def klik_grafik(key):
    pts=S.get(key,{}).get("selection",{}).get("points",[])
    if not pts:return
    pt=pts[-1]
    n=pt.get("customdata") or pt.get("y")
    if isinstance(n,list):n=n[0] if n else None
    if n in NAMA_WIL:
        if key.startswith("bar_Sosial & kesejahteraan_IPM "):
            buka_daerah(n)
        else:fokus_nama(n)

SB_PENDEK = {
    "ipm_kab": "Riau Dalam Angka 2025, Tabel 4.6.5", "miskin_kab": "Riau Dalam Angka, Tabel 4.6.2",
    "miskin_kab25": "BPS Riau 2025", "pdrbkap_kab": "Riau Dalam Angka, Tabel 13.2.5",
    "tumbuh_kab": "Riau Dalam Angka 2025, Tabel 13.2.4",
    "tpt_kab": "Riau Dalam Angka 2025, Tabel 3.2.16", "umk": "SK Gubernur Riau (UMK)",
    "penduduk": "BPS, proyeksi penduduk 2025", "kepadatan": "BPS Riau, Tabel 3.1.1",
    "luas": "Riau Dalam Angka 2025, Tabel 1.1.1", "laju": "Riau Dalam Angka 2025, Tabel 3.1.1",
    "sawit_kab": "Riau Dalam Angka 2025, Tabel 5.3.2", "padi_kab": "Riau Dalam Angka 2025, Tabel 5.1.1",
    "wil": "Riau Dalam Angka 2025, Tabel 1.1.2", "desa": "Riau Dalam Angka 2025, Tabel 2.1.2",
}

for _k in ("tahun_data", "indikator_peta", "gaya_peta", "banding_a", "banding_b", "ref_riau", "mode"):
    if _k in st.session_state:
        st.session_state[_k] = st.session_state[_k]

if "_mulai" not in st.session_state:
    st.session_state["_mulai"] = True
    _qd = st.query_params.get("daerah", "")
    st.session_state["daerah"] = _qd if _qd in NAMA_WIL else None
    _qt = st.query_params.get("tahun", "")
    st.session_state["tahun_data"] = _qt if _qt in [str(t) for t in TAHUN_AKTIF] else "Terbaru"
    if st.query_params.get("peta", "") == "3d":
        st.session_state["gaya_peta"] = "3D"
    _qj = st.query_params.get("jelajah", "")
    if _qj in NAMA_WIL and not st.session_state["daerah"]:
        st.session_state["daerah"] = _qj
    st.session_state["mode"] = "Dashboard"


if "fokus" not in S:
    _j=st.query_params.get("jenis","Semua")
    S["jenis_filter"]=_j if _j in ("Semua","Kabupaten","Kota") else "Semua"
    fokus_nama(S.get("daerah"))

def buka_daerah(nm):
    if nm in NAMA_WIL:
        fokus_nama(nm)
        st.session_state["daerah"] = nm
        st.session_state["ganti_daerah"] = nm
        st.query_params["daerah"] = nm


def ke_perbandingan(nm):
    st.session_state["mode"] = "Dashboard"
    st.session_state["bagian"] = "Perbandingan daerah"
    st.session_state["banding_a"] = nm
    st.session_state["banding_b"] = "Pekanbaru" if nm != "Pekanbaru" else "Kuantan Singingi"
    st.session_state["daerah"] = None
    for q in ("daerah", "jelajah", "mode"):
        if q in st.query_params:
            del st.query_params[q]


def _ganti_mode():
    st.session_state["jelajah_awal"] = ""
    st.session_state["daerah"] = None
    for _q in ("daerah", "jelajah", "mode"):
        if _q in st.query_params:
            del st.query_params[_q]


def kembali():
    st.session_state["bagian"] = st.session_state.get("bagian","Ringkasan & peta")
    st.session_state["mode"] = "Dashboard"
    st.session_state["daerah"] = None
    st.session_state["peta_ver"] = st.session_state.get("peta_ver", 0) + 1
    if "daerah" in st.query_params:
        del st.query_params["daerah"]


def _klik_peta(kunci):
    ev = st.session_state.get(kunci)
    try:
        pts = ev["selection"]["points"]
    except (TypeError, KeyError):
        pts = []
    for p_ in pts:
        nm = p_.get("customdata")
        if isinstance(nm, (list, tuple)):
            nm = nm[0] if nm else None
        nm = nm or p_.get("location")
        if nm in NAMA_WIL:
            buka_daerah(nm)
            return


def _buka_dari_kotak(kunci):
    buka_daerah(st.session_state.get(kunci))


def tampil_peta(fig, kunci):
    cb = functools.partial(_klik_peta, kunci)
    try:
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG, theme=None, key=kunci, on_select=cb,
                        selection_mode="points")
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, config=PLOT_CFG, theme=None, key=kunci, on_select=cb,
                        selection_mode="points")


def tautan_daerah(nm, teks=None):
    q = f"?jenis={S.get('jenis_filter','Semua')}&daerah={nm.replace(' ', '%20')}&tema={T['kode']}"
    if st.session_state.get("tahun_data", "Terbaru") != "Terbaru":
        q += f"&tahun={st.session_state['tahun_data']}"
    return f"<a class='buka' href='{q}' target='_self'>{e(teks or nm)}</a>"


def klik_3d(kurva):
    """Peta 3D: klik daerah membuka halamannya (lewat alamat ?daerah=)."""
    import json as _js
    q = f"&tema={T['kode']}&peta=3d&jenis={jenis}"
    if st.session_state.get("tahun_data", "Terbaru") != "Terbaru":
        q += f"&tahun={st.session_state['tahun_data']}"
    peta = _js.dumps({str(k): v for k, v in kurva.items()})
    kode = ("<script>(function(){var P=window.parent,D=P.document,K=" + peta + ",Q=" + _js.dumps(q) + ";"
            "function pasang(){var gds=D.querySelectorAll('.js-plotly-plot');for(var i=0;i<gds.length;i++){var g=gds[i];"
            "if(!g._fullLayout||!g._fullLayout.scene||g._riauKlik)continue;g._riauKlik=1;"
            "g.on('plotly_click',function(ev){var p=ev&&ev.points&&ev.points[0];if(!p)return;var nm=K[String(p.curveNumber)];"
            "if(!nm)return;var a=D.createElement('a');a.href='?daerah='+encodeURIComponent(nm)+Q;a.target='_self';"
            "D.body.appendChild(a);a.click();});"
            "g.on('plotly_hover',function(){g.style.cursor='pointer'});g.on('plotly_unhover',function(){g.style.cursor=''});}}"
            "pasang();setInterval(pasang,700);})();</script>")
    if hasattr(st, "iframe"):
        st.iframe(kode, height=1)
    else:
        components.html(kode, height=0)


def ke_atas(kunci):
    """Gulir ke atas saat berpindah halaman."""
    kode = (f"<script>/*{e(kunci)}*/const d=window.parent.document;"
        "for(const s of d.querySelectorAll('[data-testid=\"stMain\"],section.main,[data-testid=\"stAppViewContainer\"]'))"
        "{try{s.scrollTo(0,0)}catch(x){}};window.parent.scrollTo(0,0);</script>")
    if hasattr(st, "iframe"):
        st.iframe(kode, height=1)
    else:
        components.html(kode, height=0)


# ============================================================================
# 7. Sidebar
# ============================================================================
BAGIAN_LIST = ["Ringkasan & peta", "Perbandingan daerah", "Ekonomi", "Sosial & kesejahteraan",
               "Komoditas", "Analisis statistik", "Data & sumber"]
if st.session_state.get("bagian") not in BAGIAN_LIST:
    st.session_state["bagian"] = BAGIAN_LIST[0]

def navigasi():
    st.session_state["mode"] = "Dashboard"
    st.session_state["daerah"] = None
    st.session_state["jelajah_awal"] = ""
    for q in ("daerah", "jelajah", "mode"):
        if q in st.query_params:
            del st.query_params[q]

def reset_filter():
    fokus_nama(S.get("daerah"))
    S["waktu"]={}
    S["waktu_profil"]={}
    S["ref_riau"]=True
    S["indikator_peta"]=PETA_TAHUN[0]
    S["stat_x"],S["stat_y"]=PETA_TAHUN[:2]
    S["peta_ver"]=S.get("peta_ver",0)+1
    st.session_state["tahun_data"] = "Terbaru"
    st.session_state["jenis_filter"] = "Semua"

# Simpan pilihan lintas halaman, termasuk saat widget tidak terlihat.
for key in ("fokus","stat_sorot","stat_x","stat_y","profil_pilihan","indikator_peta", "gaya_peta", "banding_a", "banding_b", "tahun_data", "jenis_filter"):
    if key in st.session_state:
        st.session_state[key] = st.session_state[key]

def set_theme(name):
    st.session_state["tema"] = name

with st.sidebar:
    st.markdown(f"<div class='sb-kepala'><img src='{LOGO_SRC}' alt='Lambang Riau'/><div><b>Riau</b>"
                "<span>Bumi Lancang Kuning</span></div></div>", unsafe_allow_html=True)
    st.markdown("<div class='rail-section-title'>Jelajah data</div>",unsafe_allow_html=True)
    with st.container(key="rail_nav"):
        BAGIAN = st.radio("Halaman", BAGIAN_LIST, key="bagian", label_visibility="collapsed", on_change=navigasi, width="stretch")
    lingkup_daerah = (BAGIAN in ("Perbandingan daerah","Analisis statistik") or bool(S.get("daerah"))
                     or (BAGIAN=="Ringkasan & peta" and (S.fokus in NAMA_WIL or S.get("jenis_filter")!="Semua"
                         or S.get("waktu",{}).get("view") in ("map","scatter"))))
    periode_tersedia = TAHUN_DAERAH if lingkup_daerah else TAHUN_AKTIF
    _OPSI_TH = ["Terbaru"] + [str(t) for t in reversed(periode_tersedia)]
    if S.tahun_data not in _OPSI_TH:
        S.tahun_data=str(periode_tersedia[-1])
        dari_periode()
        S["info_tahun"]=f"Tahun daerah disesuaikan ke {periode_tersedia[-1]}, periode terakhir IPM dan kemiskinan untuk 12 wilayah."
    st.session_state.setdefault("jenis_filter", "Semua")
    filter_tahun = BAGIAN in ("Perbandingan daerah", "Ringkasan & peta", "Ekonomi", "Sosial & kesejahteraan", "Analisis statistik") or bool(st.session_state.get("daerah"))
    filter_wilayah = BAGIAN in ("Ringkasan & peta", "Ekonomi", "Sosial & kesejahteraan", "Komoditas", "Analisis statistik") and not st.session_state.get("daerah")
    if filter_tahun or filter_wilayah:
        with st.container(key="rail_filters"):
            with st.container(key="rail_filter_header"):
                filter_title, filter_reset = st.columns([1.05, 1], gap="small", vertical_alignment="center")
                filter_title.markdown("<div class='rail-section-title rail-filter-title'>Filter data</div>",unsafe_allow_html=True)
                filter_reset.button("Reset", icon=":material/restart_alt:", on_click=reset_filter,
                                    help="Reset filter ke periode terbaru dan semua wilayah.",
                                    width="stretch",key="rail_reset")
            if filter_tahun:
                st.selectbox("Periode", _OPSI_TH, key="tahun_data", on_change=dari_periode, help="Mengatur seri tahunan yang tersedia; grafik periode tetap menampilkan periode pada judulnya.")
            if filter_wilayah:
                j=st.selectbox("Jenis wilayah", ["Semua","Kabupaten","Kota"], key="jenis_filter",on_change=dari_jenis)
                opsi=[PROVINSI]+[n for n in NAMA_WIL if j=="Semua" or DATA_TAHUN["types"][n]==j]
                st.selectbox("Fokus wilayah",opsi,key="fokus",on_change=dari_fokus,
                    format_func=lambda n, jenis_aktif=j: (("Semua " if BAGIAN=="Komoditas" else "Median ")+jenis_aktif.lower() if n==PROVINSI and jenis_aktif!="Semua" else n),
                    help="Pilih daerah untuk memperbarui ringkasan, tren, dan sorotan pada grafik serta tabel.")
                if S.fokus in NAMA_WIL:
                    st.button("Buka profil",icon=":material/location_on:",key="lihat_fokus",on_click=buka_daerah,args=(S.fokus,),width="stretch")
    jenis = st.session_state["jenis_filter"]
    with st.container(key="rail_theme"):
        st.markdown("<div class='rail-section-title'>Tampilan</div>", unsafe_allow_html=True)
        theme_light,theme_dark=st.columns(2,gap="small")
        theme_light.button("Terang",icon=":material/light_mode:",on_click=set_theme,args=("Terang",),
                           type="primary" if not GELAP else "secondary",width="stretch",key="rail_theme_light")
        theme_dark.button("Gelap",icon=":material/dark_mode:",on_click=set_theme,args=("Gelap",),
                          type="primary" if GELAP else "secondary",width="stretch",key="rail_theme_dark")
    st.markdown("<div class='sb-catatan'>Dashboard independen</div>", unsafe_allow_html=True)

TAHUN = None if st.session_state["tahun_data"] == "Terbaru" else int(st.session_state["tahun_data"])
TH_LOKAL = min(TAHUN or max(TAHUN_DAERAH),max(TAHUN_DAERAH))
if "info_tahun" in S:
    st.caption(S.pop("info_tahun"))
SOROT = S.fokus if S.fokus in NAMA_WIL else None
TH_PDRB=min(TH_LOKAL,int(max(PDRBKAP_KAB.columns)))
TH_TPT=2024 if TH_LOKAL<=2024 else 2025
KOL_TPT=f"TPT Agu {TH_TPT} (%)"
SUM_TPT="tpt25" if TH_TPT==2025 else "tpt_kab"
REF_TPT=DATA_TAHUN["groups"]["social"][2]["data"][str(TH_TPT)]
TH_UMK = 2025 if TAHUN==2025 else 2026
KOL_UMK = f"UMK {TH_UMK} (Rp)"
REF_UMP = round(DATA_TAHUN["groups"]["economy"][2]["data"][str(TH_UMK)]*1e6,2)
DFV = KAB if jenis == "Semua" else KAB[KAB["Jenis"] == jenis]


# ============================================================================
# 8. Halaman daerah
# ============================================================================
INDIKATOR_DAERAH = [
    # (indikator, periode, kolom KAB, arah, des, satuan tampil, kunci sumber, nilai Riau, ket Riau)
    ("Indeks Pembangunan Manusia", "2025", "IPM 2025", "higher", 2, "", "ipm_kab", 76.31, "Riau 2025"),
    ("Penduduk miskin", "Maret 2024", "Kemiskinan 2024 (%)", "lower", 2, "%", "miskin_kab", 6.67, "Riau Maret 2024"),
    ("Penduduk miskin", "Maret 2025", "Kemiskinan 2025 (%)", "lower", 2, "%", "miskin_kab25", 6.16, "Riau Maret 2025"),
    ("PDRB per kapita ADHB", "2024", "PDRB per kapita 2024 (juta Rp)", "higher", 2, " juta", "pdrbkap_kab", 165.35,
     "Riau 2024"),
    ("Pertumbuhan ekonomi (PDRB ADHK)", "2024", "Pertumbuhan PDRB 2024 (%)", "higher", 2, "%", "tumbuh_kab", 3.52,
     "Riau 2024"),
    ("Tingkat pengangguran terbuka", f"Agustus {TH_TPT}", KOL_TPT, "lower", 2, "%", SUM_TPT, REF_TPT, f"Riau Agustus {TH_TPT}"),
    ("Tingkat partisipasi angkatan kerja", "Agustus 2024", "TPAK Agu 2024 (%)", "higher", 2, "%", "tpt_kab", 66.33, "Riau Agustus 2024"),
    ("Upah minimum kab/kota", "2026", "UMK 2026 (Rp)", "higher", 0, "Rp", "umk", 3_780_496, "UMP Riau 2026"),

    ("Kepadatan penduduk", "2025", "Kepadatan (jiwa/km²)", "higher", 1, " jiwa/km²", "kepadatan", 75.73, "Riau 2025"),
    ("Laju pertumbuhan penduduk", "2020–2025", "Laju penduduk 2020–2025 (%/th)", "higher", 2, "%/th", "laju", None,
     ""),
]
URUT_BESAR = {"Kepadatan (jiwa/km²)", "Laju penduduk 2020–2025 (%/th)"}
# Di tabel banding cukup angka terbaru tiap indikator; tahun sebelumnya ada di grafik di bawahnya.
KOLOM_LAMA = {"Kemiskinan 2024 (%)"}
MISKIN_KAB25 = MISKIN_KAB.copy()
MISKIN_KAB25[2025] = KAB.set_index("Daerah").loc[MISKIN_KAB25.index, "Kemiskinan 2025 (%)"]

def indikator_periode():
    for row in INDIKATOR_DAERAH:
        label,per,k,arah,des,sat,sb,ref,ket=row
        if k in KOLOM_LAMA:continue
        if TAHUN==2025 and k=="UMK 2026 (Rp)":
            yield label,"2025","UMK 2025 (Rp)",arah,2,sat,"umk25",REF_UMP,"UMP Riau 2025"
            continue
        if TAHUN:
            if k.startswith("IPM "):
                k,per,ref=f"IPM {TAHUN}",str(TAHUN),IPM_RIAU_TAHUN.get(TAHUN)
            elif k.startswith("Kemiskinan "):
                k,per=f"Kemiskinan Mar {TAHUN} (%)",f"Maret {TAHUN}"
                ref=DATA_TAHUN["groups"]["social"][1]["data"].get(str(TAHUN))
                if TAHUN!=2025:sb="miskin_kab"
            elif k.startswith("PDRB per kapita"):
                k,per,ref=f"PDRB per kapita {TH_PDRB} (juta Rp)",str(TH_PDRB),PDRBKAP_RIAU.get(TH_PDRB)
                if TAHUN!=2025:sb="pdrbkap_kab"
        if k.startswith(("IPM ","Kemiskinan ","PDRB per kapita ")):
            ket=f"Riau {per}"
        yield label,per,k,arah,des,sat,sb,ref,ket

def _nilai(v, des, sat):
    if sat == "Rp":
        return rp(v, des)
    return fmt(v, des, suffix=sat)


def strip_posisi(kol, nm, riau=None, des=2, sat="", w=190, h=24):
    """Garis kecil berisi 12 titik: posisi daerah ini (aksen) di antara 12 kab/kota, garis tegak = Riau."""
    v = KAB[kol].dropna()
    if v.empty or pd.isna(KAB.loc[KAB["Daerah"] == nm, kol].iloc[0]):
        return ""
    lo, hi = v.min(), v.max()
    if riau is not None:
        lo, hi = min(lo, riau), max(hi, riau)
    rng = (hi - lo) or 1

    def X(x):
        return 6 + (x - lo) / rng * (w - 12)
    s = f"<svg width='{w}' height='{h}' viewBox='0 0 {w} {h}'><line x1='6' y1='{h/2}' x2='{w-6}' y2='{h/2}' stroke='{GARIS2}'/>"
    if riau is not None:
        s += f"<line x1='{X(riau):.1f}' y1='3' x2='{X(riau):.1f}' y2='{h-3}' stroke='{PEMBANDING}' stroke-width='1.4' stroke-dasharray='2 2'><title>Riau · {_nilai(riau, des, sat)}</title></line>"
    for d, x in zip(KAB["Daerah"], KAB[kol]):
        if pd.isna(x) or d == nm:
            continue
        s += f"<circle cx='{X(x):.1f}' cy='{h/2}' r='3.8' fill='{NETRAL}' stroke='{TEKS3}' stroke-width='.7'><title>{e(d)} · {_nilai(x, des, sat)}</title></circle>"
    x0 = KAB.loc[KAB["Daerah"] == nm, kol].iloc[0]
    s += f"<circle cx='{X(x0):.1f}' cy='{h/2}' r='5.5' fill='{AKSEN}'><title>{e(nm)} · {_nilai(x0, des, sat)}</title></circle></svg>"
    return s


def pindah_peta_profil():
    pilihan = S.get("denah_daerah")
    if isinstance(pilihan, dict) and pilihan.get("nama") in NAMA_WIL and pilihan["nama"] != S.get("daerah"):
        buka_daerah(pilihan["nama"])


def peta_lokasi(nm, tinggi=316):
    profil=KAB.set_index("Daerah").loc[nm]
    tempat=f"{nm} memiliki luas {fmt(profil['Luas (km²)'],2)} km². "+arti.indikator("Kepadatan",profil["Kepadatan (jiwa/km²)"])+" Angka ini memakai proyeksi penduduk 2025."
    btn=guide.tombol("Lokasi "+nm,f"{nm} ditandai pada peta Provinsi Riau.","Pilih wilayah lain untuk membuka profilnya. Warna membedakan wilayah aktif dari tetangganya.","Menjelaskan posisi relatif wilayah sebelum membandingkan data.","Batas peta disederhanakan. Jangan menggunakannya untuk mengukur luas atau jarak.","Geometri wilayah Indonesia · eppofahmi/geojson-indonesia. Profil wilayah dari BPS.",guide.links("Luas wilayah",True)+guide.links("Penduduk 2025",True),GELAP,tempat)
    st.markdown("<div class='ri-zone ri-anchor ri-map'>"+btn+"</div>",unsafe_allow_html=True)
    PETA_PROFIL(nama=nm, geo=muat_geo(), centers=pusat_geo(), dark=GELAP,
                capitals=dict(zip(KAB["Daerah"], KAB["Ibu kota"])), tinggi=tinggi,
                key="denah_daerah", on_change=pindah_peta_profil)


def tren_daerah(nm, df, riau, des, sat_hover, judul, sub, sumber, tahun_pilih=None):
    th = [int(t) for t in df.columns]
    lo, hi = df.min(axis=0).values, df.max(axis=0).values
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=th + th[::-1], y=list(hi) + list(lo[::-1]), fill="toself", fillcolor=rgba(PEMBANDING, .12),
                             mode="lines", line=dict(width=0), hoverinfo="skip", name="Rentang 12 kab/kota", showlegend=True))
    if riau:
        rx = [t for t in th if t in riau]
        fig.add_trace(go.Scatter(x=rx, y=[riau[t] for t in rx], mode="lines+markers", name="Provinsi Riau",
                                 line=dict(color=PEMBANDING, width=1.8, dash="dash"), marker=dict(size=5),
                                 hovertemplate="Riau %{x}: %{y:,." + str(des) + "f}" + sat_hover + "<extra></extra>"))
    y = df.loc[nm].values
    fig.add_trace(go.Scatter(x=th, y=y, mode="lines+markers+text", name=nm, line=dict(color=AKSEN, width=2.6),
                             marker=dict(size=7, color=AKSEN),
                             text=[fmt(v, des) if k in (0, len(y) - 1) else "" for k, v in enumerate(y)],
                             textposition="top center", textfont=dict(color=TEKS, size=11), cliponaxis=False,
                             hovertemplate=f"<b>{nm}</b> %{{x}}: %{{y:,.{des}f}}{sat_hover}<extra></extra>"))
    if tahun_pilih and tahun_pilih in th:
        fig.add_vline(x=tahun_pilih, line_color=GARIS2, line_width=1, line_dash="dot")
    gaya(fig, 280, legenda=True)
    fig.update_xaxes(dtick=1, tickformat="d", showgrid=False)
    lo_all, hi_all = min(lo), max(hi)
    pad = (hi_all - lo_all) * 0.12
    fig.update_yaxes(range=[lo_all - pad, hi_all + pad * 1.6])
    grafik(judul, sub, fig, sumber)


def _sb_pendek(sb):
    return "Riau Dalam Angka 2025, Tabel " + sb.split("Tabel ")[1].split(" ")[0] if "Tabel " in sb else e(sb)


IKON_WILAYAH = {
    "Kuantan Singingi": "Pacu Jalur",
    "Indragiri Hulu": "Taman Nasional Bukit Tigapuluh",
    "Indragiri Hilir": "Kebun kelapa Tembilahan",
    "Pelalawan": "Gelombang Bono",
    "Siak": "Istana Siak Sri Indrapura",
    "Kampar": "Candi Muara Takus",
    "Rokan Hulu": "Istana Rokan",
    "Bengkalis": "Pantai Pulau Rupat",
    "Rokan Hilir": "Tongkang Bagansiapiapi",
    "Kepulauan Meranti": "Pesisir Selatpanjang",
    "Pekanbaru": "Masjid Raya An-Nur",
    "Dumai": "Pelabuhan Dumai",
}


@st.cache_data(show_spinner=False)
def aset_profil(nama, tema):
    aset = Path(__file__).parent / "aset"
    slug = nama.lower().replace(" ", "-")
    lambang = next((aset / "lambang").glob(slug + ".*"))
    mime = "jpeg" if lambang.suffix.lower() == ".jpg" else "png"
    panorama = aset / ("siak_" + tema + ".svg") if nama == "Siak" else (
        aset / "panorama" / f"{slug}_{tema}.svg")
    def data_uri(path, tipe):
        return "data:image/" + tipe + ";base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    return data_uri(lambang, mime), data_uri(panorama, "svg+xml")


def halaman_daerah(nm):
    r = KAB[KAB["Daerah"] == nm].iloc[0]
    i = r.name
    ke_atas("atas-" + nm)
    tombol_balik="← Kembali ke ringkasan" if BAGIAN=="Ringkasan & peta" else "← Kembali ke "+BAGIAN.lower()
    a1, a2, a3 = st.columns([1.6,1.1,.8],gap="small",vertical_alignment="center")
    a1.button(tombol_balik, on_click=kembali, key="kembali_atas")
    a3.button("Bandingkan",icon=":material/compare_arrows:",width="stretch", on_click=ke_perbandingan, args=(nm,), key="banding_atas", type="primary")
    with a2:
        if st.session_state.get("ganti_daerah") != nm:
            st.session_state["ganti_daerah"] = nm
        st.selectbox("Pindah ke daerah lain", NAMA_WIL, key="ganti_daerah",
                     on_change=functools.partial(_buka_dari_kotak, "ganti_daerah"), label_visibility="collapsed")
    jenis_ = "Kota" if r["Jenis"] == "Kota" else "Kabupaten"
    jul = r["Julukan"] if r["Julukan"] != "n/a" else ""
    lambang, panorama = aset_profil(nm, _TM)
    ikon = IKON_WILAYAH[nm]
    nama_penuh = e(r["Nama lengkap"])
    st.markdown(f"""<header class="profil-riau siak-{_TM}" data-kode="{KODE_BPS[nm]}" aria-label="{nama_penuh}">
      <div class="profil-visual" role="img" aria-label="Ilustrasi {e(ikon)}" style="background-image:url('{panorama}')"></div>
      <div class="profil-teks">
        <img class="profil-lambang" src="{lambang}" alt="Lambang {nama_penuh}"/>
        <div class="profil-identitas">
          <div class="profil-jenis">{jenis_} · Riau · BPS {KODE_BPS[nm]}</div>
          <div class="profil-nama" role="heading" aria-level="1" aria-label="{nama_penuh}">{e(nm)}</div>
          <div class="profil-julukan">{e(jul)}</div>
        </div>
      </div>
      <span class="profil-ikon">{e(ikon)}</span>
    </header>""", unsafe_allow_html=True)

    # ---- fakta wilayah + peta lokasi
    k1, k2 = st.columns([1.38, 1], gap="medium")
    pl = r["Luas (km²)"] / PROV["luas_km2"] * 100
    pp = r["Penduduk 2025"] / PROV["penduduk_2025"] * 100
    rk_l = int(peringkat("Luas (km²)", "higher")[i])
    rk_p = int(peringkat("Penduduk 2025", "higher")[i])

    def sel(lbl, val, ket="", sb=""):
        return f"<div class='ada-tip'><div class='l'>{lbl}</div><div class='v'>{val}</div><div class='k'>{ket}</div>{tip(sb)}</div>"

    pulau = "—" if pd.isna(r["Pulau"]) else fmt(r["Pulau"])
    jarak = "–" if nm == "Pekanbaru" else ("n/a" if pd.isna(r["Jarak ke Pekanbaru (km)"]) else fmt(r["Jarak ke Pekanbaru (km)"], suffix=" km"))
    grid = (sel("Ibu kota", e(r["Ibu kota"]), "", "BPS")
            + sel("Luas wilayah", fmt(r["Luas (km²)"], 2, suffix=" km²"), f"{fmt(pl, 1)}% luas Riau · terluas ke-{rk_l}", SB["luas"])
            + sel("Proyeksi penduduk 2025", fmt(r["Penduduk 2025"], suffix=" jiwa"), f"{fmt(pp, 1)}% penduduk Riau · ke-{rk_p} terbanyak", SB["penduduk"])
            + sel("Penduduk 2020 (Sensus)", fmt(r["Penduduk 2020"], suffix=" jiwa"),
                  f"laju {fmt(r['Laju penduduk 2020–2025 (%/th)'], 2)}% per tahun sampai 2025", SB["laju"])
            + sel("Kepadatan 2025", fmt(r["Kepadatan (jiwa/km²)"], 2, suffix=" jiwa/km²"), "Riau 75,7 jiwa/km²", SB["kepadatan"])
            + sel("Kecamatan 2025", fmt(r["Kecamatan"]), f"{fmt(r['Kelurahan'])} kelurahan, {fmt(r['Desa'])} desa",
                  SB["adm"])
            + sel("Desa dan kelurahan 2024", fmt(r["Desa+Kelurahan 2024"]), "", f"{_RDA25}, Tabel 2.1.2")
            + sel("Jumlah pulau 2024", pulau, "Rumah Data Riau", SB["pulau"])
            + sel("Jarak ke Pekanbaru", jarak, f"tinggi wilayah {fmt(r['Tinggi (mdpl)'])} mdpl", f"{_RDA25}, Tabel 1.1.2"))
    k1.markdown(f"<div class='det-grid'>{grid}</div>", unsafe_allow_html=True)
    with k2:
        peta_lokasi(nm, 316)
    with st.expander("Tentang wilayah", expanded=False):
        st.write(KAB_CERITA.get(nm, ""))

    # ---- tabel indikator
    seksi("Indikator utama")
    if TH_LOKAL==2025:catatan_pdrb()
    st.markdown(f"""<div class="posisi-key"><span style="color:{AKSEN}">●</span> {e(nm)}
       <span style="color:{TEKS3}">○</span> Daerah lain
       <b style="border-left:2px dashed {PEMBANDING}"></b> Riau
       <span class="posisi-note">Makin ke kanan, nilainya makin tinggi</span></div>""",unsafe_allow_html=True)
    detail_catatan("Cara baca peringkat", "Misalnya, peringkat 7/12 berarti ada enam daerah yang mendahului daerah ini. Untuk IPM, enam daerah itu memiliki skor lebih tinggi. Untuk kemiskinan, enam daerah itu memiliki persentase lebih rendah. IPM dan kemiskinan mengikuti tahun pilihan. PDRB per kapita daerah tersedia sampai 2024. Peringkat profil mencakup seluruh daerah dengan data. Kemiskinan dan pengangguran diurutkan dari nilai terendah. Indikator lain dari tertinggi. Nilai sama mendapat peringkat sama. Tanda – berarti pembanding atau data belum tersedia.")
    baris = []
    for ind, per, kol, arah, des, sat, kunci, riau, ket in indikator_periode():
        v = r[kol]
        if pd.isna(v):
            nilai, rk = "n/a", "–"
        else:
            nilai = _nilai(v, des, sat)
            rk_n = int(peringkat(kol, 'higher' if kol in URUT_BESAR else arah)[i])
            urutan="Terendah" if arah=="lower" else "Tertinggi"
            rk=f"<span class='posisi-urut'>{urutan} ke-{rk_n}</span><span class='per'>dari {KAB[kol].count()} daerah</span>"
        rv = "–" if riau is None else _nilai(riau, des, sat)
        baris.append(f"<tr><td class='ada-tip'><span class='ind'>{ind}</span><span class='per'>{per}</span>{tip(SB[kunci])}</td>"
                     f"<td class='n'><b>{nilai}</b></td><td class='n'>{rk}</td><td>{strip_posisi(kol, nm, riau, des, sat)}</td>"
                     f"<td class='n r'>{rv}</td></tr>")
    st.markdown("<div class='tbl-wrap'><table class='tbl tbl-ind'><thead><tr><th>Indikator</th>"
                f"<th class='n'>{e(nm)}</th><th class='n'>Peringkat</th><th>Posisi di antara 12 daerah</th>"
                "<th class='n'>Provinsi Riau</th></tr></thead><tbody>"
                + "".join(baris) + "</tbody></table></div>", unsafe_allow_html=True)
    detail_catatan("Sumber indikator", "<br>".join(f"<b>{e(ind)} · {e(per)}</b> — {e(SB[kunci])}" for ind,per,kol,arah,des,sat,kunci,riau,ket in indikator_periode()))

    # ---- tren
    TP = None if st.session_state.get("tahun_data", "Terbaru") == "Terbaru" else int(st.session_state["tahun_data"])
    seksi("Tren")
    with st.expander("Putar timeline wilayah", expanded=False):
        tampil_timeline(region=nm, year=TP)
    with st.container(border=True, key="composition_profil_tren"):
        t1 = st.container()
        t2, t3 = st.columns([1.12, 1], gap="medium")
        with t1:
            tren_daerah(nm, IPM_KAB, IPM_RIAU_TAHUN, 2, "", "Indeks Pembangunan Manusia", "2020–2025, indeks",
                        SB["ipm_kab"], TP)
        with t2:
            _mk = MISKIN_KAB.copy()
            _mk[2025] = KAB.set_index("Daerah").loc[_mk.index, "Kemiskinan 2025 (%)"]
            tren_daerah(nm, _mk, MISKIN_MAR_RIAU, 2, "%", "Penduduk miskin",
                        "Maret 2020–2025, persen penduduk", SB["miskin_kab"] + "; 2025: " + SB["miskin_kab25"], TP)
        with t3:
            _pk = PDRBKAP_KAB.copy()
            tren_daerah(nm, _pk, PDRBKAP_RIAU, 2, " juta", "PDRB per kapita ADHB",
                        "2020–2024, juta rupiah per orang", SB["pdrbkap_kab"], TH_PDRB)

    ipm0, ipm1 = IPM_KAB.loc[nm].iloc[0], IPM_KAB.loc[nm].iloc[-1]
    m0, m1 = _mk.loc[nm].iloc[0], _mk.loc[nm].iloc[-1]
    p0, p1 = _pk.loc[nm].iloc[0], _pk.loc[nm].iloc[-1]
    ringkas_angka([
        ("IPM · 2020–2025", f"{fmt(ipm0,2)} → {fmt(ipm1,2)}", "Indeks"),
        ("Kemiskinan · 2020–2025", f"{fmt(m0,2)}% → {fmt(m1,2)}%", "Persen penduduk"),
        ("PDRB per kapita · 2020–2024", tanda((p1 / p0 - 1) * 100, 1, "%"), "ADHB · 2024 sangat sementara"),
    ])

    # ---- komoditas
    seksi("Komoditas pertanian 2024", "Porsi dan peringkat memakai wilayah dengan nilai tercatat. Untuk sagu ada 5 wilayah.")
    kom = [("Kelapa sawit rakyat, luas", "Sawit luas 2024 (ha)", "ha", f"{_RDA25}, Tabel 5.3.1"),
           ("Kelapa sawit rakyat, produksi", "Sawit produksi 2024 (ton)", "ton", SB["sawit_kab"]),
           ("Kelapa rakyat, luas", "Kelapa luas 2024 (ha)", "ha", f"{_RDA25}, Tabel 5.3.1"),
           ("Kelapa rakyat, produksi", "Kelapa produksi 2024 (ton)", "ton", SB["sawit_kab"]),
           ("Karet rakyat, produksi", "Karet produksi 2024 (ton)", "ton", SB["sawit_kab"]),
           ("Padi, luas panen", "Padi luas panen 2024 (ha)", "ha", SB["padi_kab"]),
           ("Padi, produksi", "Padi produksi 2024 (ton)", "ton GKG", SB["padi_kab"])]
    kom.append(("Sagu rakyat, produksi","Sagu rakyat 2024 (ton)","ton",SB["sagu"]))
    bk = []
    for lbl, kol, sat, sb in kom:
        v = r[kol]
        tot = KAB[kol].sum()
        if pd.isna(v):
            bk.append(f"<tr><td class='ada-tip'>{lbl}{tip(sb)}</td><td class='n'>—</td><td class='n'>–</td><td class='n'>–</td><td></td></tr>")
            continue
        por = v / tot * 100 if tot else 0
        rk = int(peringkat(kol, "higher")[i])
        bar = (f"<div style='background:var(--panel2);border-radius:3px;height:8px;width:140px'>"
               f"<div style='background:{AKSEN};height:8px;border-radius:3px;width:{min(por, 100) * 1.4:.0f}px'></div></div>")
        bk.append(f"<tr><td class='ada-tip'>{lbl}{tip(sb)}</td><td class='n'><b>{fmt(v, 0)}</b> {sat}</td>"
                  f"<td class='n'>{fmt(por, 1)}%</td><td class='n'><span class='rk'>{rk}</span><span class='rk-dari'>/{KAB[kol].count()}</span></td>"
                  f"<td>{bar}</td></tr>")
    st.markdown("<div class='tbl-wrap'><table class='tbl'><thead><tr><th>Komoditas</th><th class='n'>Nilai</th>"
                "<th class='n'>Porsi</th><th class='n'>Urutan</th><th></th></tr></thead><tbody>"
                + "".join(bk) + "</tbody></table></div>", unsafe_allow_html=True)

    # ---- budaya bersumber + daerah kembaran
    b1, b2 = st.columns([1.5, 1], gap="large")
    with b1:
        with st.container(border=True,key="profil_budaya"):
            st.markdown(f"<div class='culture-heading'><span>Dikenal dengan</span></div>", unsafe_allow_html=True)
            if BUDAYA.get(nm):
                for judul, isi, sbr, url in BUDAYA[nm]:
                    tautan = f"<a href='{e(url)}' target='_blank' rel='noopener noreferrer'>{e(sbr)}</a>" if url else e(sbr)
                    st.markdown(f"<div class='ciri'><b>{e(judul)}</b><span>{e(isi)}</span>"
                                f"<em class='ciri-sb'>Sumber: {tautan}</em></div>", unsafe_allow_html=True)
            else:
                catatan("Belum ada isi budaya yang sumbernya sudah kami cek.")
    with b2:
        with st.container(border=True,key="profil_kembar"):
            kb = kembaran(nm)
            st.markdown("<div class='culture-heading'><span>Daerah kembaran</span></div>",unsafe_allow_html=True)
            baris_k = "".join(f"<tr><td>{e(x['label'])}</td><td>{e(x['a'])}</td><td>{e(x['b'])}</td></tr>"
                              for x in kb["mirip"])
            st.markdown(f"<div class='ciri kembar-k'><span>Paling mirip dari {kb['n']} indikator ekonomi dan sosial</span>"
                        f"<b class='kb-nama'>{tautan_daerah(kb['nama'])}</b>"
                        f"<table class='kb-t'><tr><th></th><th>{e(nm)}</th><th>{e(kb['nama'])}</th></tr>{baris_k}"
                        f"<tr class='kb-beda'><td>{e(kb['beda']['label'])} (paling beda)</td><td>{e(kb['beda']['a'])}</td>"
                        f"<td>{e(kb['beda']['b'])}</td></tr></table></div>", unsafe_allow_html=True)

    # ---- unduh + kembali
    seksi("Unduh data daerah ini")
    tk = tabel_kabupaten()
    baris_d = tk[tk["Kabupaten/Kota"] == r["Nama lengkap"]].iloc[0]
    kk = keterangan_kolom().set_index("Kolom")
    satu = pd.DataFrame({"Kolom": tk.columns, "Nilai": baris_d.values,
                         "Satuan": [kk.loc[c, "Satuan"] for c in tk.columns],
                         "Periode": [kk.loc[c, "Periode"] for c in tk.columns],
                         "Sumber": [kk.loc[c, "Sumber (tabel dan edisi)"] for c in tk.columns]})
    b1, b2, _ = st.columns([1, 1, 2])
    b1.download_button(f"Unduh CSV {nm}", csv_bytes(satu), f"data_{nm.lower().replace(' ', '_')}.csv", "text/csv",
                       key="unduh_daerah")
    b2.button(tombol_balik, on_click=kembali, key="kembali_bawah")


def tampil_timeline(region="Provinsi Riau", year=None):
    profil=bool(S.get("daerah"))
    key="panel_profil" if profil else "panel_utama"
    cfg=dict(S.get("waktu_profil" if profil else "waktu",{}))
    if not profil and S.get("indikator_peta") in PETA_TAHUN:
        cfg["metric"]=PETA_TAHUN.index(S.indikator_peta)
    if year==2026 and cfg.get("group")=="economy" and not profil and cfg.get("view","trend")=="trend":
        st.caption("Tren ekonomi memakai tahun penuh 2020–2025. Angka pertumbuhan 2026 di atas masih triwulanan.")
    kode=html_timeline(dark=GELAP,region=region,year=year,state=cfg,profile=profil,
                       allowed=list(DFV["Daerah"]) if jenis!="Semua" and not profil else None)
    PANEL_WAKTU(content=kode, height=485, key=key, on_change=functools.partial(dari_panel,key,profil))


def kaki():
    st.markdown("<footer class='atlas-footer'><span>Riau · Dashboard statistik</span>"
                "<details><summary>Tentang data</summary><p>Dashboard independen, bukan situs resmi Pemerintah Provinsi Riau. Angka dari BPS, Bank Indonesia, SK Gubernur Riau, SKK Migas dan Kementerian Pertanian. Daftar sumber ada di menu Data & sumber.</p></details></footer>", unsafe_allow_html=True)


def catatan_pdrb():
    st.markdown("<div class='audit-note'><b>PDRB per kapita daerah · 2024</b> Data terakhir untuk 12 daerah di Tabel 13.2.5 BPS. Angka sangat sementara.</div>",unsafe_allow_html=True)

if st.session_state.get("daerah") in NAMA_WIL:
    halaman_daerah(st.session_state["daerah"])
    kaki()
    st.stop()


# ============================================================================
# 9. Halaman ringkasan: kepala, tahun, kartu angka
# ============================================================================
n_kab = int((KAB["Jenis"] == "Kabupaten").sum())
n_kota = int((KAB["Jenis"] == "Kota").sum())
if BAGIAN == "Ringkasan & peta":
    # Fakta administratif memakai cakupan yang sama dengan indikator.
    cakupan = DFV.loc[DFV.Daerah==SOROT] if SOROT else DFV
    prov = not SOROT and jenis=="Semua"
    pusat, label_pusat = ("Pekanbaru","Ibu kota") if prov else ((cakupan.iloc[0]["Ibu kota"],"Pusat wilayah") if SOROT else (jenis,"Jenis wilayah"))
    luas = PROV["luas_km2"] if prov else cakupan["Luas (km²)"].sum()
    pend = PROV["penduduk_2025"] if prov else cakupan["Penduduk 2025"].sum()
    jumlah, label_jumlah = (f"{n_kab} / {n_kota}","Kabupaten / kota") if prov else ((KODE_BPS[SOROT],"Kode BPS") if SOROT else (len(cakupan),"Jumlah wilayah"))
    populasi = fmt(pend/1e6,2)+" <small>juta jiwa</small>" if prov else fmt(pend)+" <small>jiwa</small>"
    lanskap = Path(__file__).parent / "aset" / f"siak_{_TM}.svg"
    siak_src = "data:image/svg+xml;base64," + base64.b64encode(lanskap.read_bytes()).decode()
    ikon_fakta = [
        "M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0 M15 10a3 3 0 1 1-6 0a3 3 0 1 1 6 0",
        "M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15",
        "M14 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M2 20v-1a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v1 M17 4a4 4 0 0 1 0 8 M19 14q3 1 3 6",
        "M2 21h20M4 21V5l9-3v19M13 9l7 1v11M8 8h1M8 12h1M8 16h1M16 14h1M16 17h1",
        "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
        "M2 11L12 3l10 8M5 9v12h14V9M10 21v-7h4v7",
    ]
    def fakta(i, angka, label):
        icon=f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{ikon_fakta[i]}"/></svg>'
        return f'<div>{icon}<strong>{angka}</strong><span>{e(label)}</span></div>'
    st.markdown(f"""<header class="siak-head siak-{_TM}">
      <div class="siak-art" aria-hidden="true" style="background-image:url('{siak_src}')"></div>
      <div class="siak-copy">
        <div class="judul-riau" role="heading" aria-level="1">Riau <em>dalam</em> <span>Angka</span></div>
      </div>
    </header>
    <div class="atlas-facts">
      {fakta(0,e(pusat),label_pusat)}
      {fakta(1,fmt(luas,0)+" <small>km²</small>","Luas wilayah")}
      {fakta(2,populasi,"Proyeksi penduduk 2025")}
      {fakta(3,jumlah,label_jumlah)}
      {fakta(4,fmt(cakupan["Kecamatan"].sum()),"Kecamatan")}
      {fakta(5,fmt(cakupan["Kelurahan"].sum())+" / "+fmt(cakupan["Desa"].sum()),"Kelurahan / desa")}
    </div>""", unsafe_allow_html=True)
    st.markdown(f"<div class='measure-head'><div class='measure-title' role='heading' aria-level='2'>{e(SOROT or ('Median '+jenis.lower() if jenis!='Semua' else 'Indikator strategis'))}</div><span>{TAHUN if TAHUN else 'Periode terbaru'}</span></div>", unsafe_allow_html=True)
else:
    st.markdown(f"<header class='atlas-mast inner'><div class='mast-title'><div class='atlas-title' role='heading' aria-level='1'>{e(BAGIAN)}</div></div><div class='mast-right'><span>Provinsi Riau</span></div></header>", unsafe_allow_html=True)
    if SOROT and BAGIAN in ("Ekonomi","Komoditas"):
        pilih=KAB.set_index("Daerah").loc[SOROT]
        if BAGIAN=="Komoditas":
            items=[(n,fmt(pilih[k],0,suffix=" ton"),f"{SOROT} · 2024") for n,k in [("Sawit","Sawit produksi 2024 (ton)"),("Kelapa","Kelapa produksi 2024 (ton)"),("Padi","Padi produksi 2024 (ton)")]]
        else:
            items=[]
            for m in DATA_TAHUN["regions"][SOROT]:
                y=min(TH_LOKAL,max(map(int,m["data"])))
                items.append((m["title"],fmt(m["data"].get(str(y)),m["precision"],suffix=" "+m["unit"]),f"{SOROT} · {y}"))
        if BAGIAN=="Ekonomi":ringkas_angka(items)


KPI_HTML = []
KPI_SOURCES = []
c = [None] * 6
if BAGIAN == "Ringkasan & peta":
    lokal = SOROT or jenis != "Semua"
    urutan_indikator = (0,1,2,3,4,5)
    def tahunan(m, judul, arah, bulan="", uang=False):
        data = {int(k):v for k,v in m["data"].items()}
        tahun = min(TAHUN or max(data),max(t for t,v in data.items() if v is not None))
        th = list(range(min(data),max(data)+1))
        v = data.get(tahun)
        v0 = data.get(tahun-1)
        nilai=fmt(v,m["precision"],prefix="Rp" if uang else "",suffix=" jt" if uang else "%" if m["unit"]=="%" else "")
        note = (ubah(v,v0,arah,persen=uang) + f" vs {tahun-1}") if v is not None and v0 is not None else ("Tidak tersedia" if v is None else "Awal seri")
        kpi(None,judul,nilai,f"{bulan}{tahun} · {note}",[data.get(t) for t in th],m["source"],
            th.index(tahun) if tahun in th else None)

    if lokal:
        wilayah = {n:DATA_TAHUN["regions"][n] for n in DFV.Daerah}
        seri = wilayah[SOROT] if SOROT else ringkasan_kelompok(wilayah)
        tahunan(seri[0],"IPM","higher")
        tahunan(seri[1],"Penduduk miskin","lower","Mar ")
        tahunan(seri[2],"PDRB per kapita","neutral",uang=True)
        for judul,kolom,periode,asal,arah,ref in [
            ("Pengangguran terbuka",KOL_TPT,f"Agu {TH_TPT}",SUM_TPT,"lower",REF_TPT),
            ("Pertumbuhan ekonomi","Pertumbuhan PDRB 2024 (%)","2024","tumbuh_kab","higher",3.52),
            ("Upah minimum",KOL_UMK,str(TH_UMK),"umk25" if TH_UMK==2025 else "umk","neutral",REF_UMP)]:
            v=DFV.loc[DFV.Daerah==SOROT,kolom].iloc[0] if SOROT else DFV[kolom].median()
            uang=asal.startswith("umk")
            pembanding="UMP" if uang else "Riau"
            nilai=fmt(v/1e6,2,prefix="Rp",suffix=" jt") if uang else fmt(v,2,suffix="%")
            diff=ubah(v,ref,arah,persen=uang) or "Setara"
            kpi(None,judul,nilai,f"{periode} · {diff} vs {pembanding}",[],SB[asal],angka=v/1e6 if uang else v)
            # Dua batang membandingkan nilai wilayah dan Riau pada periode yang sama.
            limit=max(abs(v),abs(ref),.001)
            if pd.notna(v):
                bars=f"<div class='mini-pair' title='Wilayah {fmt(v,0 if uang else 2)} · {pembanding} {fmt(ref,0 if uang else 2)}'><i style='width:{100*abs(v)/limit:.2f}%'></i><i style='width:{100*abs(ref)/limit:.2f}%'></i></div>"
                KPI_HTML[-1]=KPI_HTML[-1].replace(sparkline([],h=36),bars)
        KPI_SOURCES.append("Batang berwarna menunjukkan nilai wilayah, batang abu-abu menunjukkan Riau. Periode tetap tercantum di tiap kartu. Median dihitung dari wilayah dengan data tersedia.")
    elif TAHUN:
        social,eko=DATA_TAHUN["groups"]["social"],DATA_TAHUN["groups"]["economy"]
        if str(TAHUN) in eko[0]["data"]:
            tahunan(eko[0],"Pertumbuhan ekonomi","higher")
        else:
            tw=GROWTH.iloc[-1]
            kpi(None,"Pertumbuhan ekonomi",fmt(tw.Riau,2,suffix="%"),f"{tw.Triwulan} · y-on-y",GROWTH.Riau.tolist(),"BPS Riau · PDRB triwulanan, bukan setahun penuh")
        tahunan(social[0],"IPM","higher")
        if str(TAHUN) in eko[1]["data"]:
            tahunan(eko[1],"PDRB per kapita","neutral",uang=True)
        else:
            kpi(None,"Inflasi tahunan",fmt(INFLASI.Riau.iloc[-1],2,suffix="%"),str(INFLASI.Periode.iloc[-1]),INFLASI.Riau.tolist(),"BPS Riau · Inflasi tahunan")
        tahunan(social[1],"Penduduk miskin","lower","Mar ")
        tahunan(social[2],"Pengangguran terbuka","lower","Agu ")
        tahunan(eko[2],"Upah minimum provinsi","neutral",uang=True)
    else:
        social,eko=DATA_TAHUN["groups"]["social"],DATA_TAHUN["groups"]["economy"]
        terbaru=GROWTH.iloc[-1]
        sebelumnya=GROWTH.iloc[-5]["Riau"] if len(GROWTH)>4 else None
        kpi(None,"Pertumbuhan ekonomi",fmt(terbaru.Riau,2,suffix="%"),
            f"{terbaru.Triwulan} · {ubah(terbaru.Riau,sebelumnya,'higher')} vs {GROWTH.iloc[-5].Triwulan}",
            GROWTH.Riau.tolist(),"BPS Riau · Pertumbuhan ekonomi triwulanan, y-on-y")
        tahunan(social[0],"IPM","higher")
        kpi(None,"Inflasi tahunan",fmt(INFLASI.Riau.iloc[-1],2,suffix="%"),
            f"{INFLASI.Periode.iloc[-1]} · sasaran 2,5 ± 1%",INFLASI.Riau.tolist(),"BPS Riau · Inflasi tahunan")
        tahunan(social[1],"Penduduk miskin","lower","Mar ")
        tahunan(social[2],"Pengangguran terbuka","lower","Agu ")
        tahunan(eko[2],"Upah minimum provinsi","neutral",uang=True)
    kartu_indikator = []
    for pos, i in enumerate(urutan_indikator):
        kelas = "concept-metric ada-tip hero" if pos < 2 else "concept-metric ada-tip"
        kartu_indikator.append(KPI_HTML[i].replace("class='kpi ada-tip'", f"class='{kelas} ri-zone'", 1))
    st.markdown("<div class='concept-wrap'><div class='concept-layout concept-b'>" +
                "".join(kartu_indikator) + "</div></div>", unsafe_allow_html=True)
    tab_tren, tab_peta, tab_tabel = st.tabs(["Tren indikator", "Peta & peringkat", "Tabel daerah"])
    with tab_tren:
        if lokal and TH_LOKAL==2025:catatan_pdrb()
        tampil_timeline(region=S.fokus,year=TAHUN)


# ============================================================================
# 10. Indikator peta per kab/kota
# ============================================================================
INDIKATOR = {
    # nama: (kolom terbaru, desimal, satuan, kunci sumber, label terbaru, pola kolom tahunan, kunci sumber tahunan)
    "Indeks Pembangunan Manusia": ("IPM 2025", 2, "", "ipm_kab", "IPM 2025", "IPM {}", "ipm_kab"),
    "Penduduk miskin (%)": ("Kemiskinan 2025 (%)", 2, "%", "miskin_kab25", "Penduduk miskin 2025",
                            "Kemiskinan Mar {} (%)", "miskin_kab"),
    "PDRB per kapita (juta Rp)": ("PDRB per kapita 2024 (juta Rp)", 2, " jt", "pdrbkap_kab", "PDRB per kapita 2024",
                                  "PDRB per kapita {} (juta Rp)", "pdrbkap_kab"),
    "Pengangguran terbuka (%)": (KOL_TPT, 2, "%", SUM_TPT, f"TPT Agustus {TH_TPT}", None, None),
    "Pertumbuhan ekonomi 2024 (%)": ("Pertumbuhan PDRB 2024 (%)", 2, "%", "tumbuh_kab", "Pertumbuhan PDRB 2024",
                                     None, None),
    "Upah minimum (Rp)": (KOL_UMK, 0, "Rp", "umk25" if TH_UMK==2025 else "umk", f"UMK {TH_UMK}", None, None),
    "Proyeksi penduduk 2025 (jiwa)": ("Penduduk 2025", 0, "", "penduduk", "Proyeksi penduduk 2025", None, None),
    "Kepadatan (jiwa/km²)": ("Kepadatan (jiwa/km²)", 1, "", "kepadatan", "Kepadatan 2025 (jiwa/km²)", None, None),
}
_LABEL_TH = {"Indeks Pembangunan Manusia": "IPM {}", "Penduduk miskin (%)": "Penduduk miskin Maret {}",
             "PDRB per kapita (juta Rp)": "PDRB per kapita {}"}


def indikator_aktif(nama):
    kol, des, sat, sb, lab, pola, sb_t = INDIKATOR[nama]
    if nama==PETA_TAHUN[2]:return pola.format(TH_PDRB),des,sat,SB[sb_t],_LABEL_TH[nama].format(TH_PDRB),True
    if TAHUN and pola:
        if TH_LOKAL==2025:sb_t=sb
        return pola.format(TH_LOKAL), des, sat, SB[sb_t], _LABEL_TH[nama].format(TH_LOKAL), True
    return kol, des, sat, SB[sb], lab, pola is not None


def fv(v, des, sat):
    return rp(v) if sat == "Rp" else fmt(v, des, suffix=sat)


# ---------------------------------------------------------------- PETA -----
if BAGIAN == "Ringkasan & peta":
    with tab_peta:
        with st.container(border=True, key="panel_peta"):
            p0, p1, p2 = st.columns([1.12, 1.45, 1.10], gap="small", vertical_alignment="center")
            p0.markdown("<div class='map-heading'>Peta indikator</div><div class='map-sub'>Klik wilayah untuk profil · filter utama</div>", unsafe_allow_html=True)
            indikator_peta = p1.selectbox("Indikator", list(INDIKATOR.keys()), key="indikator_peta",on_change=dari_indikator)
            gaya_peta = p2.radio("Tampilan", ["Datar", "3D", "Peta jalan"], horizontal=True, key="gaya_peta",
                                 help="Datar dan 3D bisa diklik untuk membuka halaman daerah. Tinggi pada 3D = jumlah penduduk. "
                                      "Peta jalan perlu internet.")
            kol, des, sat, SUMBER_IND, LABEL_IND, IKUT_TAHUN = indikator_aktif(indikator_peta)
            if TAHUN and not IKUT_TAHUN:
                catatan(f"{LABEL_IND} · periode tetap; filter {TAHUN} tidak berlaku untuk indikator ini.")
            if TH_LOKAL==2025 and indikator_peta==PETA_TAHUN[2]:catatan_pdrb()
            if IKUT_TAHUN and TAHUN and TH_LOKAL!=TAHUN and indikator_peta!=PETA_TAHUN[2]:
                st.caption(f"Peta daerah memakai {TH_LOKAL}. Angka {TAHUN} belum lengkap untuk 12 daerah.")
            SEMUA_NA = bool(KAB[kol].isna().all())
            if SEMUA_NA:
                catatan(f"{LABEL_IND} per kabupaten/kota tidak tersedia untuk tahun ini.")
            VER = st.session_state.get("peta_ver", 0)
            GEO = muat_geo()
            rec = {r["Daerah"]: r for _, r in DFV.iterrows()}
            v_all = DFV[kol].dropna()
            lo_, hi_ = (0, 1) if v_all.empty else (v_all.min(), v_all.max())
            judul_cb = LABEL_IND
            _SB_H = f"<br><span style='font-size:11px;opacity:.75'>Sumber: {SUMBER_IND}</span>"

            def _t(v):
                return (v - lo_) / (hi_ - lo_) if hi_ > lo_ else 0.5

            def _hover(r, klik=True):
                return f"<b>{r['Daerah']}</b><br>{LABEL_IND}: {fv(r[kol], des, sat)}"

            # Peringkat dan rentang dihitung dari wilayah serta periode yang dipilih.
            urut_naik = kol.startswith(("Kemiskinan", "TPT "))
            arah_teks = "Terendah dulu" if urut_naik else "Tertinggi dulu"
            valid = DFV.dropna(subset=[kol]).sort_values(kol, ascending=urut_naik, kind="stable")
            gap_unit = (" poin persentase" if sat == "%" else " poin IPM" if kol.startswith("IPM") else " jiwa" if kol == "Penduduk 2025" else " jiwa/km²" if kol.startswith("Kepadatan") else " juta Rp" if sat == " jt" else sat)
            gap_text = rp(hi_ - lo_) if sat == "Rp" else fmt(hi_ - lo_, des, suffix=gap_unit)
            m1, m2 = st.columns([1.45, 1], gap="medium", vertical_alignment="top")
            satuan=" jiwa" if kol=="Penduduk 2025" else " jiwa/km²" if kol.startswith("Kepadatan") else " juta Rp" if sat==" jt" else " rupiah" if sat=="Rp" else " poin" if kol.startswith("IPM") else sat
            rang=guide.rentang(valid.Daerah,valid[kol],satuan,des)
            _,guna,batas=guide.topic(indikator_peta,True)
            rujuk=guide.refs(indikator_peta,True,guide.keyyear(LABEL_IND))
            def bantu_peta(j,read):
                return guide.tombol(j+" · "+LABEL_IND,rang,read,guna,batas,SUMBER_IND,rujuk,GELAP,arti.peringkat(LABEL_IND,valid.Daerah,valid[kol],satuan,des,SOROT,urut_naik))
            with m1:
                txt="Warna menunjukkan besar nilai dalam filter yang dipilih. Wilayah di luar pilihan berwarna netral."
                if gaya_peta=="3D":txt+=" Tinggi wilayah menunjukkan proyeksi penduduk 2025."
                st.markdown("<div class='ri-zone ri-anchor ri-map'>"+bantu_peta("Peta",txt)+"</div>",unsafe_allow_html=True)
                if gaya_peta == "3D":
                    TRI = segitiga_geo()
                    hmax = KAB["Penduduk 2025"].max()
                    fig = go.Figure()
                    kurva = {}
                    cb_dipakai = False
                    datar = dict(ambient=1.0, diffuse=0.0, specular=0.0, roughness=1.0, fresnel=0.0)
                    for nm, cincin in GEO.items():
                        ada = nm in rec
                        h = (KAB.set_index("Daerah").loc[nm, "Penduduk 2025"] / hmax * 0.9 + 0.03) if ada else 0.012
                        for rg, tri in zip(cincin, TRI[nm]):
                            n = len(rg)
                            xa, ya = [q[0] for q in rg], [q[1] for q in rg]
                            I, J, K = [t_[0] for t_ in tri], [t_[1] for t_ in tri], [t_[2] for t_ in tri]
                            WI, WJ, WK = [], [], []
                            for q in range(n):
                                q2 = (q + 1) % n
                                WI += [q, q2]; WJ += [q2, q2 + n]; WK += [q2 + n, q + n]
                            if ada and pd.notna(rec[nm][kol]):
                                v = rec[nm][kol]
                                # nama sudah tertulis di peta, jadi kotak hover cukup berisi nilainya (tidak dobel)
                                hv = f"{LABEL_IND}: {fv(rec[nm][kol], des, sat)}<extra></extra>"
                                atap = warna_skala(_t(v), SKALA)
                                fig.add_trace(go.Mesh3d(x=xa, y=ya, z=[h] * n, i=I, j=J, k=K, intensity=[v] * n,
                                                        colorscale=SKALA, cmin=lo_, cmax=hi_, showscale=not cb_dipakai,
                                                        colorbar=dict(title=dict(text=judul_cb, side="right",
                                                                                 font=dict(color=TEKS2, size=11)),
                                                                      thickness=10, len=0.55, x=0.98,
                                                                      tickfont=dict(color=TEKS2, size=10)),
                                                        lighting=datar, hovertemplate=hv, showlegend=False))
                                kurva[len(fig.data) - 1] = nm
                                cb_dipakai = True
                                dinding = "#" + "".join(f"{int(int(atap[i2:i2 + 2], 16) * (0.6 if GELAP else 0.78)):02x}"
                                                        for i2 in (1, 3, 5))
                                fig.add_trace(go.Mesh3d(x=xa * 2, y=ya * 2, z=[0.0] * n + [h] * n, i=WI, j=WJ, k=WK,
                                                        color=dinding, lighting=datar, hovertemplate=hv, showlegend=False))
                                kurva[len(fig.data) - 1] = nm
                            else:
                                fig.add_trace(go.Mesh3d(x=xa, y=ya, z=[h] * n, i=I, j=J, k=K, color=NETRAL, lighting=datar,
                                                        hoverinfo="none", showlegend=False))
                                kurva[len(fig.data) - 1] = nm
                            fig.add_trace(go.Scatter3d(x=xa + [xa[0]], y=ya + [ya[0]], z=[h + 0.002] * (n + 1), mode="lines",
                                                       hoverinfo="skip", showlegend=False,
                                                       line=dict(color=AKSEN if nm == SOROT else PANEL,
                                                                 width=5 if nm == SOROT else 2)))
                    PUS = pusat_geo()
                    lab = DFV.assign(h=DFV["Penduduk 2025"] / hmax * 0.9 + 0.03)
                    fig.add_trace(go.Scatter3d(
                        x=[PUS[d][0] for d in lab["Daerah"]], y=[PUS[d][1] for d in lab["Daerah"]], z=lab["h"] + 0.07,
                        mode="text", hoverinfo="skip", showlegend=False, text=[f"<b>{d}</b>" for d in lab["Daerah"]],
                        textfont=dict(color=TEKS, size=11, family=FONT)))
                    ax_ = dict(visible=False, showbackground=False, showgrid=False, zeroline=False, showspikes=False)
                    fig.update_layout(scene=dict(xaxis=dict(ax_, range=[99.95, 103.95]), yaxis=dict(ax_, range=[-1.2, 2.55]),
                                                 zaxis=dict(ax_, range=[0, 1.15]), aspectmode="manual",
                                                 aspectratio=dict(x=1.0, y=0.94, z=0.2),
                                                 camera=dict(eye=dict(x=-0.2, y=-0.74, z=0.6), center=dict(x=0, y=0.03, z=-0.1),
                                                             up=dict(x=0, y=0, z=1)),
                                                 dragmode="turntable", bgcolor="rgba(0,0,0,0)"))
                    gaya(fig, 435)
                    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
                    tampil(fig)
                    klik_3d(kurva)
                    st.markdown("<div class='map-note'>Tinggi: penduduk 2025 · seret untuk memutar · klik wilayah untuk profil</div>", unsafe_allow_html=True)
                elif gaya_peta == "Peta jalan":
                    fc = {"type": "FeatureCollection", "features": [
                        {"type": "Feature", "id": nm, "properties": {"nama": nm},
                         "geometry": {"type": "MultiPolygon", "coordinates": [[r_ + [r_[0]]] for r_ in cincin]}}
                        for nm, cincin in GEO.items() if nm in rec]}
                    fig = go.Figure(go.Choroplethmap(
                        geojson=fc, locations=list(DFV["Daerah"]), z=list(DFV[kol]), colorscale=SKALA, zmin=lo_, zmax=hi_,
                        marker=dict(opacity=0.75, line=dict(color=PANEL, width=1)), customdata=list(DFV["Daerah"]),
                        text=[_hover(rec[d]) for d in DFV["Daerah"]], hoverinfo="text",
                        colorbar=dict(title=dict(text=judul_cb, side="right"), thickness=10, len=0.7)))
                    fig.update_layout(map=dict(style="carto-darkmatter" if GELAP else "carto-positron",
                                               center=dict(lat=0.65, lon=101.85), zoom=6.2))
                    gaya(fig, 435)
                    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
                    tampil_peta(fig, f"peta_jalan_{VER}")
                    st.markdown("<div class='map-note'>Peta jalan: CARTO (internet). Gunakan peta datar bila tidak tersedia.</div>", unsafe_allow_html=True)
                else:
                    fig = go.Figure()
                    for nm, cincin in GEO.items():
                        ada = nm in rec and pd.notna(rec[nm][kol])
                        isi = warna_skala(_t(rec[nm][kol]), SKALA) if ada else NETRAL
                        for r_ in cincin:
                            fig.add_trace(go.Scatter(x=[q[0] for q in r_] + [r_[0][0]], y=[q[1] for q in r_] + [r_[0][1]],
                                                     mode="lines", fill="toself", fillcolor=isi,
                                                     line=dict(color=AKSEN if nm == SOROT else PANEL,
                                                               width=3 if nm == SOROT else 1.2),
                                                     hoverinfo="skip", showlegend=False))
                    KISI = kisi_klik()
                    kx, ky, kc, kh = [], [], [], []
                    for nm, (xs_, ys_) in KISI.items():
                        th_ = _hover(rec[nm]) if nm in rec else f"<b>{nm}</b>"
                        kx += xs_; ky += ys_; kc += [nm] * len(xs_); kh += [th_] * len(xs_)
                    fig.add_trace(go.Scatter(x=kx, y=ky, mode="markers", customdata=kc, text=kh,
                                             hovertemplate="%{text}<extra></extra>", showlegend=False,
                                             marker=dict(size=9, color="rgba(0,0,0,0)"),
                                             selected=dict(marker=dict(opacity=0)), unselected=dict(marker=dict(opacity=0))))
                    PUS = pusat_geo()
                    gelap_isi = {nm: (_t(rec[nm][kol]) > 0.55) if (nm in rec and pd.notna(rec[nm][kol])) else False
                                 for nm in NAMA_WIL}
                    warna_lbl = [("#FFFFFF" if (gelap_isi[d] and not GELAP) else ("#14110A" if (gelap_isi[d] and GELAP) else TEKS))
                                 for d in NAMA_WIL]
                    fig.add_trace(go.Scatter(x=[PUS[d][0] for d in NAMA_WIL], y=[PUS[d][1] for d in NAMA_WIL], mode="text",
                                             hoverinfo="skip", showlegend=False,
                                             text=[d for d in NAMA_WIL],
                                             textposition=["top center" if d == "Pekanbaru" else "middle center" for d in NAMA_WIL],
                                             textfont=dict(color=warna_lbl, size=11, family=FONT)))
                    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", hoverinfo="skip", showlegend=False,
                                             marker=dict(color=[lo_, hi_], colorscale=SKALA, cmin=lo_, cmax=hi_,
                                                         showscale=not SEMUA_NA,
                                                         colorbar=dict(title=dict(text=judul_cb, side="right",
                                                                                  font=dict(size=11, color=TEKS2)),
                                                                       thickness=10, len=0.6, tickfont=dict(color=TEKS2)))))
                    for x_, y_, t_ in ((102.4, 2.33, "Selat Melaka"), (100.2, -0.98, "Sumatera Barat"),
                                       (102.95, -1.12, "Jambi"), (100.25, 2.15, "Sumatera Utara")):
                        fig.add_annotation(x=x_, y=y_, text=t_, showarrow=False, font=dict(color=TEKS3, size=10.5))
                    gaya(fig, 435)
                    fig.update_xaxes(range=[99.85, 103.95], showgrid=False, zeroline=False, visible=False)
                    fig.update_yaxes(range=[-1.2, 2.5], showgrid=False, zeroline=False, visible=False, scaleanchor="x",
                                     scaleratio=1)
                    fig.update_layout(margin=dict(l=12, r=8, t=10, b=8), dragmode=False, hoverdistance=6,
                                      paper_bgcolor=PANEL, plot_bgcolor=PANEL)
                    fig.update_layout(hoverlabel=dict(font_size=12))
                    tampil_peta(fig, f"peta_datar_{VER}")
                    st.markdown("<div class='map-note'><span class='na-key'></span> Di luar filter / n.a. <span>·</span> Klik wilayah untuk profil</div>", unsafe_allow_html=True)
                if not valid.empty:
                    v = valid[kol]
                    st.markdown("<div class='map-summary'>"
                        f"<div><span>Median wilayah</span><strong>{e(fv(v.median(),des,sat))}</strong></div>"
                        f"<div><span>Rata-rata sederhana</span><strong>{e(fv(v.mean(),des,sat))}</strong></div>"
                        f"<div><span>Data tersedia</span><strong>{len(v)} <small>/ {len(DFV)}</small></strong></div></div>",
                        unsafe_allow_html=True)
                    detail_catatan("Cara baca ringkasan", "Rata-rata sederhana tidak dibobot penduduk; bukan angka agregat provinsi.")
                ca, cb = st.columns([1.35, 1], vertical_alignment="bottom")
                pilihan = ca.selectbox("Pilih profil", list(DFV["Daerah"]), key="profil_pilihan",on_change=lambda:fokus_nama(S.profil_pilihan))
                cb.button("Lihat profil →", on_click=buka_daerah, args=(pilihan,), width="stretch")
                ekspor = DFV[["Daerah", "Jenis", kol]].copy()
                ekspor["Indikator / periode"] = LABEL_IND
                ekspor["Sumber"] = SUMBER_IND
                st.download_button("Unduh data peta (CSV)", csv_bytes(ekspor), "riau_peta_indikator.csv", "text/csv")
            with m2:
                b_rank=bantu_peta("Peringkat",arah_teks+". Nilai sama mendapat peringkat sama. Panjang batang mengikuti rentang minimum dan maksimum dari filter.")
                st.markdown(f"<div class='rank-head ri-zone ri-anchor'>{b_rank}<div class='rank-title' role='heading' aria-level='3'>{e(LABEL_IND)}</div><span>{arah_teks} · {len(valid)}/{len(DFV)} wilayah</span></div>", unsafe_allow_html=True)
                if not valid.empty:
                    atas = fv(hi_, des, sat)
                    bawah = fv(lo_, des, sat)
                    row_html = []
                    ranks = valid[kol].rank(ascending=urut_naik, method="min")
                    for idx, r in valid.iterrows():
                        val = r[kol]
                        ratio = _t(val)
                        color = warna_skala(ratio, SKALA)
                        row_html.append(
                            f"<tr class='{'sorot' if r['Daerah']==SOROT else ''}'><td class='rank-num'>{int(ranks.loc[idx]):02d}</td>"
                            f"<td class='rank-name'>{tautan_daerah(r['Daerah'])}</td>"
                            f"<td class='rank-plot'><div class='rank-track' title='Posisi pada rentang nilai terpilah'><b style='width:{max(2,ratio*100):.2f}%;background:{color}'></b><i style='left:{ratio*100:.2f}%;background:{color}'></i></div></td>"
                            f"<td class='rank-value'>{e(fv(val,des,sat))}</td></tr>"
                        )
                    if len(valid) < len(DFV):
                        for _,r in DFV[DFV[kol].isna()].iterrows():
                            row_html.append(f"<tr><td class='rank-num'>–</td><td class='rank-name'>{tautan_daerah(r['Daerah'])}</td>"
                                            "<td class='rank-plot'></td><td class='rank-value'>n/a</td></tr>")
                    st.markdown(f"<div class='rank-range'><span>Min <b>{e(bawah)}</b></span><span>Maks <b>{e(atas)}</b></span></div>"
                                "<div class='rank-wrap'><table class='rank-table' aria-label='Peringkat wilayah berdasarkan nilai indikator'><tbody>"
                                + "".join(row_html) + "</tbody></table></div>"
                                + f"<div class='rank-gap'><span>Selisih maks − min</span><strong>{e(gap_text)}</strong></div>",
                                unsafe_allow_html=True)
                else:
                    catatan("Data tidak tersedia untuk pilihan ini.")
                with st.expander("Grafik peringkat", expanded=False):
                    if not valid.empty:
                        fig = bar_kab(kol, lambda v: fv(v, des, sat), SUMBER_IND, tinggi=440,
                                      xmin=60 if kol.startswith("IPM") else None)
                        st.markdown("<div class='ri-zone ri-anchor ri-map'>"+b_rank+"</div>",unsafe_allow_html=True)
                        tampil(fig, SUMBER_IND)
                sumber_ringkas(SUMBER_IND)
                detail_catatan("Cara baca peta", "Skala menunjukkan besar nilai, bukan penilaian baik atau buruk. Skala mengikuti wilayah pilihan. "
                               "Kemiskinan dan pengangguran diurutkan dari yang terendah, indikator lain dari yang tertinggi. Nilai sama mendapat peringkat sama. Klik nama wilayah untuk membuka profil.")


    with tab_tabel:
        if TH_LOKAL==2025:catatan_pdrb()
        # ---- tabel ringkasan daerah
        seksi(f"Ringkasan {len(DFV)} wilayah")
        if TAHUN and TH_LOKAL!=TAHUN:
            st.caption(f"Seri daerah tersedia sampai {TH_LOKAL}.")
        c_ipm,c_msk,c_pdrb = f"IPM {TH_LOKAL}",f"Kemiskinan Mar {TH_LOKAL} (%)",f"PDRB per kapita {TH_PDRB} (juta Rp)"
        l_ipm,l_msk,l_pdrb = c_ipm,f"Miskin Mar {TH_LOKAL} (%)",f"PDRB/kapita {TH_PDRB} (juta Rp)"
        tb = pd.DataFrame({
            "Kabupaten/Kota": [tautan_daerah(d) for d in DFV["Daerah"]],
            "Ibu kota": DFV["Ibu kota"],
            "Proyeksi penduduk 2025": [fmt(v) for v in DFV["Penduduk 2025"]],
            "Luas (km²)": [fmt(v, 0) for v in DFV["Luas (km²)"]],
            l_ipm: [fmt(v, 2) for v in DFV[c_ipm]],
            l_msk: [fmt(v, 2) for v in DFV[c_msk]],
            l_pdrb: [fmt(v, 2) for v in DFV[c_pdrb]],
            KOL_TPT: [fmt(v, 2) for v in DFV[KOL_TPT]],
            KOL_UMK: [fmt(v,2 if TH_UMK==2025 else 0) for v in DFV[KOL_UMK]],
        })
        aktif=DFV[["Daerah","Ibu kota","Penduduk 2025","Luas (km²)",c_ipm,c_msk,c_pdrb,KOL_TPT,KOL_UMK]].copy()
        aktif["Fokus"]=aktif.Daerah.eq(SOROT)
        if SOROT:
            tb=tb.loc[aktif.sort_values("Fokus",ascending=False,kind="stable").index]
            aktif=aktif.loc[tb.index]
        tabel_html(tb, kolom_angka=set(tb.columns[2:]), html_kolom={"Kabupaten/Kota"},
                   kelas_baris=["sorot" if d == SOROT else "" for d in aktif["Daerah"]])
        st.download_button("Unduh tabel sesuai filter",csv_bytes(aktif),f"Riau_{jenis}_seri_{TH_LOKAL}.csv","text/csv",key="ekspor_aktif")
        sumber_ringkas("BPS, Provinsi Riau Dalam Angka dan keputusan upah pemerintah. Rincian per kolom ada di menu Data & sumber.")

    detail_catatan("Sumber indikator & cara baca", "Perubahan dihitung terhadap periode sebelumnya yang sebanding. "
                   "Periode terbaru dapat berbeda antarindikator.<br>" + "<br>".join(KPI_SOURCES))

# ---------------------------------------------------------- ANALISIS ------
if BAGIAN == "Analisis statistik":
    # X dan Y harus memiliki tahun observasi yang sama.
    tahun_stat=TH_LOKAL
    pilihan={n:indikator_aktif(n)[:5] for n in PETA_TAHUN if n!=PETA_TAHUN[2] or tahun_stat==TH_PDRB}
    if tahun_stat==2024:
        for n in ["Pengangguran terbuka (%)","Pertumbuhan ekonomi 2024 (%)"]:
            pilihan[n]=indikator_aktif(n)[:5]
        pilihan["Partisipasi angkatan kerja (%)"]=("TPAK Agu 2024 (%)",2,"%",SB["tpt_kab"],"TPAK Agustus 2024")
        pilihan["Produksi sawit rakyat (ton)"]=("Sawit produksi 2024 (ton)",0," ton",SB["sawit_kab"],"Produksi sawit rakyat 2024")
        pilihan["Produksi padi (ton GKG)"]=("Padi produksi 2024 (ton)",2," ton",SB["padi_kab"],"Produksi padi 2024")
    if tahun_stat==2025:
        for n in ["Proyeksi penduduk 2025 (jiwa)","Kepadatan (jiwa/km²)","Pengangguran terbuka (%)"]:
            pilihan[n]=indikator_aktif(n)[:5]
        pilihan["Upah minimum (Rp)"]=("UMK 2025 (Rp)",2,"Rp",SB["umk25"],"UMK 2025 (Rp)")
    keys=list(pilihan)
    if S.get("stat_x") not in keys: S["stat_x"]=keys[0]
    if S.get("stat_y") not in keys or S.stat_x==S.stat_y:
        S["stat_y"]=next(k for k in [keys[1],keys[0]] if k!=S.stat_x)
    def pilih_stat(k):
        if S.stat_x==S.stat_y:
            S["stat_y" if k=="x" else "stat_x"]=S["stat_lama"][0 if k=="x" else 1]
        dari_sumbu()
    S["stat_lama"]=(S.stat_x,S.stat_y)
    sc1,sc2,sc3=st.columns([1,1,.78],gap="small")
    ax=sc1.selectbox("Indikator X",keys,key="stat_x",on_change=pilih_stat,args=("x",))
    ay=sc2.selectbox("Indikator Y",keys,key="stat_y",on_change=pilih_stat,args=("y",))
    sorot_opsi=["Tidak ada"]+list(DFV.Daerah)
    if S.get("stat_sorot") not in sorot_opsi:S.stat_sorot="Tidak ada"
    hlt=sc3.selectbox("Sorot wilayah",sorot_opsi,key="stat_sorot",on_change=lambda:fokus_nama(S.stat_sorot))
    if tahun_stat>TH_PDRB:st.caption("Pilih 2024 untuk menguji hubungan dengan PDRB per kapita. Setiap pasangan harus berasal dari tahun yang sama.")
    xk,xd,xu,xs,xl=pilihan[ax]
    yk,yd,yu,ys,yl=pilihan[ay]
    dx=DFV[["Daerah","Jenis",xk,yk]].rename(columns={xk:"X",yk:"Y"}).copy()
    dx[["X","Y"]]=dx[["X","Y"]].apply(pd.to_numeric,errors="coerce").replace([math.inf,-math.inf],float("nan"))
    pair=dx.dropna(subset=["X","Y"]).copy()
    def statval(x,d=2):
        return fmt(x,d) if x is not None and pd.notna(x) else "—"
    def korelasi(df):
        if len(df)<3 or min(df.X.nunique(),df.Y.nunique())<2:return None,None
        return df.X.corr(df.Y),df.X.rank(method="average").corr(df.Y.rank(method="average"))
    r,rho=korelasi(pair)
    st.markdown("<div class='insight-grid stat-overview'>"
        f"<div><div class='insight-label'>Pasangan lengkap · {tahun_stat}</div><strong>{len(pair)}<small> / {len(dx)}</small></strong><span>Kabupaten dan kota terpilih</span></div>"
        f"<div><div class='insight-label'>Pearson (r)</div><strong>{statval(r,3)}</strong><span>Hubungan linear</span></div>"
        f"<div><div class='insight-label'>Spearman (ρ)</div><strong>{statval(rho,3)}</strong><span>Hubungan peringkat</span></div></div>",unsafe_allow_html=True)
    if r is None:
        if len(pair)<3:
            st.info(f"Ada {len(pair)} pasangan. Dashboard membatasi korelasi minimal tiga wilayah. Nilai tiap wilayah tetap bisa dibandingkan di bawah.")
            if jenis!="Semua":
                st.button("Gunakan seluruh wilayah",on_click=lambda:S.update(jenis_filter="Semua"),key="semua_stat")
        else:st.info("Salah satu indikator bernilai sama di semua wilayah. Pilih indikator lain untuk menghitung korelasi.")
    else:
        singkat={keys[0]:"IPM",keys[1]:"persentase penduduk miskin",PETA_TAHUN[2]:"PDRB per kapita",
                 "Pertumbuhan ekonomi 2024 (%)":"pertumbuhan ekonomi","Upah minimum (Rp)":"UMK",
                 "Proyeksi penduduk 2025 (jiwa)":"proyeksi jumlah penduduk","Kepadatan (jiwa/km²)":"kepadatan penduduk"}
        X=singkat.get(ax,ax.split(" (")[0].lower())
        Y=singkat.get(ay,ay.split(" (")[0].lower())
        arah="tinggi" if r>0 else "rendah"
        if abs(r)<.2:
            kalimat=f"Pada {tahun_stat}, hubungan linear antara {X} dan {Y} di {len(pair)} wilayah mendekati nol."
        else:
            kalimat=f"Pada {tahun_stat}, wilayah dengan {X} lebih tinggi cenderung memiliki {Y} lebih {arah}."
        if ("Produksi" in ax or "Produksi" in ay or "penduduk 2025" in ax or "penduduk 2025" in ay):
            kalimat+=" Perbedaan ukuran wilayah dapat memengaruhi perbandingan jumlah total."
        st.markdown(f"<div class='baca-stat'><b>{e(kalimat)}</b> <span>Hubungan ini tidak membuktikan sebab-akibat.</span></div>",unsafe_allow_html=True)
    if hlt!="Tidak ada" and hlt in set(pair.Daerah):
        z0=pair[pair.Daerah==hlt].iloc[0]
        st.caption(f"{hlt} · {xl} = {fv(z0.X,xd,xu)} · {yl} = {fv(z0.Y,yd,yu)}. Sorotan tidak mengubah sampel.")
    with st.container(border=True, key="panel_analisis"):
        cplot, cdist = st.columns([1.4, 1], gap="small")
        with cplot:
            def baca_stat(v,des,unit,lab):
                return fv(v,des,unit or (" jiwa/km²" if "Kepadatan" in lab else " jiwa" if "penduduk 2025" in lab else " poin"))
            fx=lambda value:baca_stat(value,xd,xu,xl)
            fy=lambda value:baca_stat(value,yd,yu,yl)
            makna=arti.korelasi(pair,r,rho,X if r is not None else ax,Y if r is not None else ay,fx,fy,hlt)
            ring=(kalimat+f" Pearson {statval(r,3)} dan Spearman {statval(rho,3)}.") if r is not None else f"Tersedia {len(pair)} pasangan. Korelasi membutuhkan minimal tiga daerah dan variasi di kedua sumbu."
            btn=guide.tombol(f"{ax} × {ay} · {tahun_stat}",ring,"Satu titik mewakili satu wilayah. Pearson mengukur hubungan linear, Spearman membandingkan peringkat.","Mengenali arah hubungan dan memilih wilayah yang menyimpang dari pola umum.","Korelasi tidak membuktikan sebab-akibat. Memilih sorotan tidak mengubah sampel.",xs+" · "+ys,guide.refs(ax,True,tahun_stat)+guide.refs(ay,True,tahun_stat),GELAP,makna)
            st.markdown("<div class='map-heading ri-zone ri-anchor'>"+btn+"Hubungan antarindikator</div>", unsafe_allow_html=True)
            fig = go.Figure()
            if r is not None:
                slope=pair.X.cov(pair.Y)/pair.X.var()
                ab=[pair.X.min(),pair.X.max()]
                fig.add_trace(go.Scatter(x=ab,y=[pair.Y.mean()+slope*(u-pair.X.mean()) for u in ab],
                    line=dict(dash="dot",width=2,color=TEKS3),mode="lines",name="Tren linear",hoverinfo="skip"))
            for j, color, symbol in [("Kabupaten", AKSEN, "circle"), ("Kota", PEMBANDING, "diamond")]:
                z = pair[pair["Jenis"] == j]
                if z.empty: continue
                # Show at most extremes plus selected region; all names appear on hover.
                labels = set()
                if len(pair):
                    labels.update([pair.loc[pair["X"].idxmin(),"Daerah"],pair.loc[pair["X"].idxmax(),"Daerah"],
                                   pair.loc[pair["Y"].idxmin(),"Daerah"],pair.loc[pair["Y"].idxmax(),"Daerah"]])
                labels.add(hlt)
                fig.add_trace(go.Scatter(x=z["X"], y=z["Y"], mode="markers+text",
                    name=j, text=[n if n in labels else "" for n in z["Daerah"]], textposition="top center", textfont=dict(size=11,color=TEKS2),
                    cliponaxis=False,
                    marker=dict(color=color, size=11, symbol=symbol,line=dict(color=PANEL,width=1.5)),
                    customdata=z[["Daerah"]].values,
                    hovertemplate="<b>%{customdata[0]}</b><br>"+xl+": %{x:,.2f}<br>"+yl+": %{y:,.2f}<extra></extra>"))
            hi = pair[pair["Daerah"] == hlt]
            if not hi.empty:
                fig.add_trace(go.Scatter(x=hi["X"], y=hi["Y"], mode="markers", name=hlt,
                    marker=dict(color="rgba(0,0,0,0)",size=22,line=dict(color=NEG,width=3)),
                    hoverinfo="skip",showlegend=False))
            gaya(fig, 385, legenda=True)
            fig.update_xaxes(title_text=xl, zeroline=False)
            fig.update_yaxes(title_text=yl, zeroline=False)
            if len(pair):
                for axis, col in (("xaxis","X"),("yaxis","Y")):
                    vv=pair[col]; span=vv.max()-vv.min(); pad=max(span*.13,abs(vv.max())*.025,.1)
                    fig.update_layout(**{axis:dict(range=[vv.min()-pad,vv.max()+pad])})
            st.plotly_chart(fig,width="stretch",config=PLOT_CFG,theme=None,key="klik_korelasi",
                            on_select=functools.partial(klik_grafik,"klik_korelasi"),selection_mode="points")
        with cdist:
            v=dx["X"].dropna()
            ring=f"Median {xl} dari {len(v)} wilayah adalah {fv(v.median(),xd,xu)}. Rentangnya dari {fv(v.min(),xd,xu)} hingga {fv(v.max(),xd,xu)}." if len(v) else "Tidak ada nilai untuk pilihan ini."
            btn=guide.tombol(f"Distribusi {xl}",ring,"Garis dalam kotak menandai median. Kotak mencakup 50% nilai tengah. Titik mewakili wilayah.","Melihat seberapa lebar perbedaan antarwilayah dan mencari nilai yang jauh dari kelompok utama.","Mencakup semua wilayah dengan nilai X, termasuk bila Y tidak tersedia.",xs,guide.refs(ax,True,tahun_stat),GELAP,arti.distribusi(v,fx))
            st.markdown("<div class='map-heading ri-zone ri-anchor'>"+btn+"Distribusi X</div>", unsafe_allow_html=True)
            fig = go.Figure(go.Box(x=dx["X"].dropna(), name=xl, orientation="h", boxpoints="all",
                jitter=.28, pointpos=-1.15, line=dict(color=AKSEN,width=2),
                marker=dict(color=AKSEN,size=7), fillcolor=rgba(AKSEN,.16), hovertemplate="%{x:,.2f}<extra></extra>"))
            gaya(fig, 270)
            fig.update_xaxes(title_text=xl,zeroline=False)
            fig.update_yaxes(showticklabels=False,showgrid=False)
            tampil(fig)
            v=dx["X"].dropna()
            if len(v):
                stats=[("Rata-rata",v.mean()),("Median",v.median()),("Simpangan baku (s)",v.std(ddof=1)),("Rentang",v.max()-v.min())]
                st.markdown("<div class='stat-mini'>"+''.join(f"<div><span>{e(k)}</span><b>{statval(v,xd)}</b></div>" for k,v in stats)+"</div>",unsafe_allow_html=True)
    if ax in PETA_TAHUN and ay in PETA_TAHUN:
        riw=[]
        for yy in TAHUN_DAERAH:
            if PETA_TAHUN[2] in (ax,ay) and yy not in PDRBKAP_KAB.columns:continue
            d=DFV[[INDIKATOR[ax][5].format(yy),INDIKATOR[ay][5].format(yy)]].copy()
            d.columns=["X","Y"]
            d=d.dropna()
            pear,spear=korelasi(d)
            riw.append({"Tahun":str(yy),"Pasangan":len(d),"Pearson":statval(pear,3),"Spearman":statval(spear,3)})
        with st.expander("Bandingkan korelasi per tahun"):
            if PETA_TAHUN[2] in (ax,ay):catatan_pdrb()
            st.caption("Setiap baris membandingkan wilayah di tahun yang sama. Tahun tidak digabung menjadi satu sampel.")
            tabel_html(pd.DataFrame(riw),kolom_angka={"Pasangan","Pearson","Spearman"},kelas_baris=["sorot" if z["Tahun"]==str(tahun_stat) else "" for z in riw])
    st.caption("TPT tersedia pada 2024 dan 2025. Pilih 2024 untuk produksi dan pertumbuhan, atau 2025 untuk upah dan penduduk.")
    detail_catatan("Interpretasi & metode", "Titik = kabupaten/kota. Pearson dihitung melalui korelasi nilai asli; Spearman melalui korelasi peringkat. Korelasi tidak membuktikan hubungan sebab-akibat. Statistik distribusi X menggunakan semua wilayah dengan X tersedia; korelasi memakai pasangan data lengkap. Simpangan baku menggunakan n−1. Periksa periode kedua indikator sebelum menafsirkan hubungan.")
    sumber_ringkas(xs + " · " + ys)
    seksi("Data untuk analisis")
    out = dx.rename(columns={"X":xl, "Y":yl}) if xl != yl else dx.rename(columns={"X":xl+" (X)", "Y":yl+" (Y)"})
    out.insert(0,"Tahun",tahun_stat)
    out["Pasangan lengkap"]=dx.index.isin(pair.index)
    st.download_button("Unduh data analisis (CSV)",csv_bytes(out),f"riau_analisis_{tahun_stat}.csv","text/csv")
    view = pd.DataFrame({"Wilayah":[tautan_daerah(n) for n in dx["Daerah"]], "Jenis":dx["Jenis"],
                         xl+" (X)":[fv(v,xd,xu) for v in dx["X"]], yl+" (Y)":[fv(v,yd,yu) for v in dx["Y"]]})
    tabel_html(view, kolom_angka=set(view.columns[2:]), html_kolom={"Wilayah"}, kelas_baris=["sorot" if n==SOROT else "" for n in dx.Daerah])

# ---------------------------------------------------------- PERBANDINGAN ---
if BAGIAN == "Perbandingan daerah":
    S.setdefault("ref_riau", True)
    S.setdefault("banding_a", "Pekanbaru")
    S.setdefault("banding_b", "Kuantan Singingi")
    def tukar_banding():
        S.banding_a,S.banding_b = S.banding_b,S.banding_a
        fokus_nama(S.banding_a)
    def pilih_banding(k):
        if S.banding_a == S.banding_b:
            sebelumnya = S.get("pasangan_lama",("Pekanbaru","Kuantan Singingi"))
            if k=="a": S.banding_b=sebelumnya[0]
            else: S.banding_a=sebelumnya[1]
        fokus_nama(S.banding_a)
    if S.banding_a==S.banding_b:
        S.banding_b=next(x for x in NAMA_WIL if x!=S.banding_a)
    S["pasangan_lama"]=(S.banding_a,S.banding_b)
    with st.container(key="pasangan"):
        b1,swap,b2,ctrl = st.columns([3.25,.56,3.25,2.15],gap="small",vertical_alignment="center")
        A = b1.selectbox("Daerah A", NAMA_WIL, key="banding_a",on_change=pilih_banding,args=("a",),label_visibility="collapsed")
        swap.button("",icon=":material/swap_horiz:",key="tukar",help="Tukar daerah A dan B",width="stretch",on_click=tukar_banding)
        B = b2.selectbox("Daerah B", NAMA_WIL, key="banding_b",on_change=pilih_banding,args=("b",),label_visibility="collapsed")
        acuan=ctrl.toggle("Acuan Riau",key="ref_riau",help="Tampilkan nilai provinsi untuk periode yang sama.")
    ra, rb = KAB.set_index("Daerah").loc[A], KAB.set_index("Daerah").loc[B]
    rows_b = [("Proyeksi penduduk", "2025", "Penduduk 2025", None, 0, " jiwa", "penduduk", PROV["penduduk_2025"]),
              ("Luas wilayah", "", "Luas (km²)", None, 2, " km²", "luas", PROV["luas_km2"])]
    rows_b += [(ind, per, kol_, (None if kol_ in URUT_BESAR else arah), des_, sat_, kunci, riau)
              for ind, per, kol_, arah, des_, sat_, kunci, riau, ket in indikator_periode()]
    c_b="#05877F" if not GELAP else "#49DCCA"
    def label_area(n, cls, mark):
        logo=aset_profil(n, _TM)[0]
        return f"<th scope='col' class='cmp-{cls}'><span><i>{mark}</i><img alt='' src='{logo}'/>{e(n)}</span></th>"
    baris=""
    for judul,unit,dec,u,di,tipe in [
        ("IPM","indeks",2," poin",0,""),
        ("Kemiskinan","persen",2," poin persentase",1,"%"),
        ("PDRB per kapita","juta Rp",2," juta Rp",2,"")]:
        _,per,kol,_,_,_,_,ref=rows_b[di+2]
        a,b=ra[kol],rb[kol]
        nilai=[a,b]+([ref] if acuan else [])
        mx=max([float(x) for x in nilai if pd.notna(x)]+[.01])
        vals=""
        for i,x in enumerate(nilai):
            if pd.isna(x):
                vals+="<td class='cmp-none' title='Tidak tersedia untuk periode ini'>—</td>"
            else:
                vals+=f"<td class='cmp-{'abr'[i]}'><b>{fmt(x,dec,suffix=tipe)}</b><div class='cmp-bar'><i style='width:{100*x/mx:.2f}%'></i></div></td>"
        diff = f"<b>{tanda(a-b,dec)}</b><small>{u.strip()}</small>" if pd.notna(a) and pd.notna(b) else "—"
        baris+=f"<tr><th scope='row'>{judul}<small>{per} · {unit}</small></th>{vals}<td class='cmp-diff'>{diff}</td></tr>"
    hdr=label_area(A,'a','A')+label_area(B,'b','B')
    if acuan: hdr+="<th class='cmp-r' scope='col'><span><i></i>Provinsi Riau</span></th>"
    st.markdown(f"""<div class="cmp-box" style="--n:{3 if acuan else 2};--secondary:{c_b};--ref:{PEMBANDING}"><table class="cmp" aria-label="Ringkasan nilai dan selisih antardaerah"><thead><tr><th>Indikator</th>{hdr}<th>Selisih A − B</th></tr></thead><tbody>{baris}</tbody></table></div>""",unsafe_allow_html=True)
    if TH_LOKAL==2025:catatan_pdrb()

    # Tombol tahun pada grafik memakai posisi yang tetap saat pilihan berubah.
    if "cmp-none" in baris:
        catatan_periode = "Tanda — berarti data belum tersedia. Pilih 2024 untuk membandingkan ketiganya dari tabel BPS."
    else:
        catatan_periode = "Klik grafik atau tahun untuk mengubah periode perbandingan."
    bb = []
    ekspor_b=[]
    for ind, per, kol_, arah, des_, sat_, kunci, riau in rows_b:
        va, vb = ra[kol_], rb[kol_]
        ka = kb = ""
        if arah and pd.notna(va) and pd.notna(vb) and va != vb:
            ka, kb = ("lebih", "") if (va>vb)==(arah=="higher") else ("","lebih")
        rv = "–" if riau is None else _nilai(riau, des_, sat_)
        prov_td=f"<td class='n r'>{rv}</td>" if acuan else ""
        bb.append(f"<tr><td class='ada-tip'><span class='ind'>{ind}</span><span class='per'>{per}</span>{tip(SB[kunci])}</td>"
                  f"<td class='n {ka}'>{_nilai(va, des_, sat_)}</td><td class='n {kb}'>{_nilai(vb, des_, sat_)}</td>{prov_td}</tr>")
        data={"Indikator":ind,"Periode":per,"Satuan":sat_.strip() or "indeks",A:va,B:vb,"Selisih A − B":va-vb}
        if acuan:data["Provinsi Riau"]=riau
        data["Sumber"]=SB[kunci]
        ekspor_b.append(data)
    def tahun_perbandingan():
        event = S.get("baca_tren_banding") or {}
        tahun = str(event.get("year", ""))
        if tahun == "Terbaru" or tahun in {str(y) for y in TAHUN_DAERAH}:
            S["tahun_data"] = tahun
            dari_periode()

    seri_banding = []
    for frame, ref, judul, satuan in [
            (IPM_KAB, IPM_RIAU_TAHUN, "IPM", "indeks"),
            (MISKIN_KAB25, MISKIN_MAR_RIAU, "Kemiskinan", "Maret, %"),
            (PDRBKAP_KAB, PDRBKAP_RIAU, "PDRB per kapita", "ADHB, juta Rp")]:
        th = [int(v) for v in frame.columns]
        seri = [[float(v) if pd.notna(v) else None for v in frame.loc[nm]] for nm in (A, B)]
        if acuan:
            seri.append([ref.get(t) for t in th])
        nama_ind=PETA_TAHUN[len(seri_banding)]
        seri_banding.append(dict(title=judul,unit=satuan,years=th,values=seri,
              refs={str(y):guide.refs(nama_ind,True,y)+(guide.refs(nama_ind,False,y) if acuan else []) for y in th},
              usage=guide.topic(nama_ind,True)[1],note=guide.topic(nama_ind,True)[2]))

    with st.container(border=True,key="tren_banding"):
        TREN_BANDING(names=[A,B]+([PROVINSI] if acuan else []), metrics=seri_banding, year=TAHUN,
                     dark=GELAP, hint=catatan_periode, key="baca_tren_banding", on_change=tahun_perbandingan)
        with st.expander("Sumber data tren"):
            for judul,keys in [("IPM",["ipm_kab"]),("Kemiskinan",["miskin_kab","miskin_kab25"]),
                               ("PDRB per kapita",["pdrbkap_kab"])]:
                st.markdown(f"**{judul}** · " + " · ".join(SB[k] for k in keys))
    with st.container(key="detail_banding"):
        dc,ex=st.columns([2,1],vertical_alignment="center")
        dc.markdown("<div class='cmp-legend'><b>Semua indikator</b></div>",unsafe_allow_html=True)
        ex.download_button("Unduh perbandingan",csv_bytes(pd.DataFrame(ekspor_b)),f"Banding_{A}_{B}_{TAHUN or 'terbaru'}.csv","text/csv",key="ekspor_banding",icon=":material/download:",width="stretch")
        head_ref="<th class='n'>Provinsi Riau</th>" if acuan else ""
        st.markdown(f"<div class='tbl-wrap'><table class='tbl tbl-ind'><thead><tr><th>Indikator</th><th class='n'>{e(A)}</th>"
                    f"<th class='n'>{e(B)}</th>{head_ref}</tr></thead><tbody>" + "".join(bb)
                    + "</tbody></table></div>", unsafe_allow_html=True)
        detail_catatan("Cara baca", "A − B membandingkan dua daerah pada periode yang sama. Panjang batang memakai skala tersendiri per baris. Nilai tebal berwarna menandai arah capaian di antara dua daerah. Periode mengikuti label indikator.")


# --------------------------------------------------------------- EKONOMI ---
if BAGIAN == "Ekonomi":
    last = GROWTH.iloc[-1]
    macro, regional, upah = st.tabs(["Makro & struktur", "Kabupaten / kota", "Upah minimum"])
    with macro:
        with st.container(border=True,key="insight_trends"):
            left, right = st.columns([1.65,1],gap="medium")
            with left:
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=GROWTH["Triwulan"], y=GROWTH["Nasional"], name="Nasional", mode="lines+markers",
                                         line=dict(color=PEMBANDING, dash="dash", width=2), marker=dict(size=6, color=PEMBANDING, line=dict(color=PANEL, width=1)),
                                         hovertemplate="Nasional %{x}: %{y:.2f}%<extra></extra>"))
                fig.add_trace(go.Scatter(x=GROWTH["Triwulan"], y=GROWTH["Riau"], name="Riau", mode="lines+markers+text",
                                         line=dict(color=AKSEN, width=3.2), marker=dict(size=[7]*(len(GROWTH)-1)+[11],color=AKSEN,line=dict(color=PANEL,width=1.6)),
                                         fill="tonexty",fillcolor=rgba(AKSEN,.075),
                                         text=[fmt(v, 2) for v in GROWTH["Riau"]],
                                         textposition="top center", textfont=dict(size=10, color=TEKS), cliponaxis=False,
                                         hovertemplate="Riau %{x}: %{y:.2f}%<extra></extra>"))
                gaya(fig, 215, legenda=True)
                fig.update_layout(margin=dict(l=8,r=20,t=25,b=22))
                fig.update_yaxes(ticksuffix="%")
                fig.update_xaxes(tickmode="array", tickvals=GROWTH["Triwulan"], ticktext=[str(v).replace("Tw ", "").replace("-", " · ") for v in GROWTH["Triwulan"]])
                grafik_area("Pertumbuhan ekonomi triwulanan", "y-on-y · Tw I-2025 hingga Tw III-2026", fig,
                       "BPS Riau, Berita Resmi Statistik PDRB triwulanan, Tw I-2025 s.d. Tw III-2026",
                       metrik=[("Riau",fmt(last["Riau"],2,suffix="%"),str(last["Triwulan"]),AKSEN),
                               ("Nasional",fmt(last["Nasional"],2,suffix="%"),str(last["Triwulan"]),PEMBANDING),
                               ("Selisih",tanda(last["Riau"]-last["Nasional"],2),"poin persentase",TEKS2)],key="insight_growth")
            with right:
                fig = go.Figure()
                lo_s, hi_s = SASARAN_INFLASI
                fig.add_hrect(y0=lo_s, y1=hi_s, fillcolor=rgba("#178D91", .10), line_width=0)
                fig.add_annotation(x=INFLASI["Periode"].iloc[0], y=hi_s, text="sasaran 2,5 ± 1%", showarrow=False,
                                   yshift=8, xanchor="left", font=dict(color=TEKS3, size=10))
                fig.add_trace(go.Scatter(x=INFLASI["Periode"], y=INFLASI["Riau"], mode="lines+markers+text",
                                         line=dict(color="#D66D58" if not GELAP else "#FFAC9C", width=3.0), marker=dict(size=[7]*(len(INFLASI)-1)+[10],line=dict(color=PANEL,width=1.5)),
                                         text=[fmt(v, 2) for v in INFLASI["Riau"]],
                                         textposition="top center", textfont=dict(size=10, color=TEKS), cliponaxis=False,
                                         hovertemplate="%{x}: %{y:.2f}%<extra></extra>"))
                gaya(fig, 215)
                fig.update_layout(margin=dict(l=8,r=20,t=25,b=22))
                fig.update_yaxes(ticksuffix="%")
                fig.update_xaxes(tickmode="array",tickvals=INFLASI["Periode"],ticktext=[str(v).replace(" 20"," ’") for v in INFLASI["Periode"]],tickfont=dict(size=10))
                grafik_area("Inflasi tahunan Riau", "y-on-y · persen", fig,
                       "BPS Riau, Berita Resmi Statistik inflasi (dikutip BI dan ANTARA Riau)",
                       metrik=[("Riau",fmt(INFLASI["Riau"].iloc[-1],2,suffix="%"),"November 2026","#D66D58" if not GELAP else "#FFAC9C"),
                               ("Sasaran","2,5 ± 1%","1,5–3,5%",TEKS2)],key="insight_inflasi")

        with st.container(border=True,key="insight_pdrb"):
            st.markdown("<div class='insight-section'><div class='insight-section-title' role='heading' aria-level='2'>Struktur PDRB</div><span>ADHB · Tw III-2026</span></div>",unsafe_allow_html=True)
            sector, spending = st.columns([1.15,1],gap="medium")
            with sector:
                d = STRUKTUR_PDRB.sort_values("Porsi", ascending=False)
                colors = ["#2864D6", "#169C93", "#EAA240", "#9CB5D4"] if not GELAP else ["#82A6FF", "#49DCCA", "#F4B067", "#6D86A7"]
                fig = go.Figure()
                for (_, row), color in zip(d.iterrows(), colors):
                    vv = float(row["Porsi"])
                    fig.add_trace(go.Bar(x=[vv], y=["PDRB"], orientation="h", name=row["Lapangan usaha"],
                        marker=dict(color=color,line=dict(color=PANEL,width=1)), width=.66,
                        text=[fmt(vv,2,suffix="%")],textposition="inside",insidetextanchor="middle",
                        textfont=dict(size=12,color="#FFFFFF" if color in ("#2864D6","#169C93","#6D86A7") else "#172744"),
                        hovertemplate=f'{e(row["Lapangan usaha"])}: %{{x:.2f}}%<extra></extra>'))
                gaya(fig, 100)
                fig.update_layout(barmode="stack",barcornerradius=0,showlegend=False,margin=dict(l=18,r=18,t=18,b=25))
                fig.update_yaxes(visible=False,range=[-.55,.55])
                fig.update_xaxes(range=[0,100],tickvals=[0,25,50,75,100],ticksuffix="%",showgrid=False,zeroline=False)
                with st.container(key="insight_sektor"):
                    btn=guide.info("Lapangan usaha","Triwulan III 2026",fig,"PDRB Riau",TAHUN,GELAP)
                    st.markdown("<div class='insight-heading ri-zone ri-anchor'>"+btn+"<div class='insight-title' role='heading' aria-level='3'>Lapangan usaha</div><span>Porsi total PDRB · 100%</span></div>",unsafe_allow_html=True)
                    tampil(fig,"BPS Riau, Berita Resmi Statistik PDRB Tw III-2026 (lapangan usaha)")
                    st.markdown("<div class='sector-key'>"+"".join(
                        f"<div><i style='background:{color}'></i><span>{e(row['Lapangan usaha'])}</span></div>"
                        for (_,row),color in zip(d.iterrows(),colors))+"</div>",unsafe_allow_html=True)

            with spending:
                d = PENGELUARAN_PDRB.sort_values("Porsi")
                fig = go.Figure(go.Bar(x=d["Porsi"], y=d["Komponen"], orientation="h", marker_color=warna_ramp(d["Porsi"], "#178D91" if not GELAP else "#49DCCA", minimum=.53), width=.55,
                                       text=[fmt(v, 2, suffix="%") for v in d["Porsi"]], textposition="outside",
                                       cliponaxis=False, textfont=dict(color=TEKS2, size=11),
                                       hovertemplate="%{y}: %{x:.2f}%<extra></extra>"))
                gaya(fig, 165)
                fig.update_layout(margin=dict(l=8,r=32,t=2,b=22))
                fig.update_xaxes(range=[min(0, d["Porsi"].min() * 1.3), d["Porsi"].max() * 1.3], ticksuffix="%")
                fig.update_yaxes(showgrid=False, tickfont=dict(color=TEKS))
                grafik_area("Pengeluaran", "Komponen yang tersedia · porsi terhadap PDRB", fig,
                       "BPS Riau, Berita Resmi Statistik PDRB Tw III-2026 (pengeluaran)",key="insight_pengeluaran")

    with regional:
        with st.container(border=True, key="composition_ekonomi_wilayah"):
            seksi("Kabupaten dan kota")
            if TH_LOKAL==2025:catatan_pdrb()
            e5, e6 = st.columns([1.08, 1], gap="medium")
            with e5:
                kp, sbp, lp, rv = f"PDRB per kapita {TH_PDRB} (juta Rp)",SB["pdrbkap_kab"],str(TH_PDRB),PDRBKAP_RIAU[TH_PDRB]
                fig = bar_kab(kp, lambda v: fmt(v, 2), sbp, garis=rv, garis_lbl=f"Riau {fmt(rv, 2)}" if rv else "")
                grafik("PDRB per kapita ADHB", f"juta rupiah per orang, {lp}", fig, sbp)
            with e6:
                fig = bar_kab("Pertumbuhan PDRB 2024 (%)", lambda v: fmt(v, 2, suffix="%"), SB["tumbuh_kab"], garis=3.52,
                              garis_lbl="Riau 3,52%")
                grafik("Pertumbuhan ekonomi 2024", "PDRB atas dasar harga konstan, persen", fig, SB["tumbuh_kab"])
            catatan("PDRB per kapita tinggi di daerah migas dan industri menggambarkan nilai produksi, belum tentu pendapatan penduduk.")

    with upah:
        with st.container(border=True, key="composition_ekonomi_upah"):
            seksi("Upah minimum")
            e7, e8 = st.columns([.88, 1.32], gap="medium")
            with e7:
                th_u = list(UMP_TAHUNAN.keys()) + [int(t) for t in UMP["Tahun"]]
                v_u = list(UMP_TAHUNAN.values()) + UMP["UMP"].tolist()
                fig = go.Figure(go.Bar(x=th_u, y=v_u, marker_color=[AKSEN if t >= 2025 else rgba(AKSEN, .55) for t in th_u],
                                       text=[fmt(v / 1e6, 2) for v in v_u], textposition="outside", cliponaxis=False,
                                       textfont=dict(color=TEKS2, size=11),
                                       hovertemplate="UMP %{x}: Rp%{y:,.0f}<extra></extra>"))
                gaya(fig, 350)
                fig.update_xaxes(dtick=1, tickformat="d", showgrid=False)
                fig.update_yaxes(range=[0, max(v_u) * 1.15])
                grafik("Upah minimum provinsi", "rupiah per bulan, 2020–2026 (label dalam juta)", fig,
                       "BPS · UMP 2020, Riau Dalam Angka 2025 tabel 14.6, Pemprov Riau dan Kemnaker 2025–2026")
            with e8:
                fig = bar_kab(f"UMK {TH_UMK} (juta Rp)", lambda v: fmt(v, 2), SB["umk25" if TH_UMK==2025 else "umk"], garis=REF_UMP/1e6, garis_lbl=f"UMP {TH_UMK}",
                              hover_unit=" juta", df=DFV.assign(**{f"UMK {TH_UMK} (juta Rp)": DFV[KOL_UMK] / 1e6}), xmin=3.5)
                grafik(f"Upah minimum kabupaten/kota {TH_UMK}", f"juta rupiah per bulan · garis UMP Riau {TH_UMK}", fig, SB["umk25" if TH_UMK==2025 else "umk"])

# ---------------------------------------------------------------- SOSIAL ---
if BAGIAN == "Sosial & kesejahteraan":
    latest = IPM_TREN.set_index("Tahun").reindex([TAHUN or IPM_TREN.Tahun.max()]).reset_index().iloc[0]
    ringkas_angka([
        ("IPM Riau", fmt(latest["Riau"],2), str(int(latest["Tahun"]))),
        ("IPM nasional", fmt(latest["Nasional"],2), str(int(latest["Tahun"]))),
        ("Selisih Riau − nasional", tanda(latest["Riau"]-latest["Nasional"],2," poin"), str(int(latest["Tahun"]))),
    ])

    sosial, miskin_tab, kerja, gender_tab = st.tabs(['Pembangunan manusia', 'Kemiskinan', 'Ketenagakerjaan', 'Lapangan kerja & gender'])
    with sosial:
        with st.container(border=True, key="composition_sosial_ipm"):

            s1, s2 = st.columns([1, 1.14], gap="medium")
            with s1:
                fig = go.Figure()
                d = IPM_TREN.dropna(subset=["Nasional"])
                fig.add_trace(go.Scatter(x=d["Tahun"], y=d["Nasional"], name="Nasional", mode="lines+markers",
                                         line=dict(color=PEMBANDING, dash="dash", width=1.6),
                                         hovertemplate="Nasional %{x}: %{y:.2f}<extra></extra>"))
                fig.add_trace(go.Scatter(x=IPM_TREN["Tahun"], y=IPM_TREN["Riau"], name="Riau", mode="lines+markers+text",
                                         line=dict(color=AKSEN, width=2.6), text=[fmt(v, 2) for v in IPM_TREN["Riau"]],
                                         textposition="top center", textfont=dict(size=10, color=TEKS), cliponaxis=False,
                                         hovertemplate="Riau %{x}: %{y:.2f}<extra></extra>"))
                gaya(fig, 355, legenda=True)
                if TAHUN in IPM_TREN.Tahun.values:
                    fig.update_traces(marker_size=[9 if x==TAHUN else 5 for x in IPM_TREN.Tahun],selector=dict(name="Riau"))
                fig.update_xaxes(dtick=1, tickformat="d", showgrid=False)
                grafik("Indeks Pembangunan Manusia", "Riau dan nasional, 2020–2026", fig,
                       "BPS, seri IPM 2020–2026 (nasional) dan BPS Riau, seri IPM Riau 2020–2026")
                if TAHUN in (None,2026):
                    komp = " · ".join(f"{k} {v}" for k, v in IPM_KOMPONEN_2026.items())
                    st.markdown(f"<div class='g-sumber' style='margin-top:.5rem'>Komponen IPM Riau 2026: {e(komp)}</div>",
                                unsafe_allow_html=True)
            with s2:
                y_ipm = TH_LOKAL
                col_ipm=f"IPM {y_ipm}"
                ipm=DFV.dropna(subset=[col_ipm]).sort_values(col_ipm)
                if ipm.empty:
                    st.markdown(f"<div class='g-judul'>IPM kabupaten/kota · {y_ipm}</div>",unsafe_allow_html=True)
                    st.info("Data IPM daerah tersedia untuk 2020–2025.")
                    st.button("Lihat tahun 2024",on_click=atur_periode_2024,key="ipm_tersedia")
                else:
                    ref_ipm=IPM_RIAU_TAHUN.get(y_ipm)
                    nilai_ipm=ipm[col_ipm]
                    ramp=warna_ramp(nilai_ipm,AKSEN,.56)
                    warna_ipm=ramp if not SOROT else [AKSEN if n==SOROT else rgba(AKSEN,.38) for n in ipm.Daerah]
                    fig = go.Figure(go.Bar(x=nilai_ipm, y=ipm.Daerah, orientation="h",
                        marker_color=warna_ipm,width=.55 if len(ipm)>4 else .22,
                        text=[fmt(x,2) for x in nilai_ipm],textposition="none",
                        hovertemplate="<b>%{y}</b> · IPM %{text}<extra></extra>"))
                    gaya(fig,355)
                    fig.update_layout(meta={"wilayah":col_ipm},margin=dict(l=4,r=12,t=23,b=24),
                                      barcornerradius=4,dragmode=False)
                    fig.update_xaxes(range=[0,102],tickvals=[0,25,50,75,100],showgrid=True,fixedrange=True)
                    fig.update_yaxes(showgrid=False,tickfont=dict(size=11,color=TEKS),fixedrange=True)
                    for nama,v in zip(ipm.Daerah,nilai_ipm):
                        fig.add_annotation(x=101,y=nama,xanchor="right",showarrow=False,
                           text=f"<b>{fmt(v,2)}</b>",font=dict(color=TEKS if SOROT!=nama else AKSEN,size=11))
                    if ref_ipm is not None:
                        fig.add_vline(x=ref_ipm,line_color=PEMBANDING,line_dash="dash",line_width=1.8,
                              annotation_text=f"Riau {fmt(ref_ipm,2)}",annotation_position="top",annotation_font=dict(color=TEKS2,size=11))
                    grafik(f"IPM kabupaten/kota · {y_ipm}", "Klik batang untuk membuka profil daerah",fig,SB["ipm_kab"])

        detail_catatan("Catatan interpretasi", "Baca IPM bersama kemiskinan dan pengangguran. Tren serupa tidak membuktikan hubungan sebab akibat.")
    with miskin_tab:
        with st.container(border=True, key="composition_sosial_kemiskinan"):
            seksi("Kemiskinan")
            s3, s4 = st.columns([1.36, 1], gap="medium")
            with s3:
                mar = MISKIN_PANJANG[MISKIN_PANJANG["Periode"].str.startswith("Mar")]
                fig = go.Figure()
                for kol_, nm_, w_, ds in (("Desa", "Perdesaan", PEMBANDING, "dot"), ("Kota", "Perkotaan", PEMBANDING, "dash"),
                                          ("Riau", "Riau", AKSEN, "solid")):
                    xs_, ys_ = list(mar["Periode"].str[-4:].astype(int)), list(mar[kol_])
                    fig.add_trace(go.Scatter(x=xs_, y=ys_, name=nm_, mode="lines+markers",
                                             line=dict(color=w_, width=2.6 if nm_ == "Riau" else 1.5, dash=ds),
                                             marker=dict(size=5), hovertemplate=f"{nm_} Maret %{{x}}: %{{y:.2f}}%<extra></extra>"))
                gaya(fig, 350, legenda=True)
                fig.update_xaxes(dtick=1, tickformat="d", showgrid=False)
                fig.update_yaxes(ticksuffix="%")
                grafik("Penduduk miskin Riau", "persen penduduk, Maret 2020–2026", fig,
                       f"{_RDA25}, Tabel 4.6.1; 2025–2026: BPS, BRS Profil Kemiskinan")
                if TAHUN in (None,2026):
                    st.caption("Maret 2025 ke Maret 2026 · perkotaan turun 0,49 poin persentase dan perdesaan naik 0,40 poin. Riau naik 0,03 poin.")
                else:
                    z=mar.loc[mar.Periode==f"Mar {TAHUN}"].iloc[0]
                    st.caption(f"Maret {TAHUN} · perkotaan {fmt(z.Kota,2)}% · perdesaan {fmt(z.Desa,2)}% · Riau {fmt(z.Riau,2)}%")
            with s4:
                if TAHUN:
                    km, sbm, lm, rvm = f"Kemiskinan Mar {TH_LOKAL} (%)", SB["miskin_kab25" if TH_LOKAL==2025 else "miskin_kab"], f"Maret {TH_LOKAL}", DATA_TAHUN["groups"]["social"][1]["data"].get(str(TH_LOKAL))
                else:
                    km, sbm, lm, rvm = "Kemiskinan 2025 (%)", SB["miskin_kab25"], "2025", 6.16
                fig = bar_kab(km, lambda v: fmt(v, 2, suffix="%"), sbm, garis=rvm, garis_lbl=f"Riau {fmt(rvm, 2)}%")
                grafik("Penduduk miskin kabupaten/kota", f"persen penduduk, {lm}", fig, sbm)

    with kerja:
        with st.container(border=True, key="composition_sosial_kerja"):
            seksi("Ketenagakerjaan")
            s5, s6 = st.columns([.94, 1.22], gap="medium")
            with s5:
                tpt = {f"Agu {t}": v for t, v in TPT_TAHUNAN.items() if v is not None}
                for _, r_ in TPT_TREN.iterrows():
                    tpt[r_["Tahun"]] = r_["TPT"]
                fig = go.Figure(go.Scatter(x=list(tpt.keys()), y=list(tpt.values()), mode="lines+markers+text",
                                           line=dict(color=AKSEN, width=2.6), text=[fmt(v, 2) for v in tpt.values()],
                                           textposition="top center", textfont=dict(size=10, color=TEKS), cliponaxis=False,
                                           hovertemplate="%{x}: %{y:.2f}%<extra></extra>"))
                gaya(fig, 350)
                fig.update_yaxes(ticksuffix="%", range=[0, max(tpt.values()) * 1.3])  # mulai dari nol agar naik-turun tidak terlihat berlebihan
                grafik("Tingkat pengangguran terbuka Riau", "persen angkatan kerja, Agustus 2020–2026", fig,
                       "BPS Riau, Berita Resmi Statistik Keadaan Ketenagakerjaan (Sakernas Agustus 2020–2026)")
                if TAHUN in (None,2026):
                    st.caption("Agustus 2026 · 139,83 ribu penganggur. TPT turun 0,04 poin persentase dari Agustus 2025.")
            with s6:
                fig = bar_kab(KOL_TPT, lambda v: fmt(v, 2, suffix="%"), SB[SUM_TPT], garis=REF_TPT,
                              garis_lbl=f"Riau {fmt(REF_TPT,2)}%")
                grafik("Pengangguran terbuka kabupaten/kota", f"persen angkatan kerja, Agustus {TH_TPT}", fig, SB[SUM_TPT])

    with gender_tab:
        st.caption("Sakernas Agustus · lapangan usaha 2026 dan rincian menurut jenis kelamin 2025.")
        with st.container(border=True, key="composition_sosial_struktur_kerja"):
            seksi("Lapangan kerja dan gender")
            s7, s8 = st.columns([1.32, 1], gap="medium")
            with s7:
                d = LAPANGAN_KERJA.sort_values("Persen")
                fig = go.Figure(go.Bar(x=d["Persen"], y=d["Sektor"], orientation="h", marker_color=warna_ramp(d["Persen"], AKSEN, minimum=.53), width=.58,
                                       text=[fmt(v, 2, suffix="%") for v in d["Persen"]], textposition="outside",
                                       cliponaxis=False, textfont=dict(color=TEKS2, size=11),
                                       hovertemplate="%{y}: %{x:.2f}%<extra></extra>"))
                gaya(fig, 320)
                fig.update_xaxes(range=[0, d["Persen"].max() * 1.2], ticksuffix="%")
                fig.update_yaxes(showgrid=False, tickfont=dict(color=TEKS))
                grafik("Penduduk bekerja menurut lapangan usaha", "persen, Agustus 2026", fig,
                       "BPS Riau, Berita Resmi Statistik Sakernas Agustus 2026")
            with s8:
                fig = go.Figure()
                for jk, w_ in (("Laki-laki", PEMBANDING), ("Perempuan", AKSEN)):
                    d = TPT_GENDER[TPT_GENDER["Jenis kelamin"] == jk]
                    fig.add_trace(go.Bar(x=d["Periode"], y=d["TPT"], name=jk, marker_color=w_,
                                         text=[fmt(v, 2) for v in d["TPT"]], textposition="outside", cliponaxis=False,
                                         textfont=dict(color=TEKS2, size=11),
                                         hovertemplate=jk + " %{x}: %{y:.2f}%<extra></extra>"))
                gaya(fig, 320, legenda=True)
                fig.update_layout(barmode="group", bargap=.35)
                fig.update_yaxes(ticksuffix="%", range=[0, TPT_GENDER["TPT"].max() * 1.25])
                fig.update_xaxes(showgrid=False)
                grafik("Pengangguran terbuka menurut jenis kelamin", "persen, Agustus 2025", fig,
                       "BPS · TPT menurut jenis kelamin, Agustus 2025")
            seksi("Penduduk usia kerja di Riau · Agustus 2025")
            ringkas_angka([("Usia 15 tahun ke atas",fmt(TENAGA_KERJA["Penduduk usia kerja"]),"jiwa"),
                           ("Bekerja",fmt(TENAGA_KERJA["Bekerja"]),"jiwa"),
                           ("Partisipasi angkatan kerja",fmt(TENAGA_KERJA["TPAK Agu 2025 (%)"],2)+"%","penduduk usia kerja"),
                           ("Formal / informal",f"{TENAGA_KERJA['Formal (%)']}% / {TENAGA_KERJA['Informal (%)']}%","penduduk bekerja")])
            st.caption("BPS · Indikator Pasar Tenaga Kerja Indonesia, Agustus 2025 · Lampiran 1, 7, 8 dan 16.")

# ------------------------------------------------------------- KOMODITAS ---
if BAGIAN == "Komoditas":
    def pilih_sawit():
        klik = S.get("sebaran_sawit") or {}
        nama = klik.get("nama")
        if nama in DFV["Daerah"].values:
            fokus_nama(None if nama==S.get("fokus") else nama)
            dari_periode()

    peta_tab, sawit_tab, kebun_tab, pangan_tab, migas_tab = st.tabs(["Peta sawit", "Sawit antarprovinsi", "Perkebunan rakyat", "Kelapa, padi & sagu", "Minyak & gas"])
    with peta_tab:
        with st.container(border=True,key="kebun_riau"):
            heading,toggle=st.columns([1.55,1],gap="small",vertical_alignment="center")
            with toggle:
                def keep_metric():
                    if not S.get("metrik_sawit"): S["metrik_sawit"]=S.get("sawit_sebelumnya","Produksi")
                mode=st.segmented_control("Indikator sawit",["Produksi","Luas kebun"],default="Produksi",key="metrik_sawit",on_change=keep_metric,label_visibility="collapsed",width="stretch") or "Produksi"
            S["sawit_sebelumnya"]=mode
            prod="Sawit produksi 2024 (ton)"
            luas="Sawit luas 2024 (ha)"
            kol,unit,no,tag=(prod,"ton","5.3.2","produksi") if mode=="Produksi" else (luas,"ha","5.3.1","luas")
            urut=DFV.sort_values(kol,ascending=False).copy()
            total=int(KAB[kol].sum())
            jumlah=int(urut[kol].sum())
            urut["Porsi 12 wilayah (%)"]=100*urut[kol]/total
            focus=SOROT if SOROT in urut.Daerah.values else None
            nm=focus or urut.Daerah.iloc[0]
            val=int(urut.set_index("Daerah").at[nm,kol])
            rank=1+int((urut[kol]>val).sum())
            summary=f"{mode} sawit rakyat di {nm} mencapai {fmt(val)} {unit}, setara {fmt(100*val/total,2)}% dari jumlah 12 wilayah. {nm} menempati urutan ke-{rank} dari {len(urut)} wilayah terpilih."
            source=f"BPS Riau · Provinsi Riau Dalam Angka 2025 · Tabel {no} · Dinas Perkebunan Riau"
            note="Angka sementara 2024 untuk perkebunan rakyat. Warna mewakili total wilayah. Batas disederhanakan dan tidak menunjukkan letak kebun atau produktivitas."
            if kol==prod:
                note+=" Jumlah 12 baris pada dashboard ("+fmt(total)+" ton) berbeda dari angka 2024 pada Rumah Data Riau (5.576.113 ton). Porsi dihitung dari baris peta agar seragam."
            urls=guide.links("Kelapa sawit rakyat, "+tag,True,2024)
            if kol==prod:urls.append(["Rumah Data Riau · Pembanding provinsi","https://rumahdata.riau.go.id/dataset/produksi-perkebunan"])
            porsi=val*100/total
            ilustrasi=(f"Dari setiap 100 {unit} pada peta seluruh Riau, sekitar {arti.round_n(porsi)} {unit} "+("berasal dari " if kol==prod else "berada di ")+nm+".") if porsi>=1 else f"Porsi {nm} kurang dari 1 {unit} per 100 {unit} pada peta."
            lain=luas if kol==prod else prod
            rank_lain=1+int((urut[lain]>urut.set_index("Daerah").at[nm,lain]).sum())
            ilustrasi+=f" Untuk {'luas kebun' if kol==prod else 'produksi'}, {nm} berada di urutan ke-{rank_lain} dalam filter yang sama. Kebun terluas belum tentu menghasilkan produksi terbesar."
            btn=guide.tombol(mode+" sawit rakyat · 2024",summary,
                "Semakin pekat warna hijau, semakin besar nilainya. Abu-abu berarti di luar filter. Klik wilayah atau baris untuk memilih, klik lagi untuk melepas sorotan. Peringkat mengikuti filter. Penyebut porsi tetap jumlah 12 wilayah.",
                "Bandingkan sentra produksi dengan daerah yang memiliki kebun terluas. Keduanya dapat berbeda.",note,source,urls,GELAP,ilustrasi)
            with heading:
                st.markdown(f"<div class='sawit-head ri-anchor ri-zone'>{btn}<div class='g-judul'>Sebaran sawit rakyat</div><div class='g-sub'>2024 · Angka sementara · {len(urut)} wilayah</div></div>",unsafe_allow_html=True)
            rows=[dict(nama=r['Daerah'],prod=int(r[prod]),luas=int(r[luas])) for _,r in urut.iterrows()]
            PETA_SAWIT(geo=muat_geo(),centers=pusat_geo(),dark=GELAP,items=rows,metric="prod" if kol==prod else "luas",
                       total=total,maximum=int(KAB[kol].max()),subtotal=jumlah,active=focus,key="sebaran_sawit",on_change=pilih_sawit)
            source_col,download_col=st.columns([3,1],vertical_alignment="center")
            source_col.caption(f"BPS Riau · Tabel {no} · Warna menunjukkan total per wilayah, bukan lokasi kebun.")
            hasil=urut[["Daerah",prod,luas,"Porsi 12 wilayah (%)"]].rename(columns={"Porsi 12 wilayah (%)":"Porsi "+tag+" dari 12 wilayah (%)"}).round(4)
            hasil.insert(0,"Peringkat "+tag+" dalam pilihan",urut[kol].rank(ascending=False,method="min").astype(int))
            download_col.download_button("Unduh CSV",csv_bytes(hasil),f"sawit_rakyat_{tag}_2024.csv","text/csv",icon=":material/download:",key="csv_peta_sawit",width="stretch")
    def grafik_kebun(tabel,kol,judul,periode,sumber):
        d=tabel.sort_values(kol)
        satuan="ha" if "ha" in kol else "ton"
        fig=go.Figure(go.Bar(x=d[kol],y=d["Provinsi"],orientation="h",
               marker_color=[AKSEN if n=="Riau" else NETRAL for n in d["Provinsi"]],
               text=[fmt(v) for v in d[kol]],textposition="outside",cliponaxis=False,
               hovertemplate="%{y}<br>%{text} "+satuan+"<extra></extra>"))
        gaya(fig,322)
        fig.update_xaxes(range=[0,d[kol].max()*1.36],visible=False)
        fig.update_yaxes(showgrid=False,tickfont=dict(color=TEKS))
        grafik(judul,periode,fig,sumber)
    with sawit_tab:
        st.caption("Luas dan produksi berasal dari tahun berbeda. Kedua grafik tidak dapat dipakai untuk menghitung produktivitas.")
        with st.container(border=True,key="composition_komoditas_sawit"):
            k1,k2=st.columns(2,gap="medium")
            with k1:
                porsi=SAWIT_LUAS.set_index("Provinsi").loc["Riau","Luas (ha)"]/SAWIT_LUAS_NASIONAL
                grafik_kebun(SAWIT_LUAS,"Luas (ha)","Luas kebun kelapa sawit",f"hektare · 2023 · Riau {fmt(100*porsi,2)}% dari luas nasional","BPS · Statistik Kelapa Sawit Indonesia 2023, Tabel 3.4.2")
            with k2:
                grafik_kebun(SAWIT_PROD,"Produksi (ton)","Produksi minyak sawit (CPO)","ton · 2024 · angka sementara","Kementan · Analisis Kinerja Perdagangan Kelapa Sawit 2025, Tabel 4.1")
    with kebun_tab:
        if SOROT:ringkas_angka(items)
        with st.container(border=True, key="composition_komoditas_perkebunan"):
            seksi("Perkebunan rakyat")
            k3, k4 = st.columns([1.23, 1], gap="medium")
            with k3:
                fig = bar_kab("Sawit produksi 2024 (ton)", lambda v: fmt(v, 0), skala=1000, sumber=SB["sawit_kab"], hover_unit=" ribu ton")
                grafik("Produksi sawit perkebunan rakyat per kabupaten/kota", "ribu ton, 2024", fig, SB["sawit_kab"])
            with k4:
                fig = bar_kab("Karet produksi 2024 (ton)", lambda v: fmt(v, 1), skala=1000, sumber=SB["sawit_kab"], hover_unit=" ribu ton")
                grafik("Produksi karet perkebunan rakyat per kabupaten/kota", "ribu ton, 2024", fig, SB["sawit_kab"])

    with pangan_tab:
        with st.container(border=True, key="composition_komoditas_pangan"):
            grafik_kebun(KOPRA,"Produksi (ton)","Produksi kelapa di lima provinsi","ton kopra · 2024 · angka sementara","Kementan · Analisis Kinerja Perdagangan Kelapa 2025, Tabel 4.1")
            seksi("Kelapa dan padi")
            k5, k6 = st.columns([.94, 1.22], gap="medium")
            with k5:
                fig = bar_kab("Kelapa produksi 2024 (ton)", lambda v: fmt(v, 1), skala=1000, sumber=SB["sawit_kab"],
                              hover_unit=" ribu ton")
                grafik("Produksi kelapa rakyat per kabupaten/kota", "ribu ton, 2024", fig, SB["sawit_kab"])
                porsi = pd.DataFrame({"Keterangan": list(KELAPA_PORSI.keys()),
                                      "Porsi": [fmt(v, 2, suffix="%") for v in KELAPA_PORSI.values()]})
                porsi["Keterangan"] = porsi["Keterangan"].str.replace(" dlm ", " dalam ")
                tabel_html(porsi, kolom_angka={"Porsi"})
                st.markdown("<div class='g-sumber' style='margin-top:.3rem'>Sumber: Kementerian Pertanian, Outlook Kelapa 2025"
                            "</div>", unsafe_allow_html=True)
            with k6:
                fig = bar_kab("Padi produksi 2024 (ton)", lambda v: fmt(v, 1), skala=1000, sumber=SB["padi_kab"], hover_unit=" ribu ton")
                grafik("Produksi padi per kabupaten/kota", "ribu ton gabah kering giling, 2024", fig, SB["padi_kab"])
                pd_ = PADI.copy()
                pd_ = pd.DataFrame({"Tahun": pd_["Tahun"], "Luas panen (ribu ha)": [fmt(v, 2) for v in pd_["Luas panen (ribu ha)"]],
                                    "Produksi GKG (ribu ton)": [fmt(v, 2) for v in pd_["Produksi GKG (ribu ton)"]],
                                    "Beras (ribu ton)": [fmt(v, 2) for v in pd_["Beras (ribu ton)"]]})
                tabel_html(pd_, kolom_angka=set(pd_.columns[1:]))
                st.caption("BPS Riau · angka tetap 2024 dan 2025. Kenaikan produksi GKG sebesar 10,01 ribu ton.")

            sag=DFV.dropna(subset=["Sagu rakyat 2024 (ton)"])
            if not sag.empty:
                sg1,sg2=st.columns([1.1,1])
                with sg1:
                    fig=bar_kab("Sagu rakyat 2024 (ton)",lambda v:fmt(v,0),SB["sagu"],df=sag,tinggi=244,hover_unit=" ton")
                    grafik("Produksi sagu rakyat","Ton · 2024 · daerah dengan data",fig,SB["sagu"])
                with sg2:
                    meranti=int(KAB.set_index("Daerah").at["Kepulauan Meranti","Sagu rakyat 2024 (ton)"])
                    st.markdown("<div class='pr-title'>Sentra sagu Riau</div>",unsafe_allow_html=True)
                    st.markdown(f"""<div class="audit-story"><b>{fmt(meranti/SAGU_RIAU*100,2)}%</b>
                    <p>Porsi Kepulauan Meranti dalam produksi sagu rakyat Riau tahun 2024. Meranti mencatat {fmt(meranti)} dari {fmt(SAGU_RIAU)} ton.</p></div>""",unsafe_allow_html=True)
                    st.caption("[Pemkab Meranti](https://bpkad.merantikab.go.id/berita/pemkab-meranti-bidik-investasi-dan-perluasan-pasar-ekspor-di-imt-trade-investment-fair) menyebut sekitar 267 ribu ton per tahun. Lihat ⓘ untuk catatan verifikasi.")
            else:st.caption("Tabel produksi sagu rakyat tidak memuat nilai untuk wilayah yang dipilih.")
    with migas_tab:
        with st.container(border=True,key="composition_komoditas_migas"):
            seksi("Minyak dan gas bumi")
            k7,k8=st.columns([1.2,1],gap="medium")
            with k7:
                oil=MIGAS["lifting_nasional"]
                fig=go.Figure(go.Bar(x=list(map(str,oil)),y=list(oil.values()),marker_color=[NETRAL,AKSEN],
                   text=[fmt(v) for v in oil.values()],textposition="outside",hovertemplate="%{x} · %{text} barel/hari<extra></extra>"))
                gaya(fig,220)
                fig.update_xaxes(type="category")
                fig.update_yaxes(range=[0,760000])
                grafik("Lifting minyak nasional","rata-rata barel per hari · realisasi tahunan",fig,"Laporan Keuangan Pemerintah Pusat 2025 (audited), realisasi 2024 dan 2025")
                st.caption("Rincian Blok Rokan tidak ditampilkan karena angka lifting yang sebanding belum terkonfirmasi.")
            with k8:
                d = pd.DataFrame(MIGAS["tumbuh_tambang"], columns=["Periode", "Tumbuh"])
                fig = go.Figure(go.Bar(x=d["Periode"], y=d["Tumbuh"], marker_color=NEG,
                                       text=[fmt(v, 2, suffix="%") for v in d["Tumbuh"]], textposition="outside",
                                       cliponaxis=False, textfont=dict(color=TEKS2, size=11),
                                       hovertemplate="%{x}: %{y:.2f}%<extra></extra>"))
                gaya(fig, 220)
                fig.update_yaxes(ticksuffix="%", range=[d["Tumbuh"].min() * 1.4, 0.5])
                fig.update_xaxes(showgrid=False)
                grafik("Pertumbuhan sektor pertambangan dan penggalian", "y-on-y, persen, 2026", fig,
                       "BPS Riau, Berita Resmi Statistik PDRB Tw I–III 2026 (lapangan usaha)")

# ------------------------------------------------------------------ DATA ---
if BAGIAN == "Data & sumber":
    from sumber_data import panel_bukti
    panel_bukti()
    with st.container(key="pusat_unduh"):
        xb=xlsx_bytes()
        d1,d2,d3,d4=st.columns(4,gap="small")
        if xb:
            d1.download_button("Excel lengkap",xb,"data_riau_gabungan.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",key="unduh_xlsx",icon=":material/download:",type="primary",width="stretch")
        else:d1.caption("Pasang openpyxl untuk mengunduh Excel.")
        for col,df,judul,file,key in [
            (d2,tabel_kabupaten(),"CSV wilayah","kabupaten_kota","unduh_kab"),
            (d3,seri_kabupaten(),"CSV tren daerah","seri_kabupaten_kota","unduh_seri"),
            (d4,seri_provinsi(),"CSV provinsi","provinsi","unduh_prov")]:
            col.download_button(judul,csv_bytes(df),file+".csv","text/csv",key=key,icon=":material/download:",width="stretch",help="Unduh seluruh data tanpa filter pratinjau")
    with st.container(key="pratinjau_data",border=True):
        tk=tabel_kabupaten()
        def kolom(prefix):
            return [i for i,n in enumerate(tk.columns) if n.startswith(prefix)]
        id_ipm=tk.columns.get_loc("IPM 2025")
        id_kem=tk.columns.get_loc("Penduduk miskin 2025 (%)")
        id_pdrb=tk.columns.get_loc("PDRB per kapita ADHB 2024 (juta Rp)")
        bidang={
           "Ringkasan":[1,3,7,id_ipm,id_kem,id_pdrb],
           "Wilayah & penduduk":[1,0,*range(2,17),*kolom(("Lintang","Bujur"))],
           "IPM":[1,*kolom("IPM ")],
           "Kemiskinan":[1,*kolom("Penduduk miskin")],
           "Ekonomi & tenaga kerja":[1,*kolom(("PDRB","Pertumbuhan","Tingkat ","UMK"))],
           "Komoditas":[1,*kolom(("Kelapa","Karet","Padi","Sagu"))],
           "Semua kolom":[1,0,*range(2,len(tk.columns))]}
        jud,opt,cari = st.columns([1.45,1.05,1.15],gap="small",vertical_alignment="center")
        jud.markdown("<div class='pr-title'>Data kabupaten dan kota</div>",unsafe_allow_html=True)
        grup=opt.selectbox("Kelompok data",list(bidang),key="topik_data",label_visibility="collapsed")
        q=cari.text_input("Cari wilayah",placeholder="Cari wilayah atau ibu kota",key="cari_data",label_visibility="collapsed",icon=":material/search:").strip()
        mask = (tk["Kabupaten/Kota"].str.contains(q,case=False,regex=False)|tk["Ibu kota"].str.contains(q,case=False,regex=False))
        ids=bidang[grup]
        tkd=tk.loc[mask].iloc[:,ids].copy()
        tkd.iloc[:,0]=KAB.loc[mask,"Daerah"].values
        if "Julukan" in tkd:
            tkd["Julukan"]=tkd["Julukan"].replace("n/a","Belum terverifikasi")
        angka=[]
        for i in ids:
            c_=tk.columns[i]
            if pd.api.types.is_numeric_dtype(tk[c_]):
                dd=0 if i in (0,6,7,10,11,12,13,14,15,16) or c_.startswith("UMK 2026") else 2
                tkd[c_]=[fmt(v,dd) if pd.notna(v) else ("Tidak berlaku" if c_.startswith("Jarak") else "—") for v in tkd[c_]]
                angka.append(c_)
        labels={tk.columns[1]:"Kabupaten / kota",tk.columns[7]:"Penduduk 2025¹",tk.columns[id_kem]:"Miskin 2025 (%)",tk.columns[id_pdrb]:"PDRB/kapita 2024 (juta Rp)"}
        if id_pdrb in ids:catatan_pdrb()
        if grup!="Ringkasan": labels={tk.columns[1]:"Kabupaten / kota"}
        tkd.rename(columns=labels,inplace=True)
        angka=[labels.get(n,n) for n in angka]
        st.markdown(f"<div class='data-meta'><span>{len(tkd)} dari {len(tk)} wilayah</span><span>{len(ids)} dari {len(tk.columns)} kolom</span><span>Unduhan mencakup seluruh baris</span></div>",unsafe_allow_html=True)
        if tkd.empty:
            st.info("Wilayah tidak ditemukan. Coba ketik sebagian namanya.")
        else:
            tabel_html(tkd,kolom_angka=angka,tinggi=510)
        st.markdown("<div class='data-foot'>¹ Proyeksi penduduk BPS dalam jiwa. PDRB per kapita memakai harga berlaku.</div>" if grup=="Ringkasan" else "<div class='data-foot'>Periode dan satuan tertera pada judul kolom. Geser tabel untuk melihat kolom lainnya.</div>",unsafe_allow_html=True)
    with st.container(key="catatan_data"):
        st.markdown("<div class='pr-title'>Keterangan dan referensi</div>",unsafe_allow_html=True)
        st.caption("Data sampai 2026. Penduduk 2025 menggunakan proyeksi BPS. UMP dan UMK mengikuti ketetapan pemerintah.")
        with st.expander("Keterangan kolom, satuan dan sumber"):
            tabel_html(keterangan_kolom(), tinggi=420)
        with st.expander("Indikator tingkat provinsi"):
            sp=seri_provinsi()
            sp["Nilai"]=[fmt(v,0 if float(v).is_integer() else 2) for v in sp["Nilai"]]
            tabel_html(sp,kolom_angka={"Nilai"},tinggi=420)
        with st.expander(f"Daftar sumber ({len(SUMBER)})"):
          st.markdown("<ol style='font-size:.84rem;line-height:1.55;color:var(--teks2)'>"
                    + "".join(f"<li>{e(t)}<br><a href='{e(u)}' target='_blank' style='font-size:.76rem;overflow-wrap:anywhere'>{e(u.split('/')[2] if u.startswith('http') else u)}</a></li>"
                              for t, u in SUMBER) + "</ol>", unsafe_allow_html=True)
        with st.expander("Pemeriksaan data dan catatan cakupan"):
            tabel_html(catatan_na())
        with st.expander("Istilah dan cara membaca"):
          st.markdown("""<ul style='font-size:.86rem;line-height:1.6;color:var(--teks2)'>
<li>ADHB = atas dasar harga berlaku; ADHK = atas dasar harga konstan (untuk pertumbuhan riil).</li>
<li>y-on-y = dibanding periode yang sama tahun sebelumnya; c-to-c = kumulatif setahun.</li>
<li>Seri IPM kabupaten/kota memakai metode baru dan dimulai 2020; IPM Riau 2020–2026 dari rilis BPS Riau.</li>
<li>Persentase penduduk miskin kabupaten/kota adalah kondisi Maret; angka 2025 berasal dari tabel BPS Riau.</li>
<li>Angka sangat sementara (PDRB 2024) dapat direvisi BPS. Padi 2025 sudah memakai angka tetap.</li>
<li>Peringkat di halaman daerah mengikuti urutan indikator di antara 12 kabupaten/kota (tertinggi untuk IPM, PDRB per kapita,
pertumbuhan dan UMK; terendah untuk kemiskinan dan pengangguran). Urutan bukan penilaian kesejahteraan keseluruhan.</li>
<li>Batas wilayah pada peta disederhanakan dan hanya untuk visualisasi, bukan batas resmi.</li></ul>""",
                    unsafe_allow_html=True)

kaki()

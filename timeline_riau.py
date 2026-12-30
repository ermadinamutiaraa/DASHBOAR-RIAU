"""Timeline actual project data, without invented observations or interpolation."""
import json
import base64
from pathlib import Path
import pandas as pd
from data_riau import (KAB, IPM_TREN, MISKIN_MAR_RIAU, MISKIN_TREN, TPT_TAHUNAN,
                       TPT_TREN, TUMBUH_TAHUNAN, PROV, PDRBKAP_RIAU, UMP_TAHUNAN,
                       UMP, IPM_KAB, MISKIN_KAB, PDRBKAP_KAB, muat_geo, pusat_geo, SB)

def clean(d):
    return {str(k): None if pd.isna(v) else float(v) for k, v in d.items() if int(k)>=2020}

def build_payload():
    mar = dict(MISKIN_MAR_RIAU)
    tpt = dict(TPT_TAHUNAN)
    tpt.update({int(s[-4:]):v for s,v in zip(TPT_TREN["Tahun"], TPT_TREN["TPT"])})
    annual_growth = dict(TUMBUH_TAHUNAN); annual_growth[2025] = PROV["growth_2025"]
    ump = dict(UMP_TAHUNAN)
    ump.update({int(t):v for t,v in zip(UMP["Tahun"], UMP["UMP"])})
    def metric(title, unit, values, color, source, precision=2):
        return dict(title=title, unit=unit, data=clean(values), color=color, source=source, precision=precision)
    groups = dict(
        social=[
            metric("Indeks Pembangunan Manusia","indeks", dict(zip(IPM_TREN["Tahun"],IPM_TREN["Riau"])), "#3867EF", "BPS · IPM, metode baru"),
            metric("Penduduk miskin","%", mar, "#EF8735", "BPS · Kemiskinan, Maret"),
            metric("Pengangguran terbuka","%", tpt, "#05A89B", "BPS · Sakernas, Agustus")],
        economy=[
            metric("Pertumbuhan ekonomi","%", annual_growth, "#3867EF", "BPS · PDRB tahunan c-to-c"),
            metric("PDRB per kapita","juta Rp", PDRBKAP_RIAU, "#A05AD7", "BPS · PDRB ADHB per kapita",2),
            metric("Upah minimum provinsi","juta Rp", {k:v/1e6 for k,v in ump.items()}, "#05A89B", "SK Gubernur · UMP")])
    rec=KAB.set_index("Daerah")
    regions={}
    for n in rec.index:
        m= MISKIN_KAB.loc[n].to_dict();m[2025]=rec.loc[n,"Kemiskinan 2025 (%)"]
        g= PDRBKAP_KAB.loc[n].to_dict()
        regions[n]=[
            metric("Indeks Pembangunan Manusia","indeks",IPM_KAB.loc[n].to_dict(),"#3867EF","BPS · IPM kabupaten/kota"),
            metric("Penduduk miskin","%",m,"#EF8735","BPS · Kemiskinan Maret kabupaten/kota"),
            metric("PDRB per kapita","juta Rp",g,"#05A89B","BPS · Tabel 13.2.5 · 2024 sangat sementara",2)
        ]
    return {"groups":groups,"regions":regions,"geo":muat_geo(),"centers":pusat_geo(),
            "types":{n:rec.loc[n,"Jenis"] for n in rec.index}}
def ringkasan_kelompok(regions):
    from statistics import median
    hasil = []
    for ix, model in enumerate(next(iter(regions.values()))):
        data = {}
        for y in model['data']:
            values = [row[ix]['data'].get(y) for row in regions.values()]
            valid = [v for v in values if v is not None]
            data[y] = median(valid) if valid else None
        hasil.append(dict(model, data=data, source="Median · " + model['source']))
    return hasil

def html_timeline(dark=False, region="Provinsi Riau", year=None, allowed=None, state=None, profile=False):
    p=build_payload();p.update(dark=bool(dark),initial=region,initialYear=year)
    if allowed is not None:
        p["regions"] = {k:v for k,v in p["regions"].items() if k in allowed}
        p["groups"]["social"] = ringkasan_kelompok(p["regions"])
    p.update(state=state or {}, profile=profile, aggregate=("Median " + p["types"][next(iter(p["regions"]))].lower()) if allowed else "Provinsi Riau")
    import panduan, interpretasi
    for area,grp in [*p['groups'].items(),*p['regions'].items()]:
        for m in grp:
            m["meaning"]={y:interpretasi.indikator(m['title'],v,y,median=bool(allowed and area=="social"),juta=True) for y,v in m["data"].items()}
    def explain(m,local):
        _,use,note=panduan.topic(m["title"],local)
        m.update(usage=use,note=note,refs={y:panduan.refs(m["title"],local,y) for y in m["data"]})
    p["regionalHelp"]=[]
    for m in next(iter(p["regions"].values())):
        meta=m.copy()
        explain(meta,True)
        p["regionalHelp"].append({k:meta[k] for k in ["usage","note","refs"]})
    for k,grp in p["groups"].items():
        for m in grp:explain(m,bool(allowed and k=="social"))
    root=Path(__file__).resolve().parent
    fonts = "".join("@font-face{font-family:'Plex Riau';font-weight:"+weight+";src:url(data:font/woff;base64,"+base64.b64encode((root/"static/fonts"/name).read_bytes()).decode()+") format('woff');font-display:swap;}" for name, weight in [("Plex-Regular.woff","400"),("Plex-Bold.woff","700")])
    return (root/"timeline_riau.html").read_text(encoding="utf8").replace("/*__GUIDE__*/",panduan.JS).replace("/*__FONT__*/",fonts).replace("/*__PAYLOAD__*/",json.dumps(p,ensure_ascii=False,allow_nan=False).replace("</","<\\/"))

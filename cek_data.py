"""Uji konsistensi untuk edisi 2020–2026. Jalankan dengan python cek_data.py."""
from pathlib import Path
from math import isclose
from statistics import correlation
import pandas as pd
import data_riau as d
from timeline_riau import build_payload

def cek():
    folder = Path(__file__).resolve().parent / "data"
    xls = pd.read_excel(folder / "data_riau_gabungan.xlsx",sheet_name=None,keep_default_na=False)
    for nama, fn in d.LEMBAR:
        src = fn().fillna("").astype(str)
        dst = xls[nama].astype(str)
        assert list(src.columns)==list(dst.columns) and src.shape==dst.shape, nama
        for c in src:
            for v,w in zip(src[c],dst[c]):
                if v!=w:
                    assert isclose(float(v),float(w),abs_tol=1e-8),(nama,c,v,w)
    def csv(n):
        return pd.read_csv(folder/(n+'.csv'),sep=';',decimal=',')
    df = csv('seri_kabupaten_kota')
    wide = csv('kabupaten_kota').set_index("Kabupaten/Kota")
    p = csv('provinsi')
    assert not p.duplicated(["Indikator","Wilayah","Periode"]).any()
    assert not df.duplicated(["Indikator","Tahun","Kode wilayah BPS"]).any()
    assert not df.Nilai.isna().any() and len(df)==204
    assert wide.index.nunique()==12 and wide["Jumlah pulau"].sum()==144
    assert list(wide.index[wide["Jarak ke Pekanbaru (km)"].isna()])==["Kota Pekanbaru"]
    assert wide.select_dtypes('number').isna().sum().sum()==8
    sg=wide["Sagu rakyat, produksi 2024 (ton)"]
    assert sg.count()==5 and sg.sum()==286985 and sg.loc["Kabupaten Kepulauan Meranti"]==267092
    assert set(d.muat_geo())==set(d.KAB.Daerah)==set(d.pusat_geo())
    for metric,expected,top in [("Sawit produksi 2024 (ton)",5441040,"Rokan Hulu"),("Sawit luas 2024 (ha)",2296479,"Kampar")]:
        values=d.KAB.set_index("Daerah")[metric]
        assert values.count()==12 and values.sum()==expected and values.idxmax()==top
        assert isclose((values/expected).sum(),1)
    a=d.audit_angka()
    assert not a.Catatan.str.startswith("Nilai berubah").any()
    assert a.Status.eq("Perlu cek").sum()==0
    assert a.loc[a.Status.isin(["BPS","Instansi","Rilis pemerintah","Dihitung"]),"Tautan"].str.startswith("https://").all()
    assert d.tabel_kabupaten().shape==(12,50)
    assert wide['Tingkat pengangguran terbuka Agustus 2025 (%)'].count()==12
    assert d.PADI.iloc[-1]["Produksi GKG (ribu ton)"]==232.07
    assert d.KAB.loc[d.KAB.Daerah=="Kampar","UMK 2026 (Rp)"].item()==3898211
    assert not df.Status.eq("Perlu cek").any() and not p.Status.eq("Perlu cek").any()
    changes=pd.read_csv(folder.parent/"Perubahan_37.csv",sep=";",dtype=str,keep_default_na=False)
    assert changes.Tindakan.value_counts().to_dict()=={"Ganti periode":30,"Cocok setelah pembulatan":6,"Dikeluarkan":1}
    assert len(a)==771 and len(df[df.Tahun==2025])==24
    assert not a.duplicated(["Kelompok","Indikator","Wilayah","Periode"]).any()
    assert not any("PDRB per kapita ADHB 2025" in col for col in wide)
    assert d.TENAGA_KERJA["Formal (%)"]+d.TENAGA_KERJA["Informal (%)"]==100
    assert d.MIGAS["lifting_nasional"]=={2024:579660,2025:605860}
    for _,r in changes[changes.Tindakan!="Dikeluarkan"].iterrows():
        hit=a[(a.Wilayah==r.Wilayah)&(a.Periode==r["Periode aktif"])&(a.Tautan==r.Tautan)&(a.Satuan==r.Satuan)]
        assert any(isclose(float(v.replace(".","").replace(",",".")),float(r["Nilai aktif"].replace(",",".")),abs_tol=0.005) for v in hit.Nilai),r
    assert not any(a.Tautan.str.contains("databoks|cnbcindonesia|riau24",case=False))
    data=build_payload()
    assert len(data["regions"])==12
    for n,m in data["regions"].items():
        nama = data["types"][n]+" "+n
        for i,key in enumerate(("IPM","Penduduk miskin Maret","PDRB per kapita ADHB")):
            vals = m[i]["data"]
            assert set(map(int,vals))==set(range(2020,2025 if i==2 else 2026))
            for y,v in vals.items():
                col = [f"IPM {y}",f"Penduduk miskin Maret {y} (%)" if y!='2025' else 'Penduduk miskin 2025 (%)',f"PDRB per kapita ADHB {y} (juta Rp)"][i]
                item=df[(df["Kabupaten/Kota"]==nama)&(df.Tahun==int(y))&(df.Indikator==key)]
                assert len(item)==1 and isclose(v,item.Nilai.item()) and isclose(v,wide.loc[nama,col]),(n,y,key)
    meta=[("IPM","","social",0),("Persentase penduduk miskin","Mar ","social",1),
          ("Tingkat pengangguran terbuka","Agu ","social",2),
          ("Pertumbuhan ekonomi setahun (c-to-c)","","economy",0),
          ("PDRB per kapita ADHB","","economy",1),("Upah minimum provinsi","","economy",2)]
    for key,prefix,group,i in meta:
        vals=data["groups"][group][i]["data"]
        assert set(map(int,vals))==set(range(2020,2027 if group=="social" or i==2 else 2026))
        for y,v in vals.items():
            row=p[(p.Indikator==key)&(p.Wilayah=="Riau")&(p.Periode==prefix+y)]
            assert len(row)==1 and isclose(row.Nilai.item(), v*(1e6 if key=="Upah minimum provinsi" else 1)),(key,y)
    x,y=wide['IPM 2025'],wide['Penduduk miskin 2025 (%)']
    assert round(correlation(x,y),3)==-.585 and round(correlation(x.rank(),y.rank()),3)==-.643
    print("Lulus. Sembilan lembar Excel, 204 observasi daerah, enam seri provinsi, Pearson dan Spearman 2025.")
if __name__=="__main__":
    cek()

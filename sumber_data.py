"""Indeks rujukan per observasi."""
import streamlit as st
import pandas as pd
import data_riau as d

def panel_bukti():
    a=d.audit_angka()
    jumlah=a.Status.value_counts()
    jml=jumlah.get("Perlu cek",0)
    info=f"{jml} angka perlu diperiksa" if jml else "Pemeriksaan 37 angka selesai"
    with st.container(border=True,key="audit_panel"):
        st.markdown("<div class='pr-title'>Telusuri angka</div>",unsafe_allow_html=True)
        x,y,z=st.columns([1.45,1,1],gap="small")
        q=x.text_input("Cari indikator atau wilayah",placeholder="Misalnya IPM, Kampar, sagu",key="audit_query")
        status=y.selectbox("Status",["Semua status"]+list(jumlah.index),key="audit_status")
        waktu=z.selectbox("Tahun",["Semua tahun"]+[str(t) for t in range(2026,2019,-1)],key="audit_waktu")
        data=a
        if status!="Semua status":data=data[data.Status==status]
        if waktu!="Semua tahun":data=data[data.Periode.str.contains(waktu,regex=False)|data.Indikator.str.contains(waktu,regex=False)]
        for token in q.lower().split():
            data=data[data[["Indikator","Wilayah","Kelompok","Periode"]].agg(" ".join,axis=1).str.contains(token,case=False,regex=False)] if not data.empty else data
        st.markdown(f"<div class='audit-totals'><strong>{len(data)} hasil</strong><span>{info}</span></div>",unsafe_allow_html=True)
        if len(data):
            st.dataframe(data[["Indikator","Wilayah","Periode","Nilai","Status","Tautan","Satuan","Sumber","Catatan"]],
                hide_index=True,width="stretch",height=min(289,len(data)*35+42),
                column_config={"Tautan":st.column_config.LinkColumn("Rujukan",display_text="Buka ↗",width=80),
                "Indikator":st.column_config.TextColumn(width=247),"Periode":st.column_config.TextColumn(width=108),
                "Wilayah":st.column_config.TextColumn(width=140),"Nilai":st.column_config.TextColumn(width=96),
                "Status":st.column_config.TextColumn(width=121),"Catatan":st.column_config.TextColumn(width=510)})
        else:st.info("Tidak ada yang cocok. Coba hapus salah satu kata atau filter.")
        left,right=st.columns([3,1.1],vertical_alignment="center")
        with left:
            with st.expander("Cara membaca status"):
                st.write("BPS dan Instansi berarti nilai dicocokkan dengan publikasi atau tabel lembaga terkait. Rilis pemerintah berarti keterangan resmi yang mengutip lembaga penghasil. Dihitung memakai komponen yang tercantum di catatan.")
                st.write("Perlu cek berarti tabel asli belum terkonfirmasi. Kosong menandai entri tanpa nilai, termasuk yang tidak berlaku. Keterangan mencakup julukan dan titik peta perkiraan. Informasi wisata dan budaya terpisah dari pemeriksaan statistik.")
                st.caption("Tautan PDF BPS dapat berganti. Jika tautan kedaluwarsa, cari judul dan nomor tabel di kolom Sumber.")
        right.download_button("CSV hasil",d.csv_bytes(data),"jejak_angka_riau.csv","text/csv",key="unduh_jejak",width="stretch",disabled=data.empty,icon=":material/download:")

    with st.expander("Perubahan pada 37 angka"):
        from pathlib import Path
        path=Path(__file__).with_name("Perubahan_37.csv")
        df=pd.read_csv(path,sep=";",dtype=str,keep_default_na=False)
        st.write("6 angka produksi minyak sawit cocok setelah pembulatan. Sebanyak 30 angka memakai periode lain yang memiliki rujukan resmi. Lifting Blok Rokan dikeluarkan dari perbandingan.")
        st.dataframe(df,hide_index=True,width="stretch",height=280,column_config={"Tautan":st.column_config.LinkColumn("Rujukan daring",display_text="Buka ↗")})
        st.download_button("Unduh riwayat perubahan",path.read_bytes(),path.name,"text/csv")


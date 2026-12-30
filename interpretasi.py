"""Makna nilai yang terlihat pada pilihan pengguna. Semua angka berasal dari seri grafik."""
from math import isfinite, floor
from data_riau import fmt

def round_n(x):
    return fmt(floor(x + .50000001))

def kategori(v):
    return "sangat tinggi" if v>=80 else "tinggi" if v>=70 else "sedang" if v>=60 else "rendah"

def indikator(t,v,periode='',median=False,juta=False):
    t=t.lower()
    if v is None or not isfinite(v):
        return "Angka pada periode ini belum tersedia. Kekosongan data tidak menunjukkan nilai nol."
    if median:
        return "Ini nilai tengah setelah daerah diurutkan. Setidaknya separuh daerah berada pada atau di bawah nilai ini dan setidaknya separuh pada atau di atasnya. Setiap daerah memiliki bobot yang sama, berapa pun jumlah penduduknya."
    if 'ipm' in t or 'pembangunan manusia' in t:
        return f"IPM {fmt(v,2)} masuk kategori {kategori(v)}. Skor ini merangkum kesehatan, pendidikan, dan standar hidup. Untuk mengetahui aspek mana yang paling berubah, lihat masing-masing komponen IPM."
    if 'miskin' in t or 'kemiskinan' in t:
        return f"Dari setiap 1.000 penduduk, sekitar {round_n(v*10)} orang memiliki pengeluaran per kapita per bulan di bawah garis kemiskinan. Angka ini belum menunjukkan seberapa jauh pengeluaran mereka dari garis kemiskinan."
    if 'pengangguran' in t or 'tpt' in t:
        return f"Dari setiap 1.000 orang dalam angkatan kerja, sekitar {round_n(v*10)} orang tergolong penganggur. Penghitungan hanya mencakup angkatan kerja, yaitu penduduk yang bekerja atau tergolong penganggur."
    if 'partisipasi' in t or 'tpak' in t:
        return f"Dari setiap 1.000 penduduk usia kerja, sekitar {round_n(v*10)} orang masuk angkatan kerja, baik yang sudah bekerja maupun yang menganggur."
    if 'kapita' in t:
        return f"Jika nilai tambah ekonomi selama setahun dibagi jumlah penduduk, hasilnya sekitar Rp{fmt(v,2)} juta per orang pada harga berlaku. Angka ini bisa naik karena perubahan harga, meskipun volume produksi tetap."
    if 'inflasi' in t:
        return f"Sebagai ilustrasi, paket konsumsi yang mengikuti perubahan indeks harga dan bernilai Rp100.000 setahun sebelumnya kini setara sekitar Rp{fmt(100000+v*1000)}. Harga setiap barang bisa berubah dengan laju berbeda."
    if 'pertumbuhan' in t or 'pertambangan' in t:
        base="triwulan yang sama tahun sebelumnya" if 'tw ' in str(periode).lower() or 'triwul' in t or 'pertambangan' in t else "tahun sebelumnya"
        obj="nilai tambah riil sektor pertambangan dan penggalian" if 'pertambangan' in t else "PDRB riil daerah"
        arah="menyusut" if v<0 else "bertambah" if v>0 else "tetap"
        return f"Jika {obj} pada {base} dianggap 100, nilainya pada periode ini menjadi {fmt(100+v,2)}. Artinya, kegiatan ekonomi {arah} setelah pengaruh perubahan harga dikeluarkan."
    if 'upah' in t or 'umk' in t or 'ump' in t:
        return f"Sekitar Rp{fmt(v if not juta else v*1e6)} per bulan menjadi acuan upah minimum bagi pekerja yang tercakup. Besaran ini tidak menunjukkan gaji rata-rata atau daya beli pekerja."
    if 'kepadatan' in t:
        return f"Setiap 1 km² wilayah rata-rata dihuni sekitar {round_n(v)} orang. Kepadatan di permukiman tertentu bisa jauh lebih tinggi karena penduduk tidak tersebar merata."
    if 'penduduk' in t:
        return f"Sekitar {fmt(v)} orang diproyeksikan tinggal di wilayah ini. Jumlah penduduk membantu memperkirakan kebutuhan layanan, sedangkan kepadatan juga memperhitungkan luas wilayah."
    if 'lifting' in t:
        return f"Dalam satu hari, rata-rata {fmt(v)} barel minyak siap dijual di seluruh Indonesia. Angka tahunan pada grafik ini menyatakan rata-rata per hari, sehingga tidak bisa dibaca sebagai total satu tahun."
    return ""

def selisih(v,ref,unit,des=2,nama='Riau'):
    gap=v-ref
    if abs(gap)<1e-8:return f"Nilainya sama dengan acuan {nama}."
    return f"Nilainya {fmt(abs(gap),des)}{unit} {'di atas' if gap>0 else 'di bawah'} acuan {nama}."

def peringkat(t,names,values,unit,des,focus=None,low=False,ref=None):
    pairs=[(str(n),float(v)) for n,v in zip(names,values) if v is not None and isfinite(v)]
    if not pairs:return 'Belum ada angka yang bisa dibandingkan pada pilihan ini.'
    lookup=dict(pairs);nm=focus if focus in lookup else max(pairs,key=lambda z:z[1])[0]
    v=lookup[nm];lo=min(lookup.values());hi=max(lookup.values())
    h=sum(x>v for x in lookup.values());l=sum(x<v for x in lookup.values())
    same=len(pairs)-h-l-1;rank=1+(l if low else h)
    title=t.lower();du=' poin persentase' if unit=='%' else unit
    if 'ipm' in title or 'pembangunan manusia' in title:du=' poin IPM'
    text=''
    if focus in lookup:
        posisi="terendah" if low else "tertinggi"
        text=f"{nm} berada di urutan ke-{rank} dari {len(pairs)} wilayah jika diurutkan dari nilai {posisi}. Ada {h} wilayah dengan nilai lebih tinggi dan {l} dengan nilai lebih rendah. "
        if same:text+=f"{same} wilayah lain memiliki nilai yang sama. "
    elif hi!=lo:text=f"Selisih nilai tertinggi dan terendah mencapai {fmt(hi-lo,des)}{du}. "
    elif len(pairs)>1:text="Semua daerah dalam pilihan memiliki nilai sama. "
    if ref is not None and isfinite(ref) and focus in lookup:
        text+=selisih(v,ref,du,des,'UMP' if 'upah' in title else 'Riau')+' '
    if 'ipm' in title or 'pembangunan manusia' in title:
        cats=[kategori(x) for x in lookup.values()]
        if focus in lookup:return text+f"IPM {nm} sebesar {fmt(v,2)} termasuk kategori {kategori(v)}."
        if len(set(cats))==1:return text+f"Semua wilayah termasuk kategori IPM {cats[0]}, meskipun skornya bisa berbeda."
        return text+f"Sebanyak {cats.count('sangat tinggi')} dari {len(pairs)} wilayah mencapai kategori IPM sangat tinggi, dengan skor minimal 80."
    val=indikator(title,v,juta='juta' in unit)
    if not val or focus in lookup:return (text+val).strip()
    if val.startswith("Jika"):return text+f"Di {nm}, "+val[:1].lower()+val[1:]
    if val.startswith("Dari setiap"):return text+val.replace("Dari setiap",f"Di {nm}, dari setiap",1)
    return text+f"Di {nm}, "+val[:1].lower()+val[1:]

def komoditas(names,values,unit,focus=None):
    total=sum(values)
    if not total:return "Porsi tidak dapat dihitung karena jumlah nilai pada grafik sama dengan nol."
    i=names.index(focus) if focus in names else max(range(len(values)),key=values.__getitem__)
    v=values[i];p=v*100/total
    luas=unit==' ha';satuan='ha' if luas else 'ton'
    if len(names)==1:return "Hanya satu daerah memiliki data pada filter ini. Perlu daerah pembanding untuk menilai konsentrasi produksi."
    lead=f"{names[i]} menyumbang {fmt(p,2)}% dari total {'luas' if luas else 'produksi'} {len(values)} wilayah pada grafik."
    ex=(f" Dari setiap 100 {satuan}, sekitar {round_n(p)} {satuan} "+("berada di " if luas else "berasal dari ")+str(names[i])+".") if p>=1 else f" Porsinya kurang dari 1 {satuan} per 100 {satuan}."
    scale=f" Nilai {names[i]} setara {fmt(v*1000)} ton." if 'ribu' in unit else ''
    return lead+ex+scale

def korelasi(pair,r,rho,x,y,fx,fy,sorot):
    if r is None:
        return "Dengan kurang dari tiga pasangan, dua titik saja dapat membentuk garis sempurna. Jika satu indikator konstan, korelasi tidak terdefinisi. Dashboard tidak menyimpulkan arah hubungan pada kondisi ini."
    if abs(r)<.2:
        desc="Titik-titik tidak menunjukkan kecenderungan garis lurus yang jelas. Pola melengkung masih mungkin terjadi."
    else:
        desc=("Tanda negatif menunjukkan pola berlawanan arah." if r<0 else "Tanda positif menunjukkan pola searah.")
    if abs(rho)<.2:desc+=" Urutan peringkat kedua indikator juga perlu dilihat karena pola peringkatnya lemah."
    elif r*rho>0 and abs(r)>=.2:desc+=" Saat angka diganti dengan peringkat, arah hubungannya tetap sama."
    elif r*rho<0:desc+=" Arah berdasarkan peringkat berbeda. Periksa titik ekstrem sebelum menarik kesimpulan."
    mid=pair.X.median()
    a=pair[pair.X<mid];b=pair[pair.X>mid]
    if len(a) and len(b):
        desc+=f" Median {y} pada {len(a)} wilayah dengan {x} di bawah median sebesar {fy(a.Y.median())}. Pada {len(b)} wilayah di atas median {x}, nilainya {fy(b.Y.median())}."
        if len(a)+len(b)<len(pair):desc+=" Nilai X tepat di median tidak masuk kedua kelompok ini."
    if sorot in set(pair.Daerah):
        row=pair.loc[pair.Daerah==sorot].iloc[0]
        desc+=f" Di {sorot}, {x} tercatat {fx(row.X)} dan {y} {fy(row.Y)}."
    return desc

def distribusi(v,show):
    if not len(v):return "Nilai yang kosong tidak dapat dipakai untuk menghitung median."
    med=v.median();lo=int((v<med).sum());hi=int((v>med).sum())
    sama=len(v)-lo-hi
    return (f"Sebanyak {lo} wilayah berada di bawah median dan {hi} di atasnya. "+(f"Ada {sama} wilayah tepat di median. " if sama else "")+
            f"Separuh tengah sebaran berada di antara {show(v.quantile(.25))} dan {show(v.quantile(.75))}. Setiap wilayah dihitung satu kali.")

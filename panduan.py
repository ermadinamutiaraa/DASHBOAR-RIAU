"""Interpretasi berdasarkan angka yang benar-benar tampak pada grafik."""
import csv, re, json, base64, math
from pathlib import Path
from html import escape
from data_riau import fmt
import interpretasi as arti
import streamlit as st

ROOT=Path(__file__).resolve().parent
JS=(ROOT/"tren_banding/panduan.js").read_text(encoding="utf8")
with (ROOT/"bukti.csv").open(encoding="utf-8-sig") as f:
    ROWS=list(csv.DictReader(f,delimiter=";"))

def links(prefix,local=False,year=None,area=None,period=None):
    found={}
    for a in ROWS:
        if (a["Kelompok"]=="Daerah")!=bool(local) or not a["Tautan"] or not a["Indikator"].lower().startswith(prefix.lower()):continue
        if year and str(year) not in a['Periode'] and str(year) not in a['Indikator']:continue
        if a["Status"] in ["Kosong","Keterangan","Dihitung"]:continue
        if area and a['Wilayah']!=area:continue
        if period and a['Periode']!=period:continue
        found.setdefault(a["Tautan"],a["Sumber"])
    return [[v,k] for k,v in found.items()]

def topic(title,local=False):
    t=title.lower()
    if 'gender' in t or 'jenis kelamin' in t:return 'Tingkat pengangguran terbuka,','Membandingkan pengangguran dalam angkatan kerja laki-laki dan perempuan.','Penyebut setiap persentase adalah angkatan kerja kelompok tersebut.'
    if 'lapangan usaha' in t and 'bekerja' in t:return 'Penduduk bekerja menurut lapangan usaha','Mengenali sektor yang menyerap tenaga kerja terbanyak.','Porsi pekerja berbeda dari sumbangan sektor terhadap PDRB.'
    if 'lapangan usaha' in t:return 'Struktur PDRB lapangan usaha','Mengenali sektor dengan kontribusi terbesar terhadap ekonomi Riau.','Porsi PDRB mengukur besarnya kontribusi sektor. Pertumbuhan sektor perlu dilihat terpisah.'
    if 'pengeluaran' in t:return 'Struktur PDRB pengeluaran','Membandingkan peran ekspor, investasi fisik dan konsumsi rumah tangga.','Hanya sebagian komponen ditampilkan. Jangan menjumlahkannya sebagai total PDRB.'
    if 'ipm' in t or 'manusia' in t:return 'IPM','Membandingkan capaian kesehatan, pendidikan dan standar hidup antardaerah atau antarperiode.','IPM diukur dalam poin indeks. Nilai yang tinggi belum menunjukkan pemerataan di dalam daerah.'
    if 'miskin' in t or 'kemiskinan' in t:return 'Penduduk miskin' if local else 'Persentase penduduk miskin','Menemukan wilayah dengan persentase kemiskinan tinggi untuk ditelaah lebih lanjut.','Bandingkan Maret dengan Maret. Persentase yang lebih tinggi belum tentu berarti jumlah penduduk miskin lebih banyak.'
    if 'pengangguran' in t or 'tpt' in t:return 'Tingkat pengangguran terbuka','Membandingkan kondisi pasar kerja dan menentukan wilayah yang perlu diteliti lebih lanjut.','TPT adalah persentase penganggur dalam angkatan kerja. Gunakan bulan survei yang sama.'
    if 'partisipasi' in t:return 'Tingkat partisipasi angkatan kerja','Melihat porsi penduduk usia kerja yang aktif secara ekonomi.','Angkatan kerja mencakup orang yang bekerja dan penganggur.'
    if 'kapita' in t:return 'PDRB per kapita ADHB','Membandingkan nilai produksi rata-rata per penduduk.','Harga berlaku dipengaruhi perubahan harga. PDRB per kapita tidak sama dengan penghasilan warga.'+(' Angka daerah 2024 sangat sementara.' if local else '')
    if 'inflasi' in t:return 'Inflasi (y-on-y)','Menilai perubahan harga konsumen terhadap sasaran inflasi yang ditampilkan.','Inflasi melambat berarti harga naik lebih lambat selama inflasi masih positif.'
    if 'pertambangan' in t:return 'Pertumbuhan sektor pertambangan','Menilai apakah kontraksi sektor pertambangan mereda atau semakin dalam.','Nilai negatif menunjukkan penurunan terhadap triwulan yang sama tahun lalu.'
    if 'pertumbuhan' in t:return ('Pertumbuhan PDRB' if local else 'Pertumbuhan ekonomi'),'Menilai perubahan volume kegiatan ekonomi tanpa pengaruh perubahan harga.','Bandingkan periode yang setara. Pertumbuhan y-on-y membandingkan triwulan yang sama dalam dua tahun berurutan.' if not local else 'Pertumbuhan riil memakai harga konstan. Angka 2024 sangat sementara.'
    if 'upah' in t or 'umk' in t:return 'UMK' if local else 'Upah minimum provinsi','Membandingkan batas minimum upah yang berlaku pada tahun bersangkutan.','Upah minimum berbeda dari rata-rata gaji dan belum memperhitungkan perbedaan biaya hidup.'
    if 'kepadatan' in t:return 'Kepadatan penduduk','Membandingkan kebutuhan ruang dan potensi tekanan terhadap fasilitas layanan publik.','Kepadatan adalah rata-rata penduduk per km². Sebaran permukiman bisa tidak merata.'
    if 'penduduk' in t:return 'Penduduk 2025' if local else 'Jumlah penduduk','Menaksir skala kebutuhan layanan dasar di tiap daerah.','Jumlah penduduk 2025 merupakan proyeksi BPS.'
    if 'lifting' in t:return 'Lifting minyak nasional','Membandingkan realisasi rata-rata minyak siap jual antarperiode.','Angka mencakup seluruh Indonesia. Kontribusi Blok Rokan tidak dapat dihitung dari grafik ini.'
    if 'luas' in t and 'sawit' in t:return 'Luas kebun kelapa sawit','Membandingkan skala lahan perkebunan di provinsi yang ditampilkan.','Luas tahun 2023 dan produksi tahun 2024 tidak dapat langsung dipakai menghitung produktivitas.'
    if 'minyak sawit' in t:return 'Produksi minyak sawit','Mengidentifikasi provinsi penghasil minyak sawit skala besar.','Angka 2024 sementara. Satuan menunjukkan ton minyak sawit, berbeda dari ton tandan buah segar.'
    if 'kopra' in t or 'lima provinsi' in t:return 'Produksi kelapa (kopra)','Membandingkan produksi kelapa dalam wujud kopra di lima provinsi.','Angka 2024 sementara. Gunakan bentuk produk dan satuan yang sama saat membandingkan.'
    for key,name in [('sagu','Sagu rakyat'),('padi','Padi, produksi'),('sawit','Kelapa sawit rakyat, produksi'),('karet','Karet rakyat, produksi'),('kelapa','Kelapa rakyat, produksi')]:
        if key in t:return name,f'Mengenali sentra produksi {key} dan daerah pembanding untuk kajian komoditas.',('Hanya wilayah dengan angka sagu rakyat yang dihitung. Tanda pisah tidak dianggap nol.' if key=='sagu' else ('Padi dinyatakan dalam gabah kering giling. ' if key=='padi' else 'Cakupan terbatas pada perkebunan rakyat. ')+'Volume produksi perlu dibandingkan dengan luas lahan sebelum menilai produktivitas.')
    return '', 'Membandingkan data pada cakupan yang sama.', 'Periksa periode dan satuan sebelum membandingkan.'

def refs(title,local,year=None):
    pref=topic(title,local)[0]
    if not pref:return []
    if not local and pref=="Pertumbuhan ekonomi" and "triwulanan" not in title.lower():pref+=" setahun"
    if not local and pref=="Tingkat pengangguran terbuka":
        return links(pref,False,year,"Riau",f"Agu {year}")[:1] if year else links(pref,False)[:1]
    if not local and pref=="Persentase penduduk miskin" and year:
        return links(pref,False,year,"Riau",f"Mar {year}") or links(pref,False,year)
    return links(pref,local,year)

def tombol(title,summary,read,use,note,source='',urls=(),dark=False,meaning=''):
    if ('ipm' in title.lower() or 'pembangunan manusia' in title.lower()) and 'kategori' in meaning:
        urls=list(urls)+[['BPS · Kategori IPM','https://sirusa.web.bps.go.id/metadata/indikator/e97afdc1-bc99-be0d-9f57-6226bfbd7d49']]
    urls=list({u:n for n,u in urls}.items())
    urls=[[n,u] for u,n in urls]
    obj=dict(title=title,meaning=meaning,summary=summary,read=read,use=use,note=note,source=source,links=list(urls),dark=dark)
    code=base64.b64encode(json.dumps(obj,ensure_ascii=False,default=str).encode()).decode()
    return f'<button type="button" class="ri-open" title="Interpretasi, kegunaan, dan sumber" aria-label="Panduan grafik {escape(title,quote=True)}" aria-haspopup="dialog" data-baca="{code}">i</button>'

def keyyear(s):
    y=re.findall(r'20[12]\d',str(s))
    return int(y[-1]) if y else None

def kartu(title,nilai,period,compare,who,local,src,dark,v):
    _,use,note=topic(title,local)
    txt=re.sub('<[^>]*>','',compare)
    url=refs(title,local,keyyear(period))
    if period.startswith("Tw "):url=links("Pertumbuhan ekonomi (y-on-y)",False,None,"Riau",period)
    if 'Inflasi' in title:url=links("Inflasi (y-on-y)",False,None,"Riau",period)
    msg=arti.indikator(title,v,period,who.startswith("Median"),juta=True)
    if 'Pertumbuhan' in title and not period.startswith("Tw ") and not local:
        note="Perubahan dihitung terhadap tahun sebelumnya dengan harga konstan."
    if 'Inflasi' in title and v is not None:
        msg+=' Angka ini berada '+('di dalam' if 1.5<=v<=3.5 else 'di luar')+' rentang sasaran 1,5–3,5%.'
    if txt.startswith(("−","-","+")):
        change,_,base=txt.partition(" vs ")
        change=change.lstrip("−-+")
        if 'poin' in change and title!='IPM':change=change.replace("poin","poin persentase")
        if base in ['Riau','UMP']:
            txt=f"Nilainya {change} lebih {'tinggi' if txt.startswith('+') else 'rendah'} dari {base}. Batang kedua adalah nilai pembanding."
        else:
            txt=f"Dibanding {base}, {'laju pertumbuhan' if title.startswith('Pertumbuhan') else 'nilainya'} {'naik' if txt.startswith('+') else 'turun'} {change}."
    elif txt.startswith('tetap'):txt='Nilainya sama dengan '+txt.split(' vs ')[-1]+'.'
    elif txt=='Awal seri':txt="Tahun ini adalah awal seri. Belum ada nilai tahun sebelumnya untuk menghitung perubahan."
    elif txt=='Tidak tersedia':txt="Pilih tahun lain dengan data yang tersedia."
    else:txt=txt.replace('y-on-y','Dibanding triwulan yang sama setahun sebelumnya').replace("sasaran 2,5 ± 1%","Garis kecil menunjukkan inflasi tahunan pada setiap bulan pengamatan")+"."
    if title=="IPM" and v is not None:
        txt+=" IPM dinyatakan dalam poin indeks, bukan persen."
    return tombol(title,f"{who} · {period} · {nilai}",txt,use,note,src,url,dark,msg)

def rentang(names,vals,unit,des=2,group="wilayah"):
    pairs=[(str(n),float(v)) for n,v in zip(names,vals) if v is not None and math.isfinite(float(v))]
    if not pairs:return 'Tidak ada nilai pada pilihan ini.'
    hi=max(x for _,x in pairs);lo=min(x for _,x in pairs)
    def names_at(x):return ', '.join(n for n,v in pairs if v==x)
    if hi==lo:return f"{names_at(hi)} tercatat {fmt(hi,des)}{unit}."
    return f"{names_at(hi)} tertinggi ({fmt(hi,des)}{unit}) dan {names_at(lo)} terendah ({fmt(lo,des)}{unit}) di antara {len(pairs)} {group} yang ditampilkan."

def info(title,sub,fig,source,year,dark,focus=None):
    t=title.lower();tr=fig.data
    region=(fig.layout.meta or {}).get('wilayah','')
    profile=any(a.name=='Rentang 12 kab/kota' for a in tr)
    local=bool(region or profile)
    label=title+' · '+str(region) if region else title
    _,use,note=topic(label,local)
    read='Bandingkan panjang batang pada skala yang sama.'
    if not tr:return tombol(title,'Tidak ada data.',read,use,note,source,dark=dark)
    a=tr[-1];x=list(a.x);y=list(a.y)
    unit=('%' if any(k in t for k in ['inflasi','pengangguran','miskin','pertumbuhan','pengeluaran','bekerja','lapangan usaha']) else ' poin' if 'ipm' in t or 'manusia' in t else ' juta Rp' if 'kapita' in t or 'upah' in t else ' ha' if 'luas' in t else ' ton')
    anchor=keyyear(region or sub)
    meaning=''
    if title=='Lapangan usaha':
        peak=max(tr,key=lambda k:k.x[0]);summary=f"Pada triwulan III 2026, {peak.name.lower()} menyumbang porsi terbesar, yaitu {fmt(peak.x[0],2)}% dari PDRB Riau."
        meaning=f"Untuk setiap Rp100 nilai tambah ekonomi Riau, sekitar Rp{fmt(peak.x[0],2)} berasal dari {peak.name.lower()}. Sektor dengan porsi terbesar belum tentu tumbuh paling cepat."
        read='Setiap warna mewakili porsi satu kelompok lapangan usaha. Seluruh batang berjumlah 100%.'
    elif 'jenis kelamin' in t:
        summary='Pada Agustus 2025, TPT '+ ' dan '.join(k.name.lower()+' '+fmt(k.y[0],2)+'%' for k in tr)+'.'
        meaning="Jika masing-masing kelompok memiliki 1.000 orang dalam angkatan kerja, jumlah yang menganggur kira-kira "+' dan '.join(arti.round_n(k.y[0]*10)+" orang pada kelompok "+k.name.lower() for k in tr)+". Jumlah sebenarnya bergantung pada ukuran angkatan kerja tiap kelompok."
        read='Selisih kedua batang sebesar '+fmt(abs(tr[0].y[0]-tr[1].y[0]),2)+' poin persentase.'
    elif getattr(a,'orientation',None)=='h' or region:
        if 'ribu ton' in sub.lower():unit=' ribu ton'
        summary=rentang(y,x,unit,0 if unit in (' ton',' ha') else 2,'kategori' if title=='Pengeluaran' or 'lapangan usaha' in t else 'wilayah')
        if not x:
            meaning="Pilihan wilayah ini tidak memiliki nilai tercatat. Tidak ada dasar untuk menyimpulkan produksinya nol."
        elif title=="Pengeluaran":
            i=max(range(len(x)),key=x.__getitem__)
            meaning=f"Nilai {y[i].lower()} setara Rp{fmt(x[i],2)} untuk setiap Rp100 PDRB Riau. Dalam perhitungan PDRB, impor dikurangkan. Grafik hanya menampilkan sebagian komponen."
        elif 'bekerja' in t:
            i=max((j for j,n in enumerate(y) if "lain" not in n.lower()),key=x.__getitem__)
            meaning=f"Dari 1.000 penduduk yang bekerja, sekitar {arti.round_n(x[i]*10)} bekerja di sektor {y[i].lower()}. Kelompok lainnya menggabungkan beberapa sektor sehingga tidak tepat disebut satu lapangan usaha terbesar."
            summary=f"Di antara sektor yang disajikan terpisah, {y[i].lower()} menyerap paling banyak pekerja ({fmt(x[i],2)}%)."
        elif ' ton' in unit or unit==' ha':
            meaning=arti.komoditas(y,x,unit,focus)
        else:
            ref=next((z.x0 for z in fig.layout.shapes if z.type=='line' and z.x0==z.x1),None)
            meaning=arti.peringkat(title,y,x,unit,2,focus,any(k in t for k in ["miskin","pengangguran"]),ref)
        if local:
            read='Setiap batang mewakili satu kabupaten atau kota dengan data.'
            if focus in y:read+=f" {focus} tercatat {fmt(x[y.index(focus)],2)}{unit}."
            if any(z.type=='line' for z in fig.layout.shapes):read+=' Garis putus-putus menandai acuan provinsi.'
        if title=='Pengeluaran':read='Porsi setiap komponen dihitung terhadap PDRB Riau pada triwulan III 2026.'
    else:
        valid=[i for i,v in enumerate(y) if v is not None and math.isfinite(float(v))]
        if not valid:return tombol(title,'Belum ada nilai.',read,use,note,source,dark=dark)
        pos=next((i for i in valid if keyyear(x[i])==year),valid[-1]) if (profile or 'tahunan' in (fig.layout.meta or {})) else valid[-1]
        prev=max((i for i in valid if i<pos),default=None)
        if 'lifting' in t:unit=' barel/hari'
        if 'upah' in t:unit=' rupiah'
        dec=0 if unit in (' rupiah',' barel/hari') else 2
        who=a.name if a.name and a.name!='trace 0' else ('Indonesia' if 'lifting' in t else 'Riau')
        period=str(x[pos]);anchor=keyyear(period)
        if 'miskin' in t and not period.startswith('Mar'):period='Maret '+period
        meaning=arti.indikator(title,y[pos],period)
        if 'pertumbuhan' in t and 'pertambangan' not in t and prev is not None and y[prev]>y[pos]>0:
            meaning+=" Pertumbuhan melambat, tetapi ekonomi tetap tumbuh dibandingkan periode yang sama tahun lalu."
        if 'pertambangan' in t and prev is not None and y[prev]<y[pos]<0:
            meaning+=" Laju naik karena kontraksi mereda. Sektor ini masih menghasilkan nilai tambah lebih rendah daripada setahun sebelumnya."
        summary=f"{who} · {period} · {fmt(y[pos],dec)}{unit}."
        if prev is not None:
            delta=y[pos]-y[prev];du=' poin persentase' if unit=='%' else unit
            summary+=f" Dibanding {x[prev]}, nilainya "+(('naik ' if delta>0 else 'turun ')+fmt(abs(delta),dec)+du+'.' if delta else 'tetap.')
        read='Baca dari kiri ke kanan untuk melihat perubahan antarperiode.'
        if profile:read='Area berarsir menunjukkan rentang 12 daerah. Garis putus-putus menunjukkan nilai Riau.'
        if 'inflasi' in t:read='Area berarsir menandai sasaran 1,5–3,5%. Nilai terakhir berada '+('di dalam' if 1.5<=y[pos]<=3.5 else 'di luar')+' rentang tersebut.'
        if 'pertambangan' in t:read='Setiap batang membandingkan satu triwulan dengan triwulan yang sama tahun sebelumnya.'
        for other in tr[:-1]:
            if other.name not in ['Nasional','Provinsi Riau','Perdesaan','Perkotaan']:continue
            if x[pos] in other.x:
                v=other.y[list(other.x).index(x[pos])]
                if v is not None and math.isfinite(v):
                    read+=f' {other.name} pada periode itu {fmt(v,dec)}{unit}.'
                    if other.name in ['Nasional','Provinsi Riau']:
                        meaning+=' '+arti.selisih(y[pos],v,' poin persentase' if unit=='%' else unit,dec,'nasional' if other.name=='Nasional' else 'Riau')
    url=refs(label,local,anchor) or refs(label,local)
    if profile:url+=refs(label,False,anchor)
    if region and fig.layout.shapes and any(z.type=='line' for z in fig.layout.shapes):
        url+=refs('Upah minimum provinsi' if 'upah' in t else title,False,anchor)
    if title=='Pengeluaran':anchor=2026
    if 'triwulanan' in t:source='Pertumbuhan PDRB Riau dan PDB nasional · periode terakhir'
    if 'lifting' in t:read='Setiap batang menunjukkan rata-rata jumlah barel minyak siap jual per hari selama satu tahun.'
    if 'upah minimum provinsi' in t:read='Angka di atas batang dinyatakan dalam juta rupiah per bulan. Arahkan kursor ke batang untuk melihat jumlah rupiah.'
    if 'sagu' in t:
        note='Tujuh tanda pisah tidak dihitung sebagai nol. Angka 267.092 ton mengikuti salinan tabel Disbun 2024 di dashboard. PDF rinci belum bisa dibuka ulang. Pemkab menyebut sekitar 267 ribu ton per tahun tanpa merinci tahun tersebut.'
        url+= [['Pemkab Meranti · Potensi sagu','https://bpkad.merantikab.go.id/berita/pemkab-meranti-bidik-investasi-dan-perluasan-pasar-ekspor-di-imt-trade-investment-fair'],['Disbun Riau · Total provinsi 2024','https://rumahdata.riau.go.id/dataset/produksi-perkebunan']]
    if 'penduduk miskin riau' in t:read='Garis menunjukkan persentase penduduk miskin pada Maret untuk Riau, perkotaan dan perdesaan. '+read.split('antarperiode.')[-1]

    if 'triwulanan' in t:url=links('Pertumbuhan ekonomi (y-on-y)',period=period)
    if 'inflasi' in t:url=links('Inflasi (y-on-y)',area='Riau',period=period)
    if 'bekerja' in t or 'jenis kelamin' in t:anchor=keyyear(sub)
    if title in ('Lapangan usaha','Pengeluaran'):source='Struktur PDRB Riau · triwulan III 2026'
    if 'inflasi' in t:source='Inflasi Riau · Bank Indonesia dan rilis pemerintah'
    title2=title if not anchor or str(anchor) in title or profile else f"{title} · {anchor}"
    return tombol(title2,summary,read,use,note,source,url,dark,meaning)

# Dashboard Statistik Provinsi Riau
**Riau dalam Angka · Edisi Pacu Jalur 2026**

## Peta sawit Riau

Buka **Komoditas → Peta sawit**. Pilih **Produksi** (ton) atau **Luas kebun** (ha). Arahkan kursor ke peta atau daftar untuk membaca kedua angka. Klik atau ketuk wilayah untuk mengubah fokus dashboard. Pilih wilayah yang sama lagi untuk melepas sorotan. Tombol **Buka profil** ada di sidebar. Tombol **Unduh CSV** menyimpan wilayah sesuai filter, kedua nilai, peringkat serta porsi indikator terpilih.

Warna hijau yang semakin pekat menandakan nilai yang lebih besar. Skala peta tetap dari nol hingga nilai maksimum seluruh daerah untuk indikator tersebut. Wilayah di luar filter berwarna abu-abu. Peringkat dihitung dalam kelompok yang ditampilkan, sedangkan porsi selalu memakai jumlah 12 wilayah. Batas wilayah disederhanakan. Peta menunjukkan nilai total administratif, sehingga tidak bisa dipakai untuk menentukan titik kebun, tutupan lahan, produktivitas, atau klaster statistik.

Rujukan data daerah adalah [Provinsi Riau Dalam Angka 2025](https://riau.bps.go.id/id/publication/2025/02/28/5663296e1a18a72f2a230f8b/provinsi-riau-dalam-angka-2025.html), Tabel 5.3.1 dan 5.3.2. Data perkebunan rakyat 2024 bertanda sementara. Dari salinan 12 baris, produksi berjumlah 5.441.040 ton dan luas berjumlah 2.296.479 ha. [Rumah Data Riau](https://rumahdata.riau.go.id/dataset/produksi-perkebunan) mencatat 5.576.113 ton untuk sawit tahun 2024. Penyebab selisih belum dipastikan. Gunakan istilah “jumlah 12 wilayah pada peta” untuk angka pertama. Data CPO antarprovinsi memiliki cakupan tersendiri.

## Sagu Kepulauan Meranti

Buka **Komoditas → Kelapa, padi & sagu**. [Pemkab Meranti](https://bpkad.merantikab.go.id/berita/pemkab-meranti-bidik-investasi-dan-perluasan-pasar-ekspor-di-imt-trade-investment-fair) menyebut sekitar 267 ribu ton sagu per tahun. Salinan data perkebunan rakyat 2024 dalam proyek memuat 267.092 ton untuk Meranti. Jumlah lima nilai kabupaten sebesar 286.985 ton sesuai dengan total sagu 2024 di Rumah Data Riau. Tujuh tanda pisah tidak diubah menjadi nol. [Tabel terperinci Disbun](https://rumahdata.riau.go.id/view/file/355#page=45) belum dapat dibuka ulang pada pengecekan ini. Untuk menyampaikan hasil secara lisan, gunakan “sekitar 267 ribu ton”.

## Membuka panduan grafik

Arahkan kursor ke grafik atau tekan Tab sampai ikon **ⓘ** terlihat, lalu klik atau tekan Enter. Di layar sentuh, ketuk ikon yang selalu terlihat. Tutup dengan tombol ×, Esc, atau ketuk di luar panel. Pemutar waktu dijeda ketika panduan dibuka.

Bagian **Apa artinya?** menerjemahkan nilai menjadi contoh yang dapat dijelaskan secara lisan. Kemiskinan dihitung per 1.000 penduduk dan tingkat pengangguran per 1.000 orang dalam angkatan kerja. Contoh per 100 atau 1.000 adalah padanan yang dibulatkan. Ilustrasi harga memakai paket senilai Rp100.000 dan pertumbuhan ekonomi memakai nilai dasar 100. Keduanya merupakan ilustrasi hitung.

Di **Analisis statistik**, dua kelompok pembanding dibentuk dari wilayah dengan nilai X di bawah dan di atas median X pada tahun yang sama. Hanya pasangan lengkap yang digunakan. Nilai tepat pada median X tetap dihitung saat menentukan korelasi, lalu dikeluarkan dari perbandingan kedua kelompok. Median Y memberi gambaran perbedaan kelompok dan tidak mengukur dampak kausal.

Simpan `interpretasi.py` di folder yang sama dengan `dashboard_riau.py`. Panel merangkum nilai yang ditampilkan, cara membaca, contoh kegunaan, batas interpretasi dan rujukan. Tahun mengikuti ketersediaan setiap seri. Penjelasan dihitung dari data lokal tanpa memerlukan layanan AI. Koneksi internet diperlukan untuk membuka sumber daring. Korelasi tidak membuktikan sebab-akibat.

Simpan `panduan.py` dan `tren_banding/panduan.js` dalam struktur folder asli.

## Pemeriksaan sumber pada 30 Desember 2026

Buka **Data & sumber → Telusuri angka** untuk mencari indikator, wilayah, status dan tahun. Kolom Rujukan membuka publikasi. Beberapa tautan PDF BPS bisa berubah. Gunakan nama publikasi dan nomor tabel jika perlu mencarinya lagi.

**Hasil pemeriksaan 37 angka** tersedia di `Perubahan_37.csv` dan menu **Data & sumber → Perubahan pada 37 angka**. Enam nilai produksi minyak sawit 2024 cocok setelah pembulatan, 30 nilai memakai periode lain, dan satu nilai lifting Blok Rokan dikeluarkan. Indeks sekarang memuat 771 entri, termasuk 593 entri BPS, 116 entri instansi lain, 16 rilis pemerintah, 2 hasil hitung, 34 keterangan dan 10 isian kosong. Sebagian pengganti memang sudah ada dalam seri lama sehingga tidak dicatat dua kali.

- Untuk membandingkan PDRB per kapita 12 daerah gunakan 2024. Edisi BPS yang digunakan menandai angka 2024 sangat sementara. PDRB per kapita provinsi 2025 tetap tersedia. [Bappedalitbang Kuantan Singingi](https://bappedalitbang.kuansing.go.id/dashboard-visualisasi-rkpd2027/) memuat Rp165,73 juta pada kolom 2025. Angka ini disimpan sebagai rujukan terpisah agar tidak membandingkan sebuah daerah tahun 2025 dengan 11 daerah tahun 2024.
- Pengangguran total Riau tersedia sampai Agustus 2026. Gunakan Agustus 2025 untuk membahas rincian yang tahun terbarunya belum lengkap.
- Perbandingan luas sawit memakai 2023. Produksi minyak sawit dan kopra memakai angka sementara 2024. Luas dan produksi berasal dari tahun berbeda sehingga tidak dipakai untuk menghitung produktivitas.
- Lifting nasional menggunakan dua realisasi tahunan dari LKPP 2025. Data produksi dan lifting memiliki definisi berbeda. Kontribusi Blok Rokan tidak ditaksir dari angka produksi.

Berkas `bukti.csv` mencatat nilai saat pemeriksaan. Jika nilai data dalam aplikasi berubah tanpa perubahan bukti, penelusuran akan menandainya untuk pemeriksaan ulang. Tidak ada pengambilan data otomatis. Gunakan `Jejak_Angka_Riau.html` untuk menelusuri data tanpa menjalankan aplikasi.

## Memeriksa hubungan antarindikator

1. Buka **Analisis statistik**. Pilih periode dan dua indikator berbeda. Pilihan X dan Y mengikuti data yang tersedia dalam tahun tersebut. Jika memilih indikator yang sudah ada di sumbu lain, posisi sumbu bertukar.
2. Pilih **Semua** untuk 12 wilayah atau **Kabupaten** untuk 10 wilayah. Sorotan membantu menemukan satu titik tanpa mengubah sampel. Dengan filter **Kota**, hanya ada dua titik. Garis pasti dapat melalui dua titik yang berbeda, sehingga dashboard menyembunyikan koefisien dan tetap menampilkan nilai kedua kota.
3. Coba tahun 2025 dengan X berupa IPM dan Y berupa persentase penduduk miskin. Pearson sebesar −0,585 menunjukkan kecenderungan persentase kemiskinan yang lebih rendah pada daerah ber-IPM lebih tinggi. Spearman sebesar −0,643 menunjukkan arah serupa berdasarkan peringkat. Keduanya bersifat deskriptif. Hasil tidak membuktikan sebab-akibat atau menggambarkan setiap individu.
4. **Bandingkan korelasi per tahun** tersedia untuk tiga indikator utama. Satu baris membandingkan wilayah dalam satu tahun. Pilih 2024 untuk menambah indikator tenaga kerja, pertumbuhan dan produksi. Pilih 2025 untuk menambah UMK, kepadatan dan proyeksi penduduk. Perhatikan bahwa ukuran wilayah bisa memengaruhi jumlah produksi dan penduduk.
5. Unduh CSV untuk melihat pasangan data. Provinsi menjadi pembanding dan tidak dihitung sebagai wilayah ke-13. Tahun 2026 belum memiliki ketiga seri lengkap untuk seluruh daerah pada data yang diverifikasi. Jika masuk dari 2026, analisis beralih ke 2025 dengan pemberitahuan.

## Pemeriksaan data

- Buka **Data & sumber** atau lembar **Catatan_na** untuk melihat status data yang sebelumnya kosong. Nilai nol dipakai hanya bila sumber mendukungnya. Jarak Pekanbaru ke ibu kota provinsi tidak berlaku. Produksi sagu rakyat Meranti 2024 sebesar 267.092 ton. Tanda pisah pada tujuh wilayah dipertahankan sebagai kosong.
- Jalankan `python cek_data.py` di folder proyek setelah dependensi terpasang. Pemeriksaan membandingkan angka grafik, CSV, dan Excel, mengecek periode dan duplikasi serta menghitung ulang korelasi contoh. Pemeriksaan konsistensi lokal tidak menggantikan pengecekan ulang publikasi asli.

## Menggunakan tren tahunan

- Pilih **Perbandingan daerah** dan arahkan kursor ke area grafik untuk melihat nilai ketiga indikator pada tahun yang sama. Klik sekali atau ketuk tahun untuk menerapkannya ke filter, tabel dan CSV. Saat grafik memiliki fokus, gunakan tombol panah kiri atau kanan.
- **Putar** menjalankan pratinjau berurutan. **Jeda** menerapkan tahun yang sedang terlihat. Jika dibiarkan berjalan sampai akhir, tahun terakhir diterapkan. Untuk memulai dari awal, pilih **Terbaru** lalu **Putar**.
- Ada 204 pengamatan daerah dalam tiga seri. IPM dan kemiskinan Maret 2020–2025 masing-masing 72 pengamatan, PDRB per kapita 2020–2024 sebanyak 60 pengamatan.
- Ikon sudut memperbesar satu grafik. Ikon unduh di sampingnya menyimpan grafik dalam format PNG. **Unduh perbandingan** menyimpan semua indikator dalam CSV.

## Ilustrasi Kuantan Singingi

Pemandangan Pacu Jalur merupakan ilustrasi vektor untuk dashboard. Dua perahu panjang, pendayung, tukang tari, tukang timbo ruang dan tukang onjai digambar dengan mengacu pada [dokumentasi Pemerintah Kabupaten Kuantan Singingi](https://kuansing.go.id/en/blog/pemkab-kuansing-anggarkan-rp-1-6-miliar-untuk-pacu-jalur-2019.html) dan [keterangan tentang peran pelaku seni](https://kuansing.go.id/id/blog/apresiasi-pelaku-seni-pemkab-kuansing-beri-penghargaan-di-penutupan-ken-2026.html). Ilustrasi memakai warna artistik dan bergerak perlahan jika pengaturan perangkat mengizinkan animasi.


## Menjelajahi kabupaten dan kota

Di Windows, ekstrak ZIP lalu klik dua kali `jalankan.bat` di folder `dashboard_riau`. Biarkan terminal terbuka selama menggunakan aplikasi.

1. Di **Perbandingan daerah**, pilih dua daerah. Tombol panah menukar posisi A dan B. **Acuan Riau** menampilkan angka provinsi pada periode yang sama. Selisih selalu dihitung dari A dikurangi B. Batang pada setiap baris mengikuti nilai terbesar di baris itu.
2. Untuk mencoba, pilih Pekanbaru dan Kuantan Singingi pada 2023. IPM keduanya sebesar 83,67 dan 73,35. Artinya, IPM Pekanbaru lebih tinggi 10,32 poin. Angka Riau 74,95 membantu melihat posisi kedua daerah terhadap provinsi. Selisih tingkat kemiskinan sebesar −4,91 poin persentase berarti persentase penduduk miskin Pekanbaru lebih rendah.
3. Di **Sosial & kesejahteraan → Pembangunan manusia**, klik satu batang untuk membuka profil. Garis putus-putus pada grafik kabupaten/kota menunjukkan IPM Riau untuk tahun yang tertulis di judul grafik. Data IPM daerah pada berkas ini mencakup 2020–2025.
4. Klik bidang atau nama daerah lain di peta profil. Dengan papan ketik, gunakan Tab lalu Enter. Penanda emas menunjukkan wilayah pilihan. Titik bantu menunjukkan letak perkiraan wilayah, bukan koordinat kantor pemerintah. Batas peta telah disederhanakan.
5. Di **Data & sumber**, cari nama daerah atau ibu kota lalu pilih kelompok data. Pilihan **Semua kolom** membuka 50 kolom. Pencarian hanya berlaku pada pratinjau. Empat tombol unduhan di atasnya tetap memuat data lengkap masing-masing berkas. CSV perbandingan daerah mengikuti pilihan A, B dan acuan provinsi.

## Menjelajahi beranda

1. Buka **Ringkasan & peta**. Pilih **Fokus wilayah → Kuantan Singingi**, lalu **Periode → 2024**. Bandingkan angka IPM di kartu, tren, dan tabel daerah.
2. Buka **Hubungan**. Arahkan kursor ke titik untuk membaca nilai. Klik titik Pekanbaru dan lihat perubahan fokus, kartu, serta fakta wilayah. Peringkat dan tabel tetap menyertakan daerah pembanding.
3. Pada **Peta waktu**, pilih indikator dan rentang tahun. Klik **Putar**, lalu **Jeda**. Pemutar menerapkan tahun ke bagian lain saat dijeda atau selesai. Langkah manual, pemilihan tahun, dan klik grafik langsung menerapkan tahun pilihan.
4. Di **Tabel daerah**, unduh CSV sesuai filter. Daerah fokus muncul di awal dan ditandai di kolom Fokus. CSV pada panel tahunan memakai rentang dan indikator yang sedang ditampilkan.
5. Untuk memulai kembali, klik **Reset** di beranda.

## Membaca hasil

- Data berasal dari berkas proyek. Pembaruan tampilan mengikuti pilihan pengguna. Tidak ada pengambilan otomatis data baru dari BPS.
- **Terbaru** memakai periode terakhir masing-masing indikator. Grafik tren memakai satu tahun bersama yang lengkap jika tersedia. Judul panel menampilkan tahun tersebut. Pilih tahun tertentu untuk mencocokkan semua seri tahunan.
- **Kabupaten** atau **Kota** tanpa satu wilayah fokus menampilkan median per indikator dari daerah dengan data tersedia. Luas, penduduk, dan jumlah administratif di bagian atas dijumlahkan. Median berbeda dari angka agregat provinsi.
- IPM dan kemiskinan daerah mengikuti tahun pilihan. PDRB per kapita daerah berhenti pada 2024. Pengangguran daerah tersedia untuk 2024 dan 2025. Pertumbuhan ekonomi daerah memakai data 2024. UMK ditampilkan untuk 2025 saat tahun itu dipilih, selain itu memakai tahun tetap 2026 dan dibandingkan dengan UMP pada tahun yang sama. Tahun tercantum di setiap kartu. Pada kartu pembanding, batang warna menunjukkan nilai wilayah, batang abu-abu menunjukkan Riau atau UMP.
- Tahun yang kosong diberi tanda n/a dan dibiarkan kosong pada CSV. Korelasi pada panel Hubungan memerlukan sedikitnya tiga pasangan lengkap dan variasi pada kedua indikator. Korelasi tidak membuktikan sebab akibat.
- Tekan **Buka profil** untuk melihat identitas daerah. Data dan lambang 12 kabupaten/kota disimpan lokal. Ilustrasi merupakan interpretasi artistik berdasarkan TEMPAT dan BUDAYA di data_riau.py.

## Identitas daerah

Lambang daerah diambil melalui [daftar kabupaten dan kota di Riau](https://id.wikipedia.org/wiki/Daftar_kabupaten_dan_kota_di_Riau). Berkas asli atau pratinjau dari Wikimedia Commons digunakan sebagai penanda identitas. Rincian sumber dan atribusi tersedia pada tautan per daerah di bawah dan dalam aset/lambang/sumber.json. Dashboard ini tetap merupakan proyek independen.

- [Bengkalis](https://commons.wikimedia.org/wiki/File:Lambang_Kabupaten_Bengkalis.png)
- [Indragiri Hilir](https://commons.wikimedia.org/wiki/File:Logo_kabupaten_indragiri_hilir.jpg)
- [Indragiri Hulu](https://commons.wikimedia.org/wiki/File:Lambang_Kab_Indragiri_Hulu.png)
- [Kampar](https://commons.wikimedia.org/wiki/File:Lambang_Kabupaten_Kampar.png)
- [Kepulauan Meranti](https://commons.wikimedia.org/wiki/File:Lambang_kab_Kepulauan_Meranti.png)
- [Kuantan Singingi](https://commons.wikimedia.org/wiki/File:Lambang_Kabupaten_Kuantan_Singingi.PNG)
- [Pelalawan](https://commons.wikimedia.org/wiki/File:Pelalawan_logo.png)
- [Rokan Hilir](https://commons.wikimedia.org/wiki/File:Lambang_Kabupaten_Rokan_Hilir.png)
- [Rokan Hulu](https://commons.wikimedia.org/wiki/File:Rohul.png)
- [Siak](https://commons.wikimedia.org/wiki/File:Lambang_Kabupaten_Siak.png)
- [Dumai](https://commons.wikimedia.org/wiki/File:Lambang_Kota_Dumai.png)
- [Pekanbaru](https://commons.wikimedia.org/wiki/File:Logo_Kota_Pekanbaru_Free_Download_Logo_Format_PNG.png)

## Riwayat desain Siak

Beranda memadukan Fraunces dan IBM Plex Sans. Dua ilustrasi lokal menampilkan komposisi imajinatif Istana Siak, jembatan, dan sungai. Tema terang dan gelap mengikuti pengaturan tampilan. Animasi perahu dinonaktifkan apabila peramban menerapkan preferensi pengurangan gerak.

Pada versi Siak, perubahan berfokus pada kepala beranda dan jarak antarbagian. Semua data dan fitur Opsi B dipertahankan. Status pemeriksaan tiap entri tersedia di Data & sumber.

Proyek Streamlit independen untuk mengeksplorasi data ekonomi, kesejahteraan, potensi komoditas, serta profil 12 kabupaten/kota di Provinsi Riau. Proyek ini bukan situs resmi Pemerintah Provinsi Riau.

## Cara menjalankan (Windows)
1. Ekstrak arsip ZIP. Jangan menjalankan file dari dalam ZIP.
2. Buka folder `dashboard_riau`.
3. Klik dua kali `jalankan.bat`. Python 3.11+ dan koneksi internet diperlukan untuk instalasi pustaka pertama kali.
4. Jika browser tidak terbuka, buka alamat yang tertulis di terminal (biasanya `http://localhost:8501`).

Alternatif melalui terminal, dari folder proyek:

```bash
python -m pip install -r requirements.txt
python -m streamlit run dashboard_riau.py
```

## Fitur tambahan

- Tombol Perbesar membuka satu grafik dalam panel. Geser grafik pada layar kecil untuk melihat indikator berikutnya.
- Pilih titik atau batang tahunan pada grafik UMP, IPM, kemiskinan, pengangguran Riau dan tren perbandingan daerah untuk memilih tahun.
- Klik batang atau titik wilayah di grafik daerah untuk mengubah fokus. Grafik makro provinsi dan komoditas berperiode tetap memiliki label periode tersendiri.
- Tren kesejahteraan Riau mencakup 2020–2026. Perbandingan ekonomi tahunan memakai 2020–2025 karena tahun penuh terakhir untuk PDRB adalah 2025. UMP 2026 tetap terlihat di menu Ekonomi. Pada peta waktu, grafik hubungan dan perbandingan daerah, rentang mengikuti tahun dengan data bersama.
- Ringkasan strategis dengan 6 KPI, sparkline, perubahan periode pembanding, dan fakta administratif.
- Peta indikator 12 kabupaten/kota, opsi datar, 3D statistik (tinggi penduduk), dan peta jalan CARTO (memerlukan internet). Peta datar/3D statistik tetap interaktif tanpa video atau miniatur.
- Peringkat dan rentang wilayah mengikuti filter, akses profil melalui peta, daftar atau pemilih wilayah, ekspor CSV.
- Analisis statistik: pilih X/Y dan wilayah; Pearson, Spearman, scatter plot, box plot, rata-rata, median, simpangan baku sampel dan rentang; unduh data yang sedang dianalisis. Nilai hilang tidak diubah ke nol. Periode indikator tetap tercantum.
- Profil lengkap tiap daerah, perbandingan dua wilayah, tren, potensi komoditas, ekonomi, sosial dan kesejahteraan, wilayah kembaran, sumber data, serta unduh CSV/Excel.
- Mode terang dan gelap, tipografi Plex Sans dan Fraunces lokal dengan lisensi OFL.

## Referensi desain
Interaksi temporal mengikuti inspirasi visualisasi animasi Tableau Public dan OpenDOSM, dengan desain visual asli:
- https://www.tableau.com/blog/creating-animated-data-visualizations-tableau-public
- https://public.tableau.com/app/discover/viz-of-the-day

Pola fungsi (bukan salinan desain atau kode) terinspirasi oleh OECD Regions and Cities Atlas, OpenDOSM Malaysia, Eurostat Regions dan ONS Explore local statistics:
- https://www.oecd.org/en/data/tools/oecd-regions-and-cities-atlas.html
- https://open.dosm.gov.my/dashboard
- https://github.com/dosm-malaysia/opendosm-front
- https://ec.europa.eu/eurostat/statistical-atlas/
- https://www.ons.gov.uk/peoplepopulationandcommunity/healthandsocialcare/healthandwellbeing/methodologies/explorelocalstatisticsserviceqmi

## Struktur
| Berkas | Peran |
|---|---|
| sumber_data.py | Penelusuran angka dan rujukan |
| peta_sawit/ | Peta interaktif dan peringkat perkebunan rakyat |
| bukti.csv | Acuan pemeriksaan per entri |
| dashboard_riau.py | Aplikasi dan visualisasi utama |
| timeline_riau.py / timeline_riau.html | Penyedia data dan antarmuka pemutar waktu |
| sambungan/index.html | Komunikasi dua arah pemutar dan Streamlit |
| design.css | Sistem desain dan aturan responsif |
| jelajah_riau.py | Fungsi perhitungan daerah kembaran (modul warisan) |
| data_riau.py | Data, geometri dan sumber bawaan |
| data/ | CSV dan Excel sampai 2026 |
| aset/ | Lambang dan ilustrasi wilayah |
| static/ | Font lokal (lisensi OFL) dan Plotly JS warisan |
| jalankan.bat | Peluncur Windows |

## Cakupan data

Data mencakup 2020–2026 dengan rentang berbeda untuk tiap indikator. Perbandingan 12 daerah untuk IPM, kemiskinan dan PDRB per kapita memakai 2024 sebagai tahun bersama terakhir dalam berkas ini. Grafik berhenti pada observasi terakhir tanpa ekstrapolasi. Penduduk 2025 menggunakan proyeksi penduduk BPS, sedangkan jumlah penduduk 2020 berasal dari sensus.

UMP dan UMK 2026 dibulatkan ke rupiah terdekat sesuai [pengumuman Pemprov Riau](https://mediacenter.riau.go.id/arsip/94797). Angka 2026 pada kartu ekonomi menggunakan triwulan III dibandingkan triwulan yang sama setahun sebelumnya. Periode Terbaru dapat berbeda antarkartu. Angka sementara dapat direvisi.

Peringkat kemiskinan dan pengangguran dibaca mulai dari nilai terkecil. Peringkat indikator lainnya dimulai dari nilai terbesar. Peta mengikuti kelompok terpilih. Profil selalu membandingkan seluruh daerah yang memiliki nilai. Nilai sama mendapat peringkat yang sama.

Untuk membuat ulang berkas unduhan dari versi ini, jalankan `python data_riau.py` di folder aplikasi.

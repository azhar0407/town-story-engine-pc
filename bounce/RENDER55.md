# Render V80

[AUTO V80](UNIVERSAL80.md) adalah mode bawaan. Profil mengikuti renderer aktif, sumber daya dan riwayat perangkat.

**QUICK** dipilih otomatis untuk llvmpipe atau secara manual dengan `--mode quick`. Jalankan `python make_video.py preview episode_41` setelah check, lalu `python make_video.py final episode_41` setelah inspeksi. Preview 540×960 dan final 1080×1920 memakai 24 fps, satu sample, kualitas EEVEE `preview` dan maksimal dua proses. Final dirender langsung pada resolusi penuh. Antrean dapat mengurangi jumlah proses saat sumber daya menipis. Periksa kemungkinan noise, tepi bergerigi dan kedipan pada detail halus.

Pemeriksaan perangkat QUICK tidak menggambar frame uji. `estimate` melaporkan kebutuhan disk serta waktu dari riwayat lokal untuk tahap dan jumlah proses yang sama. Nilai `null` berarti waktu belum diketahui. `run55.json` menyimpan tahap pada `quality` dan kualitas Blender pada `render_quality`. `resume` melanjutkan tahap yang tersimpan. `post` membaca kualitas segmen final tanpa benchmark. QUICK mempertahankan QC frame, cache, perbaikan frame dan QC MP4, serta melewati perbandingan render referensi berbiaya tinggi.

Produksi baru menjalankan V80 bersama Story V45, World V35, Cinematic V25 dan Acting V11. Pertahankan pemeriksaan audio, preview lengkap, inspeksi tertulis dan QC video final. Arsip memakai alur lamanya. Profil diukur pada perangkat tempat Blender dijalankan. Hasil pengukuran VM tidak menentukan pengaturan PC lain.

Ikuti [validasi V55.2](VALIDATION55.md). Semua frame hasil grading diperiksa sebelum caption. Periksa `production_audit.json` dan jalankan `python make_video.py audit episode_41` setelah ekspor. Preview yang gagal membatalkan bukti preview terdahulu.

## Pertama kali di PC, laptop atau VM

Jalankan dari folder utama proyek di lingkungan Python yang dipakai untuk produksi.

```sh
python setup_check.py --fix
python make_video.py optimize
```

Setup memasang `psutil` untuk pemantauan. Jika memasang dependensi secara manual dengan `requirements.txt`, pasang juga `python -m pip install psutil`. Hubungkan laptop ke listrik dan hentikan pekerjaan berat lain sebelum kalibrasi. Pastikan sesi desktop atau server menyediakan konteks grafis yang mendukung EEVEE. CUDA saja tidak membuktikan dukungan grafis.

## Mode adaptif opsional

Gunakan `--adaptive` pada `optimize`, `estimate`, `preview` atau `final` untuk memilih mode adaptif pada perintah itu. `--budget-seconds`, `--quality final` dan `--samples` di atas 1 juga memilih mode adaptif. Target di settings.json hanya dipakai dalam mode adaptif. Kalibrasi dan profil berikut khusus untuk mode ini.

- **V46** memeriksa CPU, batas CPU dan memori cgroup v2, RAM, swap, disk, sistem operasi, virtualisasi, daya, GPU, driver, Blender dan FFmpeg. Tahap `new`, `voice` dan `check` menjalankan pemeriksaan sistem. Perintah `hardware` juga menggambar satu frame untuk meminta identitas renderer dari Blender. Informasi baterai, jenis media, temperatur, VRAM dan penggunaan GPU bergantung pada sensor dan driver. Nilai kosong berarti data tidak tersedia. Bandwidth I/O diukur dengan berkas kecil dan pembacaan bisa memakai cache OS.
- **V47** menjalankan uji EEVEE pada penggunaan pertama `optimize --adaptive`, `estimate --adaptive` atau render adaptif. Uji sintetis mencakup karakter blok sederhana, dialog, kerumunan, fokus sinematik, gerak kamera, close-up, partikel dan cuaca. Untuk pengukuran 1080×1920, mesin merender Noir di kamar tidur dengan rig asli dan 6 samples. Mesin membandingkan waktu efektif per rangkaian uji dengan satu hingga enam proses, sesuai batas perangkat. Pengujian berhenti ketika peningkatan sudah kecil. Pengukuran bisa memakan beberapa menit pada CPU. Gunakan `python make_video.py benchmark` untuk mengulang pengukuran penuh.
- **V48** memilih ECO, BALANCED, PERFORMANCE, ULTRA atau CLOUD. Software renderer seperti llvmpipe dan laptop dalam mode baterai dibatasi satu proses. Profil mengatur sumber daya. V65 memilih samples setiap beat dari pengukuran lokal. Pengaturan `render_jobs` dalam `settings.json` dan opsi `--jobs` membatasi paralelisme. Hapus batas lokal yang lama jika ingin memakai seluruh hasil kalibrasi. Pertahankan nilai default jika tidak yakin.

Pemeriksaan singkat memvalidasi renderer saat menggunakan kembali kalibrasi. Mesin mengulang pengukuran setelah perubahan identitas perangkat, driver terdeteksi, sumber daya laptop, Blender atau kode render terkait, setelah 30 hari, atau ketika dua hasil final terakhir lebih lambat dari median sebelumnya lebih dari 60% dengan sedikitnya lima pengamatan. Waktu scene sangat bervariasi, jadi periksa riwayat sebelum menyimpulkan penyebabnya.

## Kalibrasi V56–V65

Untuk mode adaptif, jalankan `python make_video.py optimize --adaptive` dengan beban latar rendah. Saat data belum ada, perintah dengan opsi adaptif memulai kalibrasi. Semua profil adaptif memakai jalur ini, termasuk ECO. Hasil berada di `bounce/clips/production_history/`. Nama berkas lama dengan akhiran 55 dipertahankan untuk kompatibilitas.

- **V56** merender frame yang sama dari adegan Noir di kamar tidur. Dua proses Blender terpisah menguji preview dan final. Tiap tahap diawali satu render pemanasan lalu satu pengukuran waktu per kandidat. Preview menguji 1, 2, 4 dan 8 samples. Final menguji 6, 8, 12 dan 16. Mesin memeriksa identitas renderer, dimensi, variasi terang dan waktu positif. `samples65.json` menyimpan waktu, ukuran gambar, skor dan metrik. Mesin memeriksa checksum sebelum memakai kembali hasil. `benchmark` memaksa pengukuran ulang.
- **V57** membandingkan setiap gambar dengan referensi 8 samples untuk preview atau 16 untuk final. Skor dimulai dari 100. Penalti menjumlahkan rata-rata selisih kanal, residu detail, 80 kali fraksi kanal dengan selisih di atas 36, dan empat kali penurunan relatif ketajaman. Nilai minimum nol. Ini ukuran kemiripan pada adegan uji. Skor tidak menjamin kualitas artistik atau bebas kedipan. Final juga wajib lolos batas perbandingan V54.
- **V58** mengenali renderer software seperti llvmpipe, membatasi antrean ke satu proses serta menyesuaikan thread Blender, OpenMP dan llvmpipe dengan kuota CPU. Mulai empat thread efektif, satu disisakan untuk sistem. Untuk menghemat waktu, CPU menguji preview pada 180×320 dan final pada 270×480. Estimasi awal preview memakai rasio jumlah piksel. Estimasi awal final memakai waktu aktual V47 pada 1080×1920 dan rasio waktu antar kandidat. Hasil final tetap 1080×1920. Tanpa konteks EEVEE yang berfungsi, kalibrasi gagal.
- **V59** mengenali GPU terintegrasi melalui nama renderer aktif, misalnya Intel UHD/Iris, Apple M dan beberapa Radeon. Mesin mencadangkan 38% RAM sebagai ambang untuk mengurangi paralelisme. Dua proses memerlukan sedikitnya delapan thread efektif dan 12 GiB RAM tersedia serta hasil benchmark yang mendukung. Nama yang tidak dikenali mengikuti kebijakan umum. GPU memakai ukuran uji 540×960 dan 1080×1920.
- **V60** menghitung pilihan dasar adegan sederhana di `profile55.json`. Nilai `preview` dan `final` dapat berubah saat perencanaan per beat. `--samples` memberi batas bawah. Di atas rentang pengukuran, mesin memakai angka yang diminta, mengestimasi waktu secara linear dan membiarkan skor kosong.
- **V61** memakai jumlah pemeran, properti, aksi, efek, kerumunan dan riwayat geometri untuk mengelompokkan beat. Ambang skor awal untuk adegan sederhana, sedang dan berat adalah 89/92/95 pada preview dan 97/98/99 pada final. Periksa `tier`, `score`, `target` dan `planned_samples` dalam `estimate55.json`. Nilai ini berlaku per segmen. V54 tetap memeriksa gambar final sesungguhnya dan dapat menaikkan samples seluruh segmen.
- **V62** menerima `--budget-seconds 3600` pada `estimate`, `final` dan `resume` adaptif, atau angka positif `render_budget_seconds` dalam `settings.json`. Opsi CLI diutamakan. Gunakan nilai yang sama untuk estimasi dan ekspor. Resume membawa target tersimpan. Target mencakup antrean render final dengan asumsi semua segmen perlu dirender. Kalibrasi, pengolahan akhir dan pengodean berada di luar target.
- **V63** menyesuaikan penerimaan pekerjaan baru berdasarkan RAM, VRAM, suhu dan pemakaian GPU yang dilaporkan. Saat suhu CPU mencapai 85°C atau GPU 80°C, antrean dibatasi satu proses. Batas penghentian sementara V53 tetap berlaku. Periksa `jobs_cap` dan `active_samples` di `monitor55.json`.
- **V64** memilih waktu terendah yang memenuhi ambang. Saat target memberi kelonggaran, mesin mencoba menaikkan skor beat kunci, lalu adegan yang lebih berat. Jika perkiraan tercepat sudah melampaui target, `over_budget` menjadi benar. Render tetap berjalan dengan kualitas terjaga. `fastest_seconds` dan `estimated_seconds` merupakan perkiraan. Hasil tergantung variasi beban dan biaya render referensi.
- **V65** menggunakan hingga 30 segmen sejenis pada perangkat dan tahap yang sama. Mesin mengutamakan lokasi yang sama setelah tiga pengamatan. Segmen cache, perbaikan parsial, percobaan gagal dan episode aktif dikecualikan. Median waktu aktual per frame memperbarui perkiraan. Bila V54 harus meningkatkan samples dalam delapan pengamatan terakhir, mesin menghindari tingkat yang ditolak selama masih ada tingkat lebih tinggi di tabel. Periksa `checks.sampling65` dan `checks.actual_samples` pada `production_audit.json` setelah render.

Setelah upgrade, jalankan ulang check, preview dan inspeksi. Rencana nonarsip dengan versi 55 atau 65 otomatis dibaca sebagai 80. Bukti pengukuran dan riwayat perangkat tetap lokal. Uji regresi dapat dijalankan dengan `python tools/check_adaptive65.py`.

## Produksi dan estimasi

```sh
python make_video.py new episode_41 --generate
python make_video.py story episode_41
python make_video.py voice episode_41
```

Lengkapi rencana aksi dan properti mengikuti [panduan cerita](STORY45.md). Setelah timing tersedia, lanjutkan dengan perintah berikut.

```sh
python make_video.py estimate episode_41
python make_video.py check episode_41
python make_video.py preview episode_41
```

- **V49** mengurutkan segmen berdasarkan biaya dan menjalankan adegan berat secara terpisah dalam mode adaptif. QUICK mengurutkan berdasarkan jumlah frame. Saat kapasitas turun, mesin mengurangi penerimaan pekerjaan baru. Pekerjaan yang sudah berjalan dapat menyelesaikan segmennya.
- **V50** menulis `estimate55.json`. Estimasi awal mode adaptif memakai benchmark dan indikator karakter, properti, aksi, efek dan kerumunan. Setelah ada riwayat pada perangkat yang sama, jumlah vertex terukur dan waktu untuk lokasi serupa ikut memengaruhi estimasi. Angka awal tetap perkiraan. Estimasi disk sekitar 5 MiB per frame merupakan anggaran kasar. Periksa ruang kosong sebelum memulai. Waktu akhir juga dipengaruhi penyelarasan suara, pemrosesan gambar, pengodean, antrean dan QC.
- **V51** membagi mesh kotak dekorasi yang identik, mengurangi detail bevel pada burung latar berukuran kecil dan menggunakan tekstur permukaan preview maksimal 1024 piksel. Kualitas Blender preview juga mengurangi bayangan dekorasi kecil dan menyembunyikan dekorasi yang berada di luar bidang kamera sepanjang segmen. Final mempertahankan tekstur asli. Karakter dan properti cerita tidak diturunkan detailnya oleh pengaturan jarak ini.
- **V52** menggunakan proses Blender untuk beberapa pekerjaan. Dunia dan modul adegan dimuat ulang untuk mencegah kebocoran state. Worker didaur ulang setelah delapan permintaan render, saat penggunaan memori tinggi atau saat pemulihan. Cache tekstur preview dipakai lintas episode. Segmen yang masih valid dapat dilewati. Checkpoint mentah memulihkan PNG valid saat pekerjaan terputus. Perubahan input, ukuran, samples, perangkat render atau dependensi membatalkan cache terkait. Interupsi saat komposisi dapat memerlukan render ulang segmen untuk mencegah efek ganda.

Periksa `visual_review.json`, `studio.html` dan lembar kontak. Selesaikan semua temuan serta `inspection.json` sesuai [prosedur inspeksi](../README-FINAL.md). Lanjutkan setelah lulus.

```sh
python make_video.py final episode_41
```

## Pemantauan dan pemulihan

Gunakan terminal kedua untuk melihat kondisi terakhir. Ganti nama episode sesuai folder Anda.

```sh
python make_video.py monitor episode_41 --watch
```

**V53** memperbarui `monitor55.json` saat render. Lihat profil, beat aktif, frame, perkiraan sisa waktu, RAM, GPU, suhu, disk dan percobaan ulang. Angka persentase termasuk PNG yang masih diperiksa. Mesin menghentikan penerimaan pekerjaan ketika ruang disk turun di bawah 256 MiB. Sistem menunggu maksimal dua menit untuk memulai lagi saat memori kritis atau sensor melaporkan CPU ≥92°C atau GPU ≥86°C. Proses tanpa kemajuan selama 15 menit dapat dimulai ulang. Batas percobaan segmen dan kegagalan proses FFmpeg adalah tiga kali. Periksa log dan perbaiki penyebab bila tetap gagal.

Setelah proses sebelumnya berhenti, jalankan satu pemulihan untuk episode yang sama.

```sh
python make_video.py resume episode_41
```

Mesin membaca `run55.json` untuk menentukan preview atau final dan memeriksa perangkat kembali. Jangan merender dua kali ke folder episode yang sama secara bersamaan. Untuk menyusun ulang dari segmen final yang sudah valid, gunakan `python make_video.py post episode_41`. Gunakan `--force` hanya bila memang ingin menggambar ulang seluruh segmen.

V55.1 mengunci satu penulis per episode. Batas pekerjaan yang tersimpan bisa diturunkan dengan `--jobs 1`. Untuk pemulihan setelah reboot, penjadwal lokal dapat memanggil `python make_video.py resume episode_41 --if-interrupted` dari folder proyek. Tidak ada layanan yang dipasang otomatis. Worker yang gagal dicoba maksimal tiga kali. Antrean naik bertahap setelah dua keberhasilan jika memori dan suhu mengizinkan.

Segmen yang sudah jadi memiliki SHA-256 untuk animasi, lapisan wajah dan PNG. Jika satu PNG berubah, mesin membuat penggantinya di folder kerja, menerapkan efek sekali, kemudian mengganti frame tersebut. Perubahan input atau kegagalan perbandingan kualitas dapat memicu render ulang penuh. MP4 baru disimpan sementara di `pending55.mp4` dan menggantikan `out.mp4` setelah lolos pemeriksaan kesalahan. Peringatan masih harus diperiksa.

## Kualitas dan riwayat

**V54** pada final adaptif membandingkan frame awal, tengah, akhir dan puncak aksi V9 pada segmen final baru dengan render referensi tanpa pengurangan detail, memakai sedikitnya 12 samples. Selisih warna, residu detail, outlier piksel atau penurunan ketajaman yang besar memicu render ulang segmen pada kualitas referensi. Periksa `segs/<nomor>/benchmark.json` dan `render_stamp.json`. Inspeksi akhir MP4 juga mengukur gejala frame identik, gambar gelap, kedipan, wajah buram, blok kompresi dan bayangan gerak. Tinjau peringatan `final_qc.json` bersama pemeriksaan audio, sinkronisasi dan keterbacaan wajah. Interpretasi artistik tetap memerlukan inspeksi visual.

**V55** menyimpan hingga 100 catatan render yang mencapai QC akhir di `bounce/clips/production_history/performance55.json`. Periksa `python make_video.py performance`. Durasi per tingkat kompleksitas membantu estimasi berikutnya. Percobaan ulang pada render final paralel dapat menurunkan batas pekerjaan di produksi berikutnya. Riwayat lokal juga memuat `hardware55.json`, `benchmark55.json`, `profile55.json` dan cache tekstur. Simpan data perangkat dan episode di luar GitHub.

Di folder riwayat, `devices55/` menyimpan pengukuran per profil perangkat dan `failures55.json` mencatat proses terputus yang sempat dilaporkan. `error_percent` membandingkan estimasi dengan waktu antrean render tanpa cache. Nilai lokal opsional `render_cost_per_hour` pada `settings.json` memberi perkiraan biaya waktu render dalam satuan mata uang pilihan Anda. Biaya penyimpanan dan pemrosesan setelah render tidak termasuk.

## Pengujian

```sh
python -m pip install espeakng-loader
python tools/check_validation55.py
python tools/check_stabilization55.py
python tools/check_render55.py
python tools/check_quick.py
python tools/check_production.py
```

Pengujian offline menggunakan data simulasi. Lihat [matriks pengujian](STABILIZATION55.md) untuk pengujian dengan Blender. Jalankan benchmark pada perangkat produksi untuk mengukur performa nyata. Tidak ada jaminan peningkatan kecepatan tertentu.

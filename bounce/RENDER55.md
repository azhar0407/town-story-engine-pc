# Render Intelligence V46–V55.2

Produksi baru menjalankan V55 bersama Story V45, World V35, Cinematic V25 dan Acting V11. Pertahankan pemeriksaan audio, preview lengkap, inspeksi tertulis dan QC video final. Arsip memakai alur lamanya. Profil diukur pada perangkat tempat Blender dijalankan. Hasil pengukuran VM tidak menentukan pengaturan PC lain.

Ikuti [validasi V55.2](VALIDATION55.md). Semua frame hasil grading diperiksa sebelum caption. Periksa `production_audit.json` dan jalankan `python make_video.py audit episode_41` setelah ekspor. Preview yang gagal membatalkan bukti preview terdahulu.

## Pertama kali di PC, laptop atau VM

Jalankan dari folder utama proyek di lingkungan Python yang dipakai untuk produksi.

```sh
python setup_check.py --fix
python make_video.py hardware
python make_video.py optimize
```

Setup memasang `psutil` untuk pemantauan. Jika memasang dependensi secara manual dengan `requirements.txt`, pasang juga `python -m pip install psutil`. Hubungkan laptop ke listrik dan hentikan pekerjaan berat lain sebelum kalibrasi. Pastikan sesi desktop atau server menyediakan konteks grafis yang mendukung EEVEE. CUDA saja tidak membuktikan dukungan grafis.

- **V46** memeriksa CPU, batas CPU dan memori cgroup v2, RAM, swap, disk, sistem operasi, virtualisasi, daya, GPU, driver, Blender dan FFmpeg. Tahap `new`, `voice` dan `check` menjalankan pemeriksaan sistem. Perintah `hardware` juga menggambar satu frame untuk meminta identitas renderer dari Blender. Informasi baterai, jenis media, temperatur, VRAM dan penggunaan GPU bergantung pada sensor dan driver. Nilai kosong berarti data tidak tersedia. Bandwidth I/O diukur dengan berkas kecil dan pembacaan bisa memakai cache OS.
- **V47** menjalankan uji EEVEE pada penggunaan pertama `optimize`, `estimate` atau render. Uji sintetis mencakup karakter blok sederhana, dialog, kerumunan, fokus sinematik, gerak kamera, close-up, partikel dan cuaca. Untuk pengukuran 1080×1920, mesin merender Noir di kamar tidur dengan rig asli dan 6 samples. Mesin membandingkan waktu efektif per rangkaian uji dengan satu hingga enam proses, sesuai batas perangkat. Pengujian berhenti ketika peningkatan sudah kecil. Pengukuran bisa memakan beberapa menit pada CPU. Gunakan `python make_video.py benchmark` untuk mengulang pengukuran penuh.
- **V48** memilih ECO, BALANCED, PERFORMANCE, ULTRA atau CLOUD. Software renderer seperti llvmpipe dan laptop dalam mode baterai dibatasi satu proses. Mode preview memilih 1, 2 atau 4 samples. Final memakai 1080×1920 dengan minimal 6 samples, 8 untuk ULTRA. Pengaturan `render_jobs` dalam `settings.json` dan opsi `--jobs` membatasi paralelisme. Hapus batas lokal yang lama jika ingin memakai seluruh hasil kalibrasi. Pertahankan nilai default jika tidak yakin.

Pemeriksaan singkat memvalidasi renderer saat menggunakan kembali kalibrasi. Mesin mengulang pengukuran setelah perubahan identitas perangkat, driver terdeteksi, sumber daya laptop, Blender atau kode render terkait, setelah 30 hari, atau ketika dua hasil final terakhir lebih lambat dari median sebelumnya lebih dari 60% dengan sedikitnya lima pengamatan. Waktu scene sangat bervariasi, jadi periksa riwayat sebelum menyimpulkan penyebabnya.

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

- **V49** mengurutkan segmen berdasarkan biaya dan menjalankan adegan berat secara terpisah. Saat kapasitas turun, mesin mengurangi penerimaan pekerjaan baru. Pekerjaan yang sudah berjalan dapat menyelesaikan segmennya.
- **V50** menulis `estimate55.json`. Estimasi awal memakai benchmark dan indikator karakter, properti, aksi, efek dan kerumunan. Setelah ada riwayat pada perangkat yang sama, jumlah vertex terukur dan waktu untuk lokasi serupa ikut memengaruhi estimasi. Angka awal tetap perkiraan. Estimasi disk sekitar 5 MiB per frame merupakan anggaran kasar. Periksa ruang kosong sebelum memulai. Waktu akhir juga dipengaruhi penyelarasan suara, pemrosesan gambar, pengodean, antrean dan QC.
- **V51** membagi mesh kotak dekorasi yang identik, mengurangi detail bevel pada burung latar berukuran kecil dan menggunakan tekstur permukaan preview maksimal 1024 piksel. Hanya preview yang mengurangi bayangan dekorasi kecil dan menyembunyikan dekorasi yang berada di luar bidang kamera sepanjang segmen. Final mempertahankan tekstur asli. Karakter dan properti cerita tidak diturunkan detailnya oleh pengaturan jarak ini.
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

**V54** membandingkan frame awal, tengah, akhir dan puncak aksi V9 pada segmen final baru dengan render referensi tanpa pengurangan detail, memakai sedikitnya 12 samples. Selisih warna, residu detail, outlier piksel atau penurunan ketajaman yang besar memicu render ulang segmen pada kualitas referensi. Periksa `segs/<nomor>/benchmark.json` dan `render_stamp.json`. Inspeksi akhir MP4 juga mengukur gejala frame identik, gambar gelap, kedipan, wajah buram, blok kompresi dan bayangan gerak. Tinjau peringatan `final_qc.json` bersama pemeriksaan audio, sinkronisasi dan keterbacaan wajah. Interpretasi artistik tetap memerlukan inspeksi visual.

**V55** menyimpan hingga 100 catatan render yang mencapai QC akhir di `bounce/clips/production_history/performance55.json`. Periksa `python make_video.py performance`. Durasi per tingkat kompleksitas membantu estimasi berikutnya. Percobaan ulang pada render final paralel dapat menurunkan batas pekerjaan di produksi berikutnya. Riwayat lokal juga memuat `hardware55.json`, `benchmark55.json`, `profile55.json` dan cache tekstur. Simpan data perangkat dan episode di luar GitHub.

Di folder riwayat, `devices55/` menyimpan pengukuran per profil perangkat dan `failures55.json` mencatat proses terputus yang sempat dilaporkan. `error_percent` membandingkan estimasi dengan waktu antrean render tanpa cache. Nilai lokal opsional `render_cost_per_hour` pada `settings.json` memberi perkiraan biaya waktu render dalam satuan mata uang pilihan Anda. Biaya penyimpanan dan pemrosesan setelah render tidak termasuk.

## Pengujian

```sh
python -m pip install espeakng-loader
python tools/check_validation55.py
python tools/check_stabilization55.py
python tools/check_render55.py
python tools/check_production.py
```

Pengujian offline menggunakan data simulasi. Lihat [matriks pengujian](STABILIZATION55.md) untuk pengujian dengan Blender. Jalankan benchmark pada perangkat produksi untuk mengukur performa nyata. Tidak ada jaminan peningkatan kecepatan tertentu.

# V55.1 · Pemeriksaan produksi dan pemulihan

Patch ini aktif pada jalur produksi V11, V25, V35, V45 dan V55. Versi numerik rencana tetap sama. Setelah memperbarui mesin, jalankan kembali pemeriksaan, preview dan inspeksi sesuai [README-FINAL](../README-FINAL.md). Bukti lama tidak berlaku untuk kode baru. Arsip lama tetap memakai jalurnya sendiri.

## Matriks 40 pemeriksaan

Setiap baris menyebut perilaku yang bisa diperiksa dan batas buktinya. Pengujian laboratorium tidak memberi izin unggah. Tidak ada spesifikasi penerimaan terpisah untuk V0 dan V1 dalam riwayat yang diperiksa.

| No. | Pemeriksaan | Bukti dan batas |
|---|---|---|
| 1 | Kode keluar CLI | `check` gagal saat ada masalah. Final dan post memeriksa `check55.json` yang cocok dengan sumber. |
| 2 | Pengecualian lintas tahap | Gabungkan kode aktif saat preview dan final. Tolak alasan pendek, kode usang, pengecualian alignment dan pengukuran wajib. |
| 3 | Uji tanpa klip pribadi | `regression_fixtures.py` membuat tiga skenario sementara. Uji dasar memakai jalur ekspresif lama yang terisolasi. Uji produksi memakai V11. |
| 4 | Lokasi klimaks | Dahulukan `story_role=climax`, lalu gunakan aturan lama bila peran tidak tersedia. |
| 5 | Dua belas slot | Uji genre kosong, metrik hilang, jendela kosong, durasi meleset dan seri. |
| 6 | Perbaikan frame | Uji PNG terpotong dan penggantian PNG valid. Periksa waktu modifikasi frame lain serta hasil efek flash. |
| 7 | Lanjut render | Pertahankan batas pekerjaan, samples, DOF dan opsi episode. Perangkat baru tetap diukur. |
| 8 | Satu penulis | Kunci OS mencegah dua render menulis ke episode yang sama. Uji lokal memakai Linux. |
| 9 | Proses terhenti | Maksimal tiga percobaan worker, kapasitas bertahap dan `resume --if-interrupted`. Penjadwal OS bersifat opsional. |
| 10 | Integritas | SHA-256 melindungi penggunaan ulang bake, lapisan wajah dan PNG dari perubahan tak terdeteksi. MP4 sementara diperiksa sebelum penggantian. |
| 11 | Pemeran | Validasi aset seluruh sepuluh karakter resmi. |
| 12 | Gestur | `test_expressive.py` melakukan bake semua gestur dasar dan memeriksa angka yang dapat diserialkan. |
| 13 | Ekspresi | Validasi 41 nama wajah termasuk alias pada setiap pemeran. Pengujian ini memeriksa ketersediaan aset. |
| 14 | Mulut dan suara | Uji audio lokal dengan dan tanpa transkrip. Produksi memerlukan Andrew dan pemeriksaan independen Whisper small. |
| 15 | Kontak | Periksa tinggi ujung pena, perpindahan telepon, jarak tangan dan kepemilikan aksi V8–V9. |
| 16 | Sambungan pose | `motion55` menandai perubahan sendi di atas 90° saat posisi akar hampir tetap di potongan gambar. |
| 17 | Telapak kaki | Peringatan gerak mendatar beruntun dekat lantai dunia. Tangga, permukaan miring dan seluncuran yang disengaja perlu ditinjau. |
| 18 | Kamera | Periksa proyeksi kepala, arah wajah, perbaikan kamera V10 dan objek penghalang pada frame. |
| 19 | Banyak tokoh | Uji komposisi empat pemeran, reaksi pendengar dan perubahan ekspresi. |
| 20 | Cahaya dan stereo | Uji pemeriksaan sorotan wajah dan panning. Evaluasi warna, pantulan dan suara akhir tetap dilakukan per episode. |
| 21 | Katalog | Bangun mesh dan periksa bahan 540 item perluasan dunia. |
| 22 | Lokasi | Bangun 60 lokasi, periksa dimensi dan gambar diagnostik Workbench. Warna acak membantu membedakan objek. |
| 23 | Variasi latar | Uji sepuluh tata kelas dan 16 cuaca. Belum mencakup seluruh produk silang lokasi, cuaca dan kamera. |
| 24 | Kostum | Bangun 100 pasangan pemeran dan pakaian. Periksa posisi aksesori dan potensi tembus saat karakter bergerak secara visual. |
| 25 | Properti bergerak | Uji 16 properti dengan beberapa aksi. Furnitur mengikuti jenis lokasi dan tetap mendukung titik interaksi. |
| 26 | Riwayat | Simulasi 51 episode untuk jendela 40 lokasi. Impor riwayat asli dengan `import-stories --folders` dari lama ke baru. |
| 27 | Pembicara | Atribusi nama sebelum atau setelah kutipan, serta narator untuk catatan. Periksa manual dialog implisit. |
| 28 | Durasi | Validasi waktu kata, urutan, batas rekaman dan rentang slot. Durasi aktual berasal dari audio. |
| 29 | Struktur cerita | Uji semua kartu, genre, variasi pembuka, aturan, konflik dan penutup. Tinjau `story_report.html` sebelum merekam. |
| 30 | Analitik | Uji CSV lokal, pemetaan dan retensi sintetis. Hanya data kanal yang diimpor dapat menjelaskan perilaku audiens sebenarnya. |
| 31 | Perangkat | Inventaris OS, CPU, daya, disk, GPU dan renderer EEVEE aktif. Identitas adapter tidak menjamin ketersediaan VRAM. |
| 32 | Kalibrasi | Uji sintetis ditambah satu frame Noir di kamar tidur pada 1080×1920 dan 6 samples. |
| 33 | Kompleksitas | Catat mesh, vertex, bahan dan lampu. Gunakan riwayat lokasi dan perangkat untuk memperbarui estimasi. |
| 34 | Detail | Berbagi mesh dan tekstur preview, kurangi bevel dekorasi kecil dengan batas proyeksi. |
| 35 | Bayangan dan objek luar kamera | Periksa semua posisi kamera sebelum menyembunyikan dekorasi statis kecil pada preview. Pertahankan detail properti utama. |
| 36 | Proses Blender | Gunakan ulang proses dengan pemisahan adegan dan daur ulang berdasarkan memori serta jumlah permintaan. Tidak menjumlahkan VRAM beberapa GPU. |
| 37 | Referensi visual | Bandingkan awal, tengah, akhir dan puncak aksi V9 terhadap minimal 12 samples. Uji selisih, detail, ketajaman, retry dan gejala temporal. |
| 38 | Riwayat perangkat | `devices55/` dan `failures55.json` memisahkan catatan sukses dan gangguan yang sempat dilaporkan. |
| 39 | Kecepatan dan biaya | Catat waktu aktual, galat estimasi pada render penuh serta biaya bila tarif per jam tersedia. |
| 40 | Uji video | Blender EEVEE, pemulihan PNG nyata, H.264/AAC dan decode QC 12 frame pada 144×256. Uji ini berdurasi setengah detik. |

## Menjalankan pemeriksaan

Gunakan lingkungan Python proyek. Paket suara berikut hanya untuk membuat data uji temporer. Jangan menggunakannya untuk produksi.

```sh
python -m pip install espeakng-loader
python bounce/tools/test_expressive.py
python bounce/tools/test_video_defaults.py
python tools/check_stabilization55.py
python tools/check_render55.py
python tools/check_production.py
python tools/check_waivers.py
python tools/check_story45.py
python tools/check_world35.py
blender -b -t 2 --python-exit-code 1 -P tools/check_world_blender.py
python tools/smoke_render55.py
```

Untuk menyimpan tampilan diagnostik, tambahkan `-- --gallery <folder-kosong>` setelah nama skrip Blender. Gunakan folder di luar repositori. Periksa juga rangkaian `tools/check_acting_v*.py` dan `tools/check_cinematic_v*.py` saat mengubah gerak atau kamera.

## Batas verifikasi

VM Linux dengan Blender 4.3.2 memakai llvmpipe dan profil ECO satu pekerjaan. Benchmark penuh dan video pendek menguji dua hal yang berbeda. Perangkat fisik Windows, macOS, GPU diskret, beban beberapa GPU, pemulihan setelah listrik padam, video panjang dengan suara Andrew dan data kanal asli memerlukan verifikasi tersendiri. Tidak ada jaminan waktu render, kualitas artistik atau jumlah penonton.

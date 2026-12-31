# Produksi lintas perangkat V80

Jalankan perintah dari direktori utama repo dengan lingkungan Python aktif.

```sh
python make_video.py produce episode_41
```

Gunakan nama yang sama untuk melanjutkan. Periksa `bounce/clips/episode_41/production80.json` bila proses terhenti. Selesaikan temuan, tinjau [panduan inspeksi](../README-FINAL.md#pengawasan-produksi), lalu ulangi perintah. Untuk nama baru, mesin membuat draf otomatis atau menerima `--script cerita.txt`. Gunakan `new` dan `story` lebih dahulu jika ingin memilih draf secara manual.

[V218](VISUAL220.md) memilih biaya efek dari informasi perangkat yang sama. Periksa `visual220.json` untuk profil efektif. Jika renderer gagal pada efek tingkat tinggi, mesin mencoba efek ringan lebih dahulu pada seluruh tahap. Bukti segmen menjaga agar hasil berbeda profil tidak tercampur.

## V65.2–V69 · Memilih renderer dan profil

- **V65.2** mengaktifkan AUTO secara bawaan pada produksi baru. `--mode quick` melewati uji render dan memakai satu sample. `--mode adaptive` menjalankan [kalibrasi V65](RENDER55.md#kalibrasi-v56v65) beserta referensi final. Ulangi opsi mode pilihan saat menjalankan kembali `produce`.
- **V66** membaca sistem, Blender, CPU efektif, memori, batas cgroup jika tersedia, penyimpanan, daya dan informasi GPU dari OS serta driver. Jalankan `python make_video.py hardware` untuk melihat hasilnya.
- **V67** memeriksa renderer yang benar-benar menggambar frame Blender. VM dengan akses GPU dapat memperoleh profil GPU. Jika GPU host tidak terlihat dan renderer memakai llvmpipe, AUTO memilih QUICK.
- **V68** menggunakan nilai dasar di bawah. Format standar memakai resolusi preview 540×960 dan final 1080×1920, keduanya 24 fps. [Studio V110](STUDIO110.md) menentukan pilihan keluaran lain saat membuat episode. Kualitas Blender saat preview selalu `preview`. Final dirender langsung pada resolusi penuh.
- **V69** menguji gambar 108×192 pada satu sample. Pada GPU, V106 juga mengukur close-up, kerumunan dan gerak. Batas waktu percobaan Blender 15 detik per jalur dengan anggaran total sekitar 30 detik di luar inventarisasi. Estimasi boleh memakai hasil lokal berumur kurang dari lima menit. Jika pengujian gagal, profil yang berhasil pada perangkat yang sama dalam 24 jam terakhir dapat dicoba dengan batas satu job dan satu sample.

| Profil AUTO | Samples preview | Samples final | Kualitas final | Maksimal jobs |
|---|---|---|---|---|
| QUICK | 1 | 1 | preview | 2 |
| LOW | 1 | 1 | preview | 1 |
| INTEGRATED | 1 | 2 | preview | 2 |
| ENTRY | 1 | 3 | preview | 2 |
| MID | 2 | 6 | final | 3 |
| HIGH | 3 | 8 | final | 4 |
| WORKSTATION | 4 | 12 | final | 6 |

Lihat profil terakhir di `bounce/clips/production_history/profile80.json`. Untuk membatasi AUTO, gunakan `--jobs 1` atau tetapkan `auto_render_jobs` di `settings.json`. Batas awal 6. Nilai lama `render_jobs` masih digunakan pada jalur adaptif. Angka tersebut adalah batas atas, bukan jaminan jumlah proses aktif.

## V70–V74 · Pemulihan dan kecepatan

- **V70** memulai dari Blender bawaan. Di Linux, AUTO dapat mencoba GPU alternatif, Mesa llvmpipe dan Xvfb sesuai dukungan sistem. Pasang driver dan Mesa pada mesin render. Jalur Xvfb memerlukan `xvfb-run` dan `xauth`. Ketika worker gagal berulang kali pada render lengkap, AUTO mencoba jalur tersisa. Periksa `renderer_failure80.json` di folder riwayat jika tidak ada renderer yang berhasil.
- **V70** juga menyediakan pengujian opsional `python make_video.py optimize --validate-cpu` saat EEVEE berfungsi. Pengujian membandingkan tiga gambar rig Noir dengan Cycles CPU. Hanya hasil lulus untuk perangkat, versi mesin dan aset yang sama yang mengizinkan cadangan ini. Periksa `cycles80.json`. Cycles bisa berbeda warna dan detail. Komputer tanpa renderer yang berfungsi memerlukan perbaikan driver atau pemindahan produksi.
- **V71** memantau kapasitas saat render. Baterai dan tekanan memori mengurangi paralelisme. Suhu atau memori kritis dapat menjeda antrean. Jika kondisi tidak pulih, perbaiki penyebabnya dan lanjutkan. Sensor yang tersedia bergantung pada perangkat.
- **V72** mengalokasikan lebih banyak samples pada adegan berat dan beat penting ketika nilai dasar lebih dari satu. Adegan sederhana dapat memakai lebih sedikit. QUICK tetap satu sample. Periksa `estimate55.json` dan `production_audit.json` untuk membandingkan rencana dan hasil.
- **V73** menyimpan pemeriksaan segmen dengan kunci relatif. Setelah penghentian proses, pindahkan folder episode lengkap ke mesin dengan kode dan aset yang sama jika perlu. Jalankan `python make_video.py resume episode_41` untuk melanjutkan tahap render. AUTO memeriksa ulang perangkat. Frame yang rusak dapat diperbaiki satu per satu. Perubahan renderer atau parameter menggambar ulang segmen yang tidak cocok.
- **V74** membaca riwayat lokal dengan kunci perangkat. Data render utuh membantu memilih batas jobs dan mengestimasi durasi berdasarkan lokasi atau tingkat kerumitan. Waktu dapat belum diketahui pada mesin baru. Gunakan `python make_video.py performance` untuk meninjau catatan.

## V75–V80 · Penyelesaian produksi

- **V75** menjalankan draf, suara, laporan cerita, check, preview, inspeksi, final dan audit. Agen atau editor harus mengisi catatan inspeksi per beat yang sesuai preview terkini. Tinjau `out.mp4` dan draf `upload-packages/episode-41-upload-package.md` sebelum publikasi manual. Hasil yang masih valid dapat digunakan kembali.
- **V76** memeriksa dependensi sebelum `produce`. Paket Python yang hilang dapat dipasang dalam lingkungan virtual. Font bawaan yang hilang dapat dipulihkan dari Git lokal. `--repair` mengizinkan upaya instalasi Python di luar lingkungan virtual, FFmpeg, FFprobe dan Blender melalui pengelola paket yang didukung. Instalasi bergantung pada hak akses dan ketersediaan paket. Gunakan Blender 4.2 atau lebih baru.
- **V77** memperkirakan kebutuhan ruang, membersihkan file sementara encoder milik mesin dan mempertahankan cache pemulihan. Di bawah 256 MiB ruang kosong, kosongkan disk lalu lanjutkan.
- **V78** mencoba encoder H.264 yang sesuai dengan perangkat melalui tes FFmpeg, termasuk VideoToolbox, NVENC, QSV atau AMF. Jika gagal, mesin mencoba libx264. Pemeriksaan jumlah frame dan QC video tetap aktif. Dukungan encoder terpisah dari kemampuan Blender.
- **V79** mencoba Edge Andrew hingga tiga kali. Bila layanan terputus, rekaman lama tetap tersimpan. Lanjutkan saat jaringan pulih. Gunakan `--redo` untuk meminta rekaman baru secara eksplisit. Rekaman dan waktu kata wajib [terverifikasi](VALIDATION55.md).
- **V80** memisahkan hasil QC menjadi `critical`, `warning` dan `info` di `production_audit.json`. Jalankan `python tools/check_universal80.py` untuk simulasi perangkat dan uji encoder lokal. `python tools/release_tests.py` juga menguji render Blender, perbaikan frame, penggabungan audio dan pembacaan ulang MP4. Simulasi perangkat tidak menguji driver fisik masing-masing GPU.

# V55.2 · Validasi produksi

Rencana produksi baru tetap memakai Acting V11, Cinematic V25, World V35, Story V45 dan `render_version` 65. [Render V65.1](RENDER55.md) memakai bukti render revisi 65.1. Bukti audio Andrew tetap memakai skema 55.2. Setelah upgrade, ulangi voice untuk rekaman yang belum terverifikasi, kemudian check, preview dan inspeksi setiap beat sebelum final. Gunakan nama baru untuk produksi baru.

## Narasi dan waktu

`python make_video.py voice episode_41` menggunakan Edge TTS dengan suara en-US-AndrewNeural. Mesin menyimpan identitas penyedia dan suara yang diminta, beserta SHA-256 naskah dan rekaman dalam `audio/voice55.json`. Persiapan menambahkan hash WAV dan `timings.json`. Perubahan salah satu berkas terdeteksi saat pemeriksaan. Bukti lokal ini melacak asal berkas dari proses pembuatan suara. Bukti tersebut tidak mengautentikasi identitas pembicara lewat biometrik dan tidak tahan terhadap pemalsuan seluruh berkas oleh pihak yang menguasai folder.

Jika rekaman lama belum terverifikasi atau naskah berubah, jalankan `python make_video.py voice episode_41 --redo`. Versi MP3 lama dicadangkan dalam `audio/takes/` sebelum diganti setelah permintaan Edge berhasil. Mesin tidak memilih rekaman eksternal berdasarkan urutan nama berkas. Arsip tetap memiliki jalur kompatibilitas.

Setiap kata memerlukan interval positif, berurutan, tanpa tumpang tindih dan di dalam durasi rekaman. Dua interval bersebelahan boleh berbagi batas. Jika perlu, penyelaras mencoba lagi dengan pencocokan kata wajib. Jika waktu masih tidak lengkap, produksi berhenti. Check tetap membandingkan rekaman dengan transkripsi Whisper small secara independen.

## Pemeriksaan tahap demi tahap

| Tahap | Bukti di folder episode | Kondisi berhenti |
|---|---|---|
| `check` | `check55.json` dan `production_audit.json` | Masalah naskah, staging, audio atau sumber yang berubah |
| `preview` | `preview55.json` setelah pemeriksaan video dan `visual_review.json` | Check tidak sesuai, segmen rusak, urutan frame berlubang, gambar hampir polos atau QC MP4 gagal |
| Inspeksi | `inspection.json` | Sumber berbeda atau catatan beat tidak lengkap |
| `final` dan `post` | `final_qc.json`, `production_audit.json` dan `out.mp4` | Bukti lama, audio hening, frame hilang atau masalah wajib lain |
| `audit` | Membaca ulang laporan dan menghitung SHA-256 MP4 | Hasil bukan tahap final/post, sumber berubah, QC gagal, resolusi salah atau hash MP4 berbeda |

Pemeriksaan visual membaca setiap PNG hasil grading sebelum penambahan caption. Pemeriksaan video juga membaca gambar hasil decode. Jika ada masalah, periksa waktu frame yang dilaporkan, termasuk flash yang dirancang secara sengaja. Tinjau kamera, subjek dan efek sebelum merender kembali.

`production_audit.json` menunjukkan tahap terakhir, temuan dan pemeriksaan yang telah dijalankan. Status `review` berarti masih ada peringatan untuk ditinjau. Status `passed` tetap memerlukan penilaian editorial. Ketika proses dimatikan paksa, status dapat tertinggal di `running`. Periksa monitor dan proses aktif sebelum menjalankan resume. Pemeriksaan ulang dapat mengganti laporan tahap sebelumnya.

## Pengujian rilis

```sh
python -m pip install espeakng-loader
python tools/release_tests.py
```

Skrip publikasi menjalankan rangkaian ini sebelum staging. Pengujian memakai interpreter terpisah, Blender dan FFmpeg. Audio uji lokal hanya dibuat dalam folder sementara. Tes dari naskah singkat mencakup penyelarasan audio, bake, render EEVEE 144×256, pemulihan satu PNG rusak, grading, caption, pengodean H.264/AAC dan pemeriksaan MP4. Pengujian ini tidak memberikan persetujuan produksi.

Uji 30–150 detik mengukur pengindeksan waktu sintetis. Uji lokasi dan cuaca mencakup perencanaan 60 × 16 kombinasi. Uji lintasan mencakup 1.070 pasangan benda dan jenis gerak. Kualitas gambar di seluruh kombinasi, kontak saat berpakaian, episode panjang dengan Andrew, perangkat fisik lain dan hasil kanal asli perlu diverifikasi terpisah. Lihat [matriks pemeriksaan sebelumnya](STABILIZATION55.md) dan [panduan cerita](STORY45.md).

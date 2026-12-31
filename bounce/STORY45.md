# Panduan produksi Story V36–V45

Semua produksi baru memakai [V161–V190](RETENTION190.md), Story V45, World V35, Cinematic V25 dan akting V11. Gunakan Noir sebagai tokoh utama dan narator bahasa Inggris. Mesin bekerja dengan katalog cerita dan aturan lokal. Skor editorial membantu memilih bahan untuk ditinjau. Tidak ada jaminan video akan viral.

## Sebelum membuat episode berikutnya

Jika tersedia, masukkan folder video selesai dari yang paling lama ke paling baru. Ganti contoh di bawah dengan nama folder yang benar. Setiap folder perlu `plan.json` berisi teks per adegan. Sertakan `timings.json` yang cocok agar penurunan retensi bisa dipetakan ke cerita.

```sh
python make_video.py import-stories --folders bounce/clips/episode_01 bounce/clips/episode_02
```

Impor membaca arsip tanpa mengubahnya. V55.1 turut mengimpor pola dunia ke basis data lokasi bila lokasi setiap beat diketahui. Untuk `set: auto`, sertakan `world_report.json` yang sesuai. Jika bukti belum cukup, mesin hanya mengimpor riwayat naskah. Nama folder menjadi identitas unik. Impor ulang memperbarui catatan. Riwayat naskah terpisah dari [riwayat lokasi dan properti](WORLD.md). Setelah render final penuh 1080×1920, mesin mencatat episode secara lokal di `bounce/clips/production_history/story45.sqlite`. Saat menganalisis episode baru untuk pertama kalinya, mesin menyimpan `story_snapshot.json` agar riwayat dan rekomendasi tetap sama sepanjang produksi. Masukkan data lama dan analitik sebelum membuat draf baru.

## Membuat dan memeriksa draf

Jalankan satu perintah `new` per episode dari folder utama. Pilih nama baru untuk setiap draf.

```sh
python make_video.py new episode_41 --generate
python make_video.py new episode_42 --generate --genre comedy
python make_video.py new episode_43 --script my_story.txt --genre mystery --target 70
python make_video.py story episode_41
```

Buka `bounce/clips/episode_41/story_report.html` di peramban. Versi JSON menyertakan rincian penilaian dan alternatif. Draf otomatis menyiapkan `script.txt`, kerangka adegan di `plan.json` dan usulan metadata di `upload-packages`. Untuk naskah manual, baca usulan di `revision`. Perintah `story` membaca teks dari `plan.json`. Samakan teks di kedua berkas sebelum membuat suara.

| Versi | Yang diperiksa |
|---|---|
| V36 | Peringkat 30 ide berdasarkan kebaruan, pembukaan, emosi, konflik, visual dan panjang. Katalog berisi 36 cerita utama dan 29 variasi dalam lima keluarga tambahan. Variasi satu keluarga bisa memiliki alur serupa. |
| V37 | Tiga opsi pembuka untuk cerita otomatis. Periksa kalimat “In this town” dan kata yang benar-benar terdengar dalam tiga detik pertama setelah audio diselaraskan. Pastikan aksi terlihat sejak bingkai pertama. |
| V38 | Durasi mengikuti pilihan di bawah. Naskah disesuaikan dengan memotong atau menambah bagian yang tersedia. |
| V39 | Sembilan bagian untuk pembuka, aturan, masalah, akibat, eskalasi, harapan palsu, kejutan, klimaks dan akhir. Acuan awal untuk 60 detik adalah 0, 3, 8, 15, 23, 32, 40, 50 dan 57 detik. Tinjau jeda perkembangan lebih dari delapan detik. |
| V40 | Sepuluh kategori emosi dari teks. Beberapa emosi dan titik balik memberi arahan akting pada draf otomatis dengan waktu yang sudah selaras. |
| V41 | Sepuluh pola kejutan serta pemeriksaan petunjuk awal. Pastikan penonton bisa memahami sebab dan akibatnya. |
| V42 | Perbandingan dengan premis 50 episode terakhir, pembukaan 30, kejutan dan akhir 20, konflik dan struktur 15, hubungan dan properti 10. Periksa kecocokan terdekat secara manual. |
| V43 | Saran revisi untuk pengulangan, kalimat, dialog, aturan dan tempo. Naskah asli penulis tetap dipertahankan. |
| V44 | Enam bentuk akhir meliputi putaran, petunjuk tersembunyi, dilema, emosi, komedi dan misteri. Tinjau judul alternatif dan komentar tersemat. |
| V45 | Analisis CSV lokal untuk membandingkan durasi, pembuka, genre, akhir dan bagian cerita yang kehilangan penonton. |

## Durasi dan suara

| Pilihan | Target dalam detik |
|---|---|
| `auto` dengan `--profile standard` | 55–75, awal 65. Draf otomatis V190 mulai dari uji 40 detik sebelum adaptasi |
| `comedy` | 30–45 |
| `weird` | 35–50 |
| `romance` | 45–65 |
| `mystery` | 55–85 |
| `horror` | 50–75 |
| `betrayal` | 60–90 |
| `drama` | 75–110 |
| `adventure` | 100–150 |

Anggaran awal memakai 2,85 kata per detik. Gunakan rekaman `en-US-AndrewNeural` dan hasil penyelarasan kata untuk semua waktu aksi, ekspresi, efek dan teks layar. Mesin membatasi percepatan episode baru hingga 1,06×. Jika durasi meleset, perbaiki naskah dan gunakan `voice --redo`.

```sh
python make_video.py voice episode_41
python make_video.py story episode_41
```

Lengkapi lokasi, posisi, objek, dialog, aksi nyata dan penanda kata dalam rencana sesuai [panduan staging](STORY_PIPELINE.md). Tinjau Noir di setiap titik penting. Kerangka otomatis masih memerlukan penyutradaraan. Jalankan langkah berikut secara berurutan. Selesaikan temuan dan inspeksi tertulis sesuai [aturan produksi](../AGENTS.md) sebelum `final`.

```sh
python make_video.py check episode_41
python make_video.py preview episode_41
python make_video.py final episode_41
```

## Eksperimen 12 episode

```sh
python make_video.py experiment
python make_video.py new trial_01 --generate --slot 1
```

Baca `bounce/clips/production_history/experiment45.json`. Ulangi dengan nama dan slot unik 2–12. Setiap kelompok A (35–45 detik), B (50–65), C (70–90) dan D (110–145) memuat satu misteri, petualangan dan drama. Slot menentukan genre dan rentang. Periksa durasi audio yang terukur. Jaga mutu produksi, waktu unggah dan umur pengamatan sebanding. Eksperimen kecil ini memberi petunjuk awal dan tidak membuktikan penyebab perbedaan.

## Menggunakan data YouTube

Siapkan CSV UTF-8 dari YouTube Studio. Gunakan satu baris per video dan periode sejak publikasi yang sama, misalnya tujuh hari pertama tiap video. CSV bisa dipisah dengan koma, titik koma atau tab. Gunakan titik desimal untuk berkas berkoma. Kolom kosong berarti tidak tersedia. Isi persentase dalam skala 0–100, misalnya 74.5 atau 74.5%. APV dan retensi bisa melebihi 100 karena penayangan ulang.

```csv
video_id,duration,views,stayed,swiped,avd,apv,likes,comments,shares,subscribers,genre,hook,ending,slot
```

Gunakan ID video atau kolom `clip` dan minimal satu metrik. `duration` dan `avd` (rata-rata durasi tonton) memakai detik atau format menit dan detik. `stayed` adalah persentase memilih menonton, `swiped` persentase melewati dan `apv` persentase rata-rata ditonton. Isi `slot` hanya untuk eksperimen. Berkas pemetaan opsional `mapping.csv` memakai kolom `video_id,clip`, dengan nama folder tanpa jalur. Kurva opsional `retention.csv` memakai `video_id,seconds,retention` dengan satu baris per titik.

```sh
python make_video.py learn analytics.csv --window-days 7
python make_video.py learn analytics.csv --mapping mapping.csv --retention retention.csv --window-days 7
```

Setiap impor mengganti laporan V45. V190 menyimpan riwayat terpisah untuk 24 jam dan tujuh hari. Masukkan `engaged` pada CSV untuk pembelajaran V190. Sertakan semua video yang ingin dibandingkan. Buka `bounce/clips/production_history/audience45.html` dan `audience45.json`. Bandingkan median serta tiga penurunan terbesar per kurva. Tanpa waktu selaras, bagian cerita dapat kosong. Untuk rekomendasi per kategori, masukkan umur pengamatan dengan `--window-days` dan sedikitnya dua kelompok dengan masing-masing tiga video yang memiliki `stayed` dan `apv`. Skor per video memakai rata-rata kedua angka dengan APV dibatasi 100 untuk perbandingan. Median tertinggi harus unik. Rekomendasi kelompok eksperimen juga perlu 12 slot dengan durasi yang sesuai. Data CSV tetap lokal. Jangan sertakan laporan, basis data dan CSV pribadi dalam commit.

## Uji offline

```sh
python tools/check_story45.py
python tools/check_production.py
python tools/check_world35.py
```

## Pemeriksaan V55.2

Verifikasi nama pembicara dan waktu dialog pada kutipan. Pengenalan atribusi memakai pola bahasa Inggris. Catatan tertulis tanpa pembicara dibaca Noir. Urutan waktu yang mundur, durasi kata tidak sah dan ketidaksesuaian naskah harus diperbaiki sebelum final.

Periksa `slots_filled`, `slots_validated`, `slots_paired`, `data_ready` dan `comparison_ready` di `audience45.json`. Untuk membandingkan kelompok, semua 12 episode perlu jumlah penayangan positif, genre yang cocok, durasi sesuai kelompok, nilai stayed dan APV serta `--window-days` positif yang berlaku sama untuk semua baris. Stayed dapat dihitung dari swiped. Pastikan sendiri rentang waktu ekspor CSV benar. Nilai seri dapat menghasilkan eksperimen lengkap tanpa pemenang.

Baris tanpa `views` atau dengan nol penayangan tetap terlihat dalam laporan dan dihitung pada `excluded_views`. Mesin mengecualikannya dari rekomendasi dan sinyal penurunan retensi. Ketika eksperimen belum lengkap, rekomendasi kelompok dan rentang durasi ditahan. Impor ulang laporan lama sebelum membuat episode baru. Riwayat yang sudah dibekukan pada episode berjalan tetap dipertahankan.

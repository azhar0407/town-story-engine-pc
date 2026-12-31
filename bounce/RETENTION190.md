# Produksi Shorts dan retensi V161–V190

[V190](../README.md) menggabungkan [Story V45](STORY45.md), [Studio V110](STUDIO110.md) dan [katalog V160](CITY160.md). Tidak ada dependensi Python baru. Gunakan FFmpeg untuk pemeriksaan MP4. Analitik lokal bersifat opsional.

## Produksi

Pilih satu jalur dengan nama baru. Perintah pertama menjalankan proses sampai tahap yang memerlukan tinjauan. Ulangi setelah memperbaiki temuan dan melakukan inspeksi preview yang sebenarnya.

```sh
python make_video.py produce episode_41 --profile short
python make_video.py new episode_42 --generate --profile short --genre comedy
python make_video.py story episode_42
python make_video.py new episode_43 --generate --profile standard
```

- `auto` berlaku tanpa flag. Draf otomatis tanpa genre khusus, slot atau target memakai uji 40 detik, kecuali bila kelompok durasi lain unggul. Target adaptif kelompok B, C dan D masing-masing 58, 80 dan 128 detik.
- `short` mempertahankan eksperimen 35–45 detik meskipun ada rekomendasi lain. Pilih target dalam rentang ini jika perlu. Jangan gabungkan dengan slot. Ada delapan draf pendek khusus, satu per genre. Setelah digunakan, pemeringkatan bisa memilih cerita lain untuk menjaga variasi. Periksa kembali durasi, adegan dan akhir.
- `standard` memakai aturan Story V45. Pilihan genre, slot, target eksplisit dan naskah sendiri memakai jalur standar jika profil tidak dipilih. Naskah manual tetap utuh. Profil tersimpan pada episode. Buat nama baru untuk menggantinya.

Buka `story_report.html` dan `retention190.json` dalam folder episode sebelum dan sesudah penyelarasan. Untuk menandai kata pengungkapan pada beat buatan sendiri, tambahkan properti berikut di beat yang relevan. Nomor kata dimulai dari nol.

```json
{"payoff190": "w2"}
```

Tanpa penanda, waktu awal twist atau klimaks hanya perkiraan lokasi pengungkapan. Waktu tetap kosong sampai tersedia rekaman yang cocok. Periksa ulang kata yang terdengar sebelum detik kedua. Pendekkan kalimat yang terlalu panjang jika diizinkan. Ulangi rekaman dan penyelarasan setelah revisi. Jangan mempercepat suara melebihi batas mesin.

Tonton pembuka tanpa suara pada ukuran ponsel. Pastikan perubahan dan tokoh terlihat serta dapat dimengerti. Putar potongan akhir lalu awal dengan suara. Tinjau `final_qc.json` bagian `v190`. Kontras, gerak, proyeksi kepala dan beda antarframe hanya indikator. AI agent tetap harus meninjau makna adegan, kualitas sambungan dan dua judul di paket unggahan. Ikuti [prosedur inspeksi](../README-FINAL.md#pengawasan-produksi). Jangan mengunggah tanpa instruksi.

## Data pengamatan

Simpan CSV di luar repo. Ekspor sendiri metrik **sejak publikasi** pada umur 24 jam dan 7 hari. Satu file untuk setiap umur, satu baris per video. Mesin tidak mengakses akun atau menjadwalkan pengambilan data. Berikan nama kelompok `trial` yang sama untuk tiga episode 35–45 detik. Gunakan nama berbeda untuk eksperimen berikutnya. Biarkan `trial` kosong untuk pembanding. Isi `slot` hanya untuk eksperimen 12 episode V45.

```csv
video_id,clip,title,duration,views,engaged,stayed,swiped,avd,apv,genre,hook,ending,trial
```

`video_id` atau `clip` wajib. Pakai ID yang tetap. Kosongkan metrik yang tidak tersedia. Masukkan persentase dalam skala 0–100, dengan APV dan retensi boleh lebih tinggi. Gunakan detik atau jam digital untuk durasi dan AVD. Pemetaan opsional memakai `video_id,clip`. Untuk kurva satu video, ID boleh dihilangkan jika tabel hanya berisi satu video.

```csv
video_id,position_percent,retention
```

```sh
python make_video.py learn stats-24h.csv --window-days 1
python make_video.py learn stats-7d.csv --window-days 7 --retention curve-7d.csv
```

Gunakan tepat satu sumbu waktu. `seconds` berarti detik, `position_percent` atau `Video position (%)` berarti 0–100, dan `elapsedVideoTimeRatio` berarti 0–1. Dua jenis posisi ini memerlukan durasi. Contoh pada video 40 detik, posisi 25 atau rasio 0,25 berarti detik 10. `audienceWatchRatio` 1,48 berarti 148%. Penurunan dari 148% ke 105% tidak dihitung sebagai kehilangan penonton awal. Nilai asli disimpan.

Buka `bounce/clips/production_history/performance190.html` atau berkas JSON senama. Impor ulang mengganti observasi ID pada umur yang sama. Sertakan kembali semua kolom metadata. Kurva sebelumnya dipertahankan jika tidak diganti dan clip serta durasi tetap. `audience45.html` menampilkan impor terakhir. Laporan V45 memiliki aturan perbandingan lama. Hanya sinyal V190 dipakai pada draf baru. Jangan commit data channel.

## Cakupan dan pemeriksaan

| Versi | Perilaku |
|---|---|
| V161 | Membaca tabel analitik dan kurva CSV lokal, termasuk nama kolom Indonesia dan Inggris. |
| V162 | Mengubah posisi relatif menjadi detik dan menolak titik ganda atau di luar durasi. |
| V163 | Membedakan views, engaged views dan AVD dari Studio. |
| V164 | Memeriksa pasangan stayed dan swiped serta menandai stayed ≤60%. |
| V165 | Menyimpan titik di atas 100% sebagai kemungkinan tonton ulang. |
| V166 | Mencatat tiga lonjakan terbesar, penurunan dan risiko minimal 12 poin dalam ≤3 detik. |
| V167 | Menyimpan riwayat per video dan umur pengamatan. |
| V168 | Membandingkan views dengan median minimal tiga video pembanding pada umur sama. |
| V169 | Mengecualikan sampel di bawah 50 engaged views atau tanpa data tersebut dari pembelajaran. |
| V170 | Membandingkan kelompok berdasar median rata-rata stayed dan APV yang dibatasi 100 untuk skor. |
| V171 | Memilih durasi otomatis setelah mengecek pilihan pengguna dan data yang layak. |
| V172 | Mengutamakan 90–110 kata dan memangkas detail opsional pada draf uji. |
| V173 | Menampilkan perubahan tokoh sejak frame pertama pada delapan draf pendek khusus. |
| V174 | Melaporkan kata dua detik pertama dan waktu selesai kalimat pertama. |
| V175 | Mencatat aksi visual tiap beat untuk tinjauan tanpa suara. |
| V176 | Memeriksa penanda eskalasi konflik. |
| V177 | Merangkum perubahan emosi dari teks dan menandai variasi terbatas. |
| V178 | Membandingkan waktu pengungkapan dengan sasaran sebelum detik 30. |
| V179 | Menyandingkan kalimat penutup dengan pembuka. |
| V180 | Menandai kemiripan premis, konflik dan akhir dari riwayat. |
| V181 | Menyiapkan judul uji maksimum 40 karakter. |
| V182 | Membolehkan judul pendek tanpa akhiran merek. Narasi tetap diawali “In this town”. |
| V183 | Menyediakan judul utama dan cadangan. |
| V184 | Menghitung karakter, emoji dan posisi angka. Periksa apakah akibat atau angka muncul di depan. |
| V185 | Memeriksa keterbacaan Noir, bentuk awal, kontras dan gerak setengah detik pertama. |
| V186 | Menunjukkan beat yang perlu diperiksa, termasuk rentang tanpa aksi terencana. |
| V187 | Mengukur selisih gambar dan perbedaan level audio 200 ms di kedua sisi sambungan. |
| V188 | Menyimpan evaluasi 24 jam secara terpisah. |
| V189 | Mengukur hasil tujuh hari dan menghitung sasaran tiga episode per kelompok. |
| V190 | Membekukan rekomendasi untuk episode baru, mengutamakan kelompok tujuh hari yang layak. |

Sinyal otomatis memerlukan views positif, metrik stayed dan APV, sedikitnya dua kelompok dengan minimal tiga video layak per kelompok dan pemenang tunggal. Data tanpa umur tidak memengaruhi pilihan otomatis. Sasaran uji per video adalah stayed >60% dan APV >70%. Bandingkan pula apakah minimal dua dari tiga video melampaui 1.200 views setelah tujuh hari. Angka tetap tersebut adalah acuan eksperimen dari video berbagai umur. Periksa juga median umur yang sama. Hasil observasi tidak membuktikan sebab atau menjamin jangkauan.

Untuk regresi lokal jalankan `python tools/check_retention190.py` dan `python tools/check_story45.py`. Uji rilis juga memeriksa sambungan pada MP4 sungguhan.

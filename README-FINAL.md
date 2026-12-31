# Town Story — cast resmi

Setiap video baru memakai **Noir sebagai protagonis dan narator**. Cerita mengikuti keputusan
Noir dan akibatnya. Sembilan karakter lain hanya berperan sebagai pendukung. Daftar ini berlaku untuk peran cerita.
Figuran dan pengikut memakai registri [V111–V160](bounce/CITY160.md). Semua pakaian wajib berasal
dari katalog Roblox. Tabel berikut menunjukkan penampilan dasar. Periksa city160.json dan
kontinuitas pakaian, aksesori, cahaya dan gerakan penduduk pada setiap beat. Tidak semua karakter harus hadir di setiap episode.

| ID aset | Karakter dan ciri yang dipertahankan |
|---|---|
| `noir` | **Noir** — wajah netral Rebellious Face with Black Eyes, topi camo, kacamata, kaos grafis, celana ungu. |
| `polly` | **Polly** — sahabat baik yang menyukai Noir. Noir tidak peka. Sering “kebetulan” membawa bekal ekstra. Wajah netral Animated Pink Sweet Anime Princess Face, cap biru muda, rambut blonde, baju biru kucing Hachiware. |
| `rex` | **Rex** — rival nakal dan sombong, rambut merah spiky, jaket varsity merah hitam. |
| `finn` | **Finn** — sahabat setia yang penakut, rambut hitam berantakan, kacamata bulat, hoodie hijau. |
| `zoe` | **Zoe baru** — gadis terpintar, bob lavender dan blazer sekolah navy. Jangan gunakan Zoe lama. |
| `miss_hart` | **Miss Hart** — guru, sanggul cokelat, cardigan krem, rok hitam panjang. |
| `principal_cole` | **Principal Cole** — kepala sekolah tegas, rambut abu-abu botak sebagian dan setelan abu-abu. Kumis abu-abu wajib selalu dipertahankan. |
| `mom` | **Mom** — ibu Noir, rambut hitam panjang, gaun apron kotak biru. |
| `grandma_rose` | **Grandma Rose** — nenek bijak, sanggul putih, cardigan dan rok ungu. |
| `mayor_grant` | **Mayor Grant** — wali kota, rambut politisi abu-abu, setelan biru tua. |

**Pensiun untuk video baru** — Milo, Mia, Jax, Nora, Ben, Zoe lama dan seluruh cast bundel
di luar sepuluh identitas resmi. Konfigurasi lama dapat menyumbang komponen katalog terverifikasi kepada penduduk tanpa memulihkan peran lama. Contoh lama dan
gambar lineup bundel hanya untuk referensi arsip.

## Staging

## Pemeriksaan perangkat V46–V80

[AUTO V80](bounce/UNIVERSAL80.md) memeriksa perangkat dan menggambar frame uji kecil. Jalankan `python make_video.py produce episode_41` untuk memulai atau melanjutkan. Gunakan [Studio V81–V110](bounce/STUDIO110.md) untuk semua produksi baru. Biarkan `produce` memilih format saat membuat episode. Standar menggunakan preview 540×960 dan final 1080×1920 pada 24 fps. Pertahankan format terpilih saat melanjutkan. Tinjau `direction110.json`, `repairs110.json`, `review110.json` dan `review110-*.jpg` untuk setiap beat. QUICK pada renderer software memakai 1 sample, kualitas preview dan maksimal 2 jobs. Tinjau ruang disk, bukti `v55`, `checks.actual_samples` dan `qc_levels` di `production_audit.json`. Periksa juga hasil perbandingan referensi bila memakai `--adaptive`.

## Pemeriksaan gambar V191–V220

Gunakan [V220](bounce/VISUAL220.md) untuk produksi baru. Baca `visual220.json` setelah preview dan final. Bandingkan profil warna aktual, bahan, refleksi dan pencahayaan. Periksa kontak, tekstur pakaian dan siluet Noir saat bergerak. Tinjau setiap peringatan bagian `v220` di `final_qc.json` pada MP4 aktual.

## Bukti produksi V55.2

Ikuti [panduan validasi](bounce/VALIDATION55.md). Rekaman lama yang belum terverifikasi memerlukan `voice <clip> --redo`. Periksa `audio/voice55.json`. Semua interval kata harus terurut tanpa tumpang tindih. Preview wajib memiliki check terkini. Final dan post memerlukan `preview55.json`. Jalankan `python make_video.py audit <clip>` setelah ekspor. Periksa `production_audit.json` dan semua peringatan sebelum menyerahkan video.

## Pengawasan produksi

V9 membedakan seruan “Walking feet!” dari langkah nyata dan frasa “he held his hand up” dari kontak tangan. Periksa gerakan mengangkat tangan secara visual.

Semua agen wajib membaca [aturan produksi](AGENTS.md) dan [aturan cast](AGENT.md).
Periksa pembaruan GitHub dan laporkan commit serta versi mesin sebelum mulai bekerja.

1. Jalankan `python make_video.py check <clip>` setelah alignment. Final dan post mewajibkan `check55.json` terkini dengan nol masalah. Perbaiki setiap
   PRODUCTION dan tinjau V10 REVIEW (V9/V8/V7/V6 untuk versi lama). Pemeriksaan memakai faster-whisper small secara
   independen pada WAV PCM 16-bit asli. Model perlu tersedia lokal atau diunduh saat
   pertama dipakai. Minimal 80% kata cocok secara berurutan. Median galat absolut
   awal kata maksimal 0,20 detik dan maksimal 10% pasangan meleset lebih dari 0,5 detik.
   Perbedaan durasi maksimal 0,5 detik. Jika ada captions.json, timing itu juga diuji.
   Bukti audio hilang, transkrip berbeda atau model gagal menjadi masalah produksi.
2. Jalankan preview lengkap. Periksa `motion55` untuk kemungkinan kaki bergeser dan pose meloncat. Periksa awal, tengah, akhir dan puncak aksi pada render final. Trek audio hening menggagalkan QC. QC visual hemat token: pemeriksaan programatis dulu,
   lalu beat diperiksa lewat contact sheet kecil (beberapa beat per gambar,
   maks ±720px) sebelum assembly pada 144×256. Frame individual hanya untuk
   key beat, shot manual, dan beat yang ditandai peringatan atau tidak jelas di sheet. Tiga frame berturut-turut memicu masalah bila ≥72% piksel
   berjarak kurang dari 18 tingkat per kanal dari median, ≥72% memiliki saturasi
   di atas 130 dan hue dalam rentang 11 bin OpenCV, atau ≥92% area wajah target
   seragam. Target memakai pembicara, subjek shot atau wajah terbesar. Ini heuristik.
   Objek bertekstur dan adegan sengaja monokrom memerlukan penilaian manusia.
3. Baca ringkasan peringatan visual_review.json (ekstrak field yang perlu saja,
   jangan cetak seluruh file) dan periksa beat sesuai anggaran token AGENTS.md. Tulis
   `inspection.json` di folder clip dengan bentuk
   `{"source":"salin nilai source dari visual_review.json","beats":["catatan beat 0","catatan beat 1"]}`.
   Beri satu catatan konkret per beat secara berurutan. Mesin memeriksa kelengkapan
   catatan, bukan kebenaran penilaian. Perubahan plan, story.py, WAV, timing atau
   caption memerlukan preview dan pemeriksaan ulang. Final dan post memeriksa bukti ini.
4. Untuk pengecualian khusus, gunakan kode persis dari PRODUCTION di plan.json,
   misalnya `"waivers":{"b2.shots":"Insert jam diperlukan untuk memperlihatkan tenggat."}`.
   Indeks mulai nol. Alasan minimal 15 karakter setelah spasi luar dibuang dan wajib
   dilaporkan kepada pengguna. Waiver harus cocok persis dengan temuan PRODUCTION aktif;
   kode usang, alasan pendek dan format selain objek ditolak. Temuan terukur V9 tidak bisa di-waive.
   Contoh kode lain adalah `continuity`,
   `alignment`, `b2.camera`, `b2.life`. Jangan memakai pengecualian
   untuk menyembunyikan kesalahan. Cast, frame tidak lengkap, ekspresi terlindungi
   hilang, senyum Polly tertekan dan event suara otomatis tidak valid tetap memblokir.
5. Tinjau production_metrics dan isi paket upload. Persentase lengan dihitung pada
   sampel wajah terbaca saat salah satu lengan melebihi 30°. Empat komposisi serupa
   berturut-turut memicu peringatan. Puncak dan hold dilaporkan untuk event yang
   memiliki data pengukuran. Periksa sendiri aksi manual yang tidak memiliki data.
   Pemeriksaan bahasa memakai kosakata picture_check serta pola negasi, properti,
   jumlah, perjalanan dan ekspresi tertentu. Pemeriksaan ini tidak memahami semua
   parafrasa. Nama folder arsip asli dalam video_defaults dan production_check
   mempertahankan kompatibilitas. Jangan memakai ulang nama tersebut untuk video baru.

## Animasi

V12 menambahkan peringatan QC untuk clipping putih berkepanjangan di area kepala yang terlihat pada MP4 final. V13 mencatat integrated loudness dan true peak MP4 final di `final_qc.json`; hasil di luar target -14 LUFS ±1 atau di atas -1 dBFS memerlukan tinjauan, bukan normalisasi otomatis. V14 juga memperingatkan jika gerakan rata-rata pada tiga detik pertama terlalu rendah. Ini hanya sinyal visual, bukan penilaian makna hook; tinjau pembuka secara manual. Uji dengan `python tools/check_cinematic_v14.py`.

V11 wajib (`acting_version: 11`) mewarisi kamera V10 dan menambahkan jeda reaksi pendengar berbasis kepribadian, dengan gerak mikro kepala/badan yang halus di atas pelacakan tatapan V9. Aksi tertulis dan karakter yang terkunci/kontak tidak diubah. Uji dengan `python tools/check_acting_v11.py`.

Video baru otomatis memakai [V11 dan seluruh modul V16–V25](bounce/CINEMATIC.md)
dengan kamera `crush_jumps`. Versi sebelumnya tetap tersedia untuk arsip asli. Biarkan `shots` kosong agar kamera mengatur dialog dan aksi.
Gunakan `peak_at` untuk memilih kata puncak yang diucapkan. Lindungi ekspresi utama dengan
`story_cues` dan periksa beat sebelum final sesuai anggaran token AGENTS.md
(contact sheet berkelompok, bukan frame per beat).

V10 membandingkan posisi kamera untuk shot otomatis biasa. Periksa `v10` di
`visual_review.json`: `changed` menandai perbaikan, `remaining` berisi risiko yang masih
perlu dilihat. Periksa mata, tangan, objek dan arah layar. Uji dengan
`python tools/check_acting_v10.py`. Kamera manual, kontak dan aksi khusus tidak dirombak.

V10 REVIEW mewarisi pemeriksaan V9 yang mencatat apakah aksi, target, kontak, perjalanan dan bayangan terlihat serta
selesai pada waktunya. Pemeriksaan bake juga memberi peringatan jika beat terlalu pendek
untuk aksi penuh. Periksa `visual_review.json` termasuk temuan V6–V10 dan `regression_v7`.
Setelah ekspor final, periksa ringkasan `final_qc.json` dan nilai MP4 lewat
contact sheet kecil plus timestamp yang ditandai, untuk gambar, ekspresi,
kontak, properti serta overlay. QC membandingkan video jadi dengan bake bersih dan bisa
menandai area yang berubah. Periksa peringatannya secara visual sebelum menyerahkan.
Jalankan `python tools/check_acting_v9.py` untuk uji V9 yang terisolasi.

V7 memeriksa perpindahan pemeran saat pembuka, kemungkinan tangan atau poni menutupi
wajah, tempo kamera, gerak tubuh, perubahan gambar dan kontras terhadap `crush_jumps`.
Periksa sendiri frame pada waktu yang ditandai. Perbaiki pembuka yang gagal `b0.hook7`
sebelum final. Catat alasan spesifik dalam plan jika ada pengecualian. Uji dengan
`python tools/check_acting_v7.py`. Episode `im_fine` tetap memakai V6.

Video baru otomatis memakai [V11 dan seluruh modul V16–V25](bounce/CINEMATIC.md)
dengan gaya kamera `crush_jumps`. V7 mempertahankan senyum Polly saat bicara dan saat jeda,
mengikuti tinggi lawan bicara, memvariasikan gerak tubuh dan mengatur efek suara sesuai aksi.
Biarkan `shots` kosong agar kamera otomatis memilih kapan menyorot pembicara, lawan bicara
atau keduanya. Tulis koreografi melalui aksi di `do` agar modul cinematic tetap aktif.

Gunakan `peak_at` untuk menyelaraskan aksi dengan
kata tertentu, `story_cues` untuk ekspresi penting dan `approach`, `retreat` atau
`teleport` untuk perpindahan terhadap karakter lain. Sisakan ruang gerak di posisi awal.
Untuk `fly` dan `land`, `peak_at` menentukan waktu tiba di ketinggian tujuan. Gunakan
`flight_style: "slow"` untuk gerak lambat dan `lock_time: true` untuk mengunci waktu manual.
Tinjau peringatan `V10 REVIEW` dari `make_video.py check` dan bagian `v6`, `v7`, `v8`, `v9`, `v10`, `regression_v7` di `visual_review.json`
setelah preview. Periksa hasil akhir pada `final_qc.json` setelah MP4 selesai dibuat. Laporan QC akhir mencocokkan ukuran, jumlah frame, audio dan area penting dengan bake bersih. Pemeriksaan ini dapat menandai kemungkinan overlay atau frame beku. Nilai setiap peringatan `V10 REVIEW` sebelum diserahkan, membuka frame hanya
pada timestamp yang ditandai peringatan itu.
Episode terdahulu tetap memakai versi masing-masing.

Gunakan `"cast": {"hero": "noir", "friend": "polly"}` dan `"narrator": "noir"`.
Jika tidak dicantumkan, hero dan narator otomatis Noir. Jangan mengubah identitas lewat alias.
Hadirkan Noir di pembuka, penutup, dan setiap beat penting. Tandai klimaks dan titik balik
dengan `"key_beat": true`. Karakter pendukung boleh tampil sendiri di sela adegan.
Durasi adegan Noir minimal menyamai tiap pemeran pendukung. Pastikan naskah memakai sudut
pandang Noir karena pemeriksaan metadata tidak dapat menilai makna narasi.

Gunakan `python make_video.py cast` untuk daftar resmi dan `python make_video.py check <nama>`
sebelum produksi. Perbaiki pesan CAST atau DIRECTION sebelum ekspor.

## Naskah dan retensi V36–V45

Ikuti [panduan Story](bounce/STORY45.md) untuk semua produksi. Periksa `story_report.html`, hasil `v45`, waktu audio asli, risiko pengulangan, konflik, petunjuk dan akhir sebelum ekspor. Gunakan [V161–V190](bounce/RETENTION190.md) dan `retention_version` 190. Draf otomatis memulai uji 40 detik apabila belum ada data pembanding yang cukup untuk memilih durasi lain. Pertahankan pilihan genre, target dan slot. Tinjau `retention190.json` setelah penyelarasan. Putar MP4 pada ukuran ponsel tanpa suara dan periksa sambungan akhir ke awal dengan suara. Baca `final_qc.json` bagian `v190`. Pastikan aset dan aksi yang disebut benar-benar terlihat. Bandingkan data penonton pada umur tayang yang sama. Hasilnya membantu memilih eksperimen berikutnya dan tidak menjamin video viral.

## World Expansion V26–V35

Setiap produksi baru wajib menjalankan [World Expansion](bounce/WORLD.md) di atas V11 dan V16–V25. Biarkan versi otomatis. Tinjau lokasi hasil `auto`, cuaca, pakaian, status benda, kontak tangan, temuan pengulangan di `world_report.json` dan bagian `v35` di `visual_review.json`. Riwayat hanya memakai produksi lokal yang sudah dicatat atau diimpor. Impor folder lama sebelum preview pertama agar pilihan awal mempertimbangkan episode sebelumnya.

## Cinematic V16–V25

Gunakan [panduan modul dan QC](bounce/CINEMATIC.md) untuk setiap produksi. Semua modul aktif otomatis tanpa flag tambahan. Ikuti prosedur pemeriksaan lama dan tinjau juga `V25 REVIEW`, `studio.html`, serta bagian `v25` pada `visual_review.json`.

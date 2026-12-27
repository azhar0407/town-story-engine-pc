# Town Story Engine

![Versi V65](https://img.shields.io/badge/versi-V65-155E75)
![Status produksi aktif](https://img.shields.io/badge/status-produksi_aktif-166534)
![Blender 4.2+](https://img.shields.io/badge/Blender-4.2%2B-B45309)
![Format 1080 × 1920](https://img.shields.io/badge/format-1080%C3%971920-4338CA)

**Dari satu aturan aneh di kota Noir menjadi video animasi vertikal.** Mesin ini membantu penulis dan agen AI memilih cerita, menyusun adegan 3D, menyelaraskan gerak dengan narasi Inggris, lalu merender video di perangkat produksi menggunakan Blender EEVEE.

**Baru pertama kali?** Ikuti [instalasi](#instalasi) lalu [buat episode pertama](#episode-pertama). Jika memakai Codex atau Claude Code, buka folder repo di perangkat render dan salin [prompt produksi](#prompt-produksi). Untuk melanjutkan render yang terputus, lihat [pemulihan](#pemecahan-masalah).

| Mulai | Produksi | Pemeriksaan |
|---|---|---|
| [Fitur](#fitur) | [Cerita dan durasi](#cerita-dan-durasi) | [Kontrol kualitas](#kontrol-kualitas) |
| [Kebutuhan perangkat](#kebutuhan-perangkat) | [Pemeran dan animasi](#pemeran-dan-animasi) | [Analitik YouTube](#analitik-youtube) |
| [Instruksi agen AI](#instruksi-agen-ai) | [Lokasi dan properti](#lokasi-dan-properti) | [Referensi perintah](#referensi-perintah) |
| [Alur produksi](#alur-produksi) | [Render adaptif](#render-adaptif) | [Riwayat versi](#riwayat-versi) |

## Fitur

| Bagian | Fungsi utama | Bukti yang bisa dibuka |
|---|---|---|
| Story V36–V45 | Memeringkat 30 ide, menawarkan tiga pembuka, memeriksa tempo dan pengulangan | `story_report.html` |
| Acting V11 dan Cinematic V16–V25 | Mengatur reaksi, ekspresi, kamera, interaksi, tata cahaya dan suara | `studio.html`, `visual_review.json` |
| World V26–V35 | Memilih lokasi, menata dekorasi, menjaga kesinambungan benda dan memvariasikan cuaca | `world_report.json` |
| Render V46–V65 | Mengukur kinerja EEVEE, mengatur antrean, melanjutkan render dan membandingkan kualitas gambar | `estimate55.json`, `monitor55.json`, `final_qc.json` |

**Hasil akhir** tersimpan di `bounce/clips/episode_41/out.mp4`. Contoh di halaman ini memakai nama `episode_41`. Ganti dengan nama folder baru yang unik. Gunakan nama yang sama di seluruh perintah episode itu.

## Kebutuhan perangkat

| Komponen | Yang perlu disiapkan |
|---|---|
| PC atau laptop | Windows 10/11, macOS atau Linux. Sambungkan laptop ke listrik saat kalibrasi dan render. |
| VM, VPS atau server | EEVEE harus bisa menggambar frame di sesi tempat agen berjalan. Periksa GPU yang terlihat oleh Blender dan batas CPU serta memori VM. |
| Perangkat lunak | Git, Python 3.10 atau lebih baru (disarankan 3.12), Blender 4.2 atau lebih baru, FFmpeg dan FFprobe. GitHub CLI diperlukan untuk prosedur verifikasi dan publikasi agen. |
| RAM dan GPU | Periksa memori yang tersedia saat produksi. Data VRAM dan suhu bergantung pada driver serta sensor. Renderer software seperti llvmpipe bisa sangat lambat. |
| Penyimpanan | Sisakan ruang untuk aset, model suara, frame PNG, cache dan MP4. Estimasi awal mesin sekitar 5 MiB per frame. Video 65 detik pada 24 fps berarti sekitar 7,6 GiB untuk anggaran frame. |
| Internet | Diperlukan untuk mengunduh dependensi, model pengenal suara pada pemakaian pertama dan narasi Microsoft Edge TTS. Teks narasi dikirim ke layanan suara. |

## Instalasi

### Salinan baru

Pasang [Git](https://git-scm.com/downloads), [Python](https://www.python.org/downloads/), [Blender](https://www.blender.org/download/) dan [FFmpeg](https://ffmpeg.org/download.html). Buka terminal di folder tempat Anda menyimpan proyek.

```sh
git clone https://github.com/azhar0407/town-story-engine-pc.git
cd town-story-engine-pc
```

Jika sudah ada folder berisi produksi sebelumnya, buka folder itu dan pertahankan riwayat lokal. Jalankan `git status -sb` dan `git fetch origin main`. Jika sedang di `main`, tidak ada perubahan lokal dan cabang hanya tertinggal, jalankan `git pull --ff-only origin main`. Jika riwayat bercabang, tinjau perbedaannya dahulu.

### Lingkungan Python

Pilih salah satu sesuai sistem operasi. Aktifkan kembali lingkungan saat membuka terminal baru.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS atau Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
```

Jalankan langkah berikut dari folder yang berisi `make_video.py`.

```sh
python -m pip install -r requirements.txt psutil faster-whisper
python setup_check.py --fix
python setup_check.py
ffprobe -version
python make_video.py hardware
python make_video.py optimize
```

Perbaiki setiap temuan `[MISSING]`. Periksa identitas renderer, profil dan jumlah proses yang dipilih. Kalibrasi pertama mengukur frame 1080 × 1920 dan delapan kombinasi tahap serta samples. Sediakan waktu ekstra, terutama pada CPU. Jika Blender tidak terdeteksi, isi lokasi aplikasi melalui `BLENDER` atau `blender` di `settings.json`. Lihat [contoh pengaturan](settings.example.json). Pertahankan pengaturan lokal dan kredensial di luar Git.

## Episode pertama

**Sudah punya arsip?** Impor riwayat cerita dan dunia [sebelum membuat draf](#lokasi-dan-properti). Jika tersedia, masukkan juga [analitik](#analitik-youtube). Episode menyimpan acuan riwayat agar hasilnya konsisten selama produksi.

**1. Buat draf dan tinjau ceritanya.**

```sh
python make_video.py new episode_41 --generate --genre mystery
python make_video.py story episode_41
```

Buka `bounce/clips/episode_41/story_report.html`. Pilih pembuka yang paling mudah divisualisasikan. Periksa hubungan antara aturan kota, keputusan Noir dan akibatnya. Untuk memakai naskah sendiri, ganti perintah `new` di atas dengan `python make_video.py new episode_41 --script cerita.txt`.

**2. Selaraskan suara dan sutradarai adegannya.** Samakan kata di `script.txt` dengan teks setiap bagian di `plan.json`. Pastikan penyedia suara `edge` dan suara `en-US-AndrewNeural`.

```sh
python make_video.py voice episode_41
python make_video.py story episode_41
```

Rekaman baru menggunakan Andrew. Bila MP3 lama belum memiliki bukti yang cocok di `audio/voice55.json`, jalankan `python make_video.py voice episode_41 --redo`. Periksa penyelarasan kata dan jangan mengisi waktu yang hilang dengan perkiraan.

Generator menyediakan **kerangka adegan**. Penulis atau agen perlu melengkapi aksi, posisi, interaksi dan ekspresi di `plan.json` menggunakan waktu kata dari `timings.json`. Contohnya, jika Noir menyerahkan kunci kepada Polly, tampilkan kunci di tangan Noir, kontak saat serah terima dan kunci berpindah ke tangan Polly.

**3. Periksa biaya render dan gambar.**

```sh
python make_video.py estimate episode_41
python make_video.py check episode_41
```

Jika `check` gagal, baca temuan `PRODUCTION`, perbaiki masalah dan ulangi pemeriksaan. Preview, final dan post membutuhkan `check55.json` yang lulus dan sesuai dengan sumber terbaru. Kemudian jalankan `python make_video.py preview episode_41`. Tinjau semua adegan dan tulis [bukti inspeksi](#kontrol-kualitas). Preview juga menulis `out.mp4`, jadi keberadaan berkas itu saja belum menandakan video siap tayang.

**4. Ekspor setelah preview lulus.**

```sh
python make_video.py final episode_41
python make_video.py audit episode_41
```

Periksa video dan laporan QC akhir. Lengkapi `upload-packages/episode-41-upload-package.md` dengan dua judul, deskripsi, tag, komentar tersemat dan pengaturan platform. Proses render tidak mengunggah video.

## Instruksi agen AI

1. Baca [AGENTS.md](AGENTS.md), [AGENT.md](AGENT.md) dan [README-FINAL.md](README-FINAL.md). Gunakan [panduan teknis adegan](bounce/STORY_PIPELINE.md) dan panduan tiap modul di bawah.
2. Verifikasi `git remote -v`, `gh repo view azhar0407/town-story-engine-pc --json visibility,defaultBranchRef`, `git fetch origin main` dan `git rev-parse HEAD origin/main`. Laporkan commit dan versi aktif. Pertahankan pekerjaan lokal saat menyelaraskan versi.
3. Jalankan pemeriksaan perangkat dan optimasi di mesin render. Biarkan versi otomatis, gaya `expressive`, arahan `crush_jumps`, kamera otomatis, kesinambungan dan seluruh modul produksi tetap aktif.
4. Gunakan satu sesi per episode atau tahap besar. Baca hanya folder dan berkas yang diperlukan. Hindari pemindaian rekursif `bounce/` dan cache. Gunakan lembar kontak kecil untuk inspeksi.
5. Laporkan kegagalan, peringatan dan pengecualian secara terbuka. Jangan membuat catatan inspeksi tanpa melihat gambar. Pisahkan produksi video dari publikasi perubahan mesin.

## Prompt produksi

Salin teks berikut ke agen yang dapat mengakses terminal, berkas dan hasil render di komputer Anda. Ganti nama episode, tema dan genre sesuai kebutuhan.

```text
Produksi episode_41 dari awal hingga MP4 final dan paket upload.
Tema misteri tentang kunci yang hanya bisa membuka pintu milik orang
yang pernah ditolong Noir. Pilih durasi berdasarkan kekuatan cerita.

Baca README.md, AGENTS.md, AGENT.md, README-FINAL.md dan panduan modul.
Verifikasi GitHub, commit dan versi mesin terbaru tanpa menimpa pekerjaan
lokal. Periksa hardware dan jalankan optimize pada mesin render.
Gunakan seluruh modul produksi terbaru dan riwayat episode yang tersedia.
Periksa kalibrasi V65, pilihan samples tiap beat serta target waktu jika ada.

Tinjau 30 kandidat ide dan bandingkan tiga pembuka. Jika tema saya
belum terwakili, tulis naskah orisinal sesuai tema dan periksa dengan
perintah story. Jangan memaksakan kandidat yang melenceng dari tema.
Tulis narasi Inggris orang pertama dari Noir, mulai dengan “In this town”.
Gunakan hanya pemeran resmi dan suara Edge en-US-AndrewNeural.
Jika saya memberikan naskah, pertahankan kata-katanya tanpa perubahan
kecuali saya meminta revisi.

Cek story_report sebelum dan sesudah voice. Lengkapi plan.json dengan
lokasi, properti, gerak, dialog dan reaksi yang terlihat. Gunakan waktu
kata asli. Tampilkan aksi sejak frame pertama dan Noir pada titik balik.
Periksa durasi, ruang disk, estimasi waktu dan risiko pengulangan.

Jalankan check, perbaiki temuan, lalu buat preview lengkap. Tinjau laporan
dunia, kamera, render dan lembar kontak. Periksa setiap beat dan tulis
inspection.json berdasarkan pengamatan nyata. Ulangi setelah revisi.

Setelah lulus, render final 1080x1920 dengan minimal 6 samples dan jumlah
proses hasil pengukuran. Pantau render dan pulihkan bila terputus.
Jalankan audit setelah final. Baca production_audit.json dan final_qc.json.
Periksa video akhir, suara dan caption. Lengkapi paket
upload berbahasa Inggris dengan judul berakhiran “in This Town”.

Laporkan lokasi MP4 dan paket upload, durasi aktual, profil perangkat,
hasil QC dan temuan tersisa. Jangan publikasikan video atau mengirim
berkas produksi ke GitHub. Jika terblokir, jelaskan tahap dan penyebabnya.
```

## Cerita dan durasi

[Story V36–V45](bounce/STORY45.md) menilai kebaruan, konflik, emosi, pembukaan, visual dan kecocokan panjang. Katalog berisi 36 cerita utama dan 29 variasi. Skor editorial membantu memilih draf dan tidak menjamin jumlah penonton.

| Genre CLI | Detik | Genre CLI | Detik |
|---|---:|---|---:|
| `auto` | 55–75 | `comedy` | 30–45 |
| `weird` | 35–50 | `romance` | 45–65 |
| `mystery` | 55–85 | `horror` | 50–75 |
| `betrayal` | 60–90 | `drama` | 75–110 |
| `adventure` | 100–150 | | |

Target awal `auto` adalah **65 detik**. Periksa pembuka, aturan, masalah pertama, akibat, eskalasi, harapan palsu, kejutan, klimaks dan akhir. Dengarkan tiga detik pertama. Jika durasi meleset, sesuaikan naskah yang boleh diedit dan rekam ulang dengan `voice episode_41 --redo`. Mesin membatasi percepatan suara baru hingga 1,06×.

## Pemeran dan animasi

**Noir adalah protagonis dan narator.** Sembilan pemeran pendukung resmi adalah Polly, Rex, Finn, Zoe, Miss Hart, Principal Cole, Mom, Grandma Rose dan Mayor Grant. Aturan ini juga berlaku untuk figuran. Lihat [identitas dan tampilan pemeran](README-FINAL.md) serta [aturan cast](AGENT.md).

- Tetapkan `cast.hero` dan `narrator` ke `noir`. Tandai pembuka, titik balik dan penutup dengan `key_beat: true`. Pastikan Noir terlihat dan waktu tampilnya setidaknya sama dengan tiap pemeran pendukung.
- Tandai pembicara saat dialog ambigu. Lindungi ekspresi penting dengan `story_cues`. Periksa arah pandangan, kontak tangan, pendaratan dan respons pendengar.
- Biarkan kamera otomatis bekerja. Periksa mata, rambut, wajah yang terpotong dan benda yang menutupi aksi. Ikuti [panduan Cinematic V16–V25](bounce/CINEMATIC.md) untuk contoh pengaturan.

## Lokasi dan properti

[World V26–V35](bounce/WORLD.md) menyediakan 80 lokasi dan 605 entri properti, termasuk variasi bentuk dalam keluarga yang sama. Gunakan `set: auto` untuk pemilihan otomatis. Tentukan lokasi, benda dan pemilik aksi secara eksplisit jika cerita memerlukannya. Periksa [katalog dunia](bounce/core/world_catalog.py) dan laporan `world_report.json`.

Untuk memanfaatkan episode lama, jalankan impor gabungan dari yang terlama ke terbaru. Ganti contoh dengan folder episode selesai yang memiliki `plan.json`. Sertakan `timings.json` yang sesuai bila tersedia.

```sh
python make_video.py import-stories --folders bounce/clips/episode_01 bounce/clips/episode_02
```

Arsip tetap memakai konfigurasi aslinya. Gunakan nama baru untuk episode berikutnya. Riwayat di `bounce/clips/production_history/` tersimpan lokal dan ikut diperbarui setelah ekspor final penuh yang lolos QC.

## Render adaptif

[V55.2](bounce/VALIDATION55.md) berlaku otomatis pada produksi baru. Versi bawaan adalah `render_version` 65 dan Acting V11. Rencana produksi dengan nilai 55 otomatis memakai 65 saat dibaca. Jalankan ulang `check`, preview dan inspeksi setelah memperbarui mesin. Segmen lama tanpa bukti integritas perlu digambar ulang.

[Render V46–V65](bounce/RENDER55.md) memilih ECO, BALANCED, PERFORMANCE, ULTRA atau CLOUD dari kemampuan perangkat dan pengujian EEVEE. Kalibrasi diulang ketika konfigurasi penting berubah. Perintah `benchmark` memaksa pengukuran penuh. Gunakan `optimize` untuk pemeriksaan rutin.

| Tahap | Pengaturan |
|---|---|
| Preview | 540 × 960, pilihan otomatis 1, 2, 4 atau 8 samples per beat |
| Final | 1080 × 1920, pilihan otomatis 6, 8, 12 atau 16 samples per beat, minimal 6 |
| Antrean | Proses paralel mengikuti pengukuran dan tekanan memori. `--jobs` membatasi jumlahnya. |
| Validasi | Frame awal, tengah, akhir dan puncak aksi V9 setiap segmen final baru dibandingkan dengan referensi minimal 12 samples. Perbedaan besar memicu render ulang segmen. |

[V56–V65](bounce/RENDER55.md#kalibrasi-v56v65) memilih kandidat tercepat yang memenuhi ambang kualitas tiap tingkat kompleksitas. Lihat hasil pengukuran di `bounce/clips/production_history/samples65.json` dan pilihan tiap beat di `estimate55.json` dalam folder episode. Pada CPU, mesin membandingkan gambar uji berukuran kecil. Perbandingan referensi V54 tetap berjalan pada resolusi final.

Target waktu bersifat opsional. Contoh berikut menargetkan satu jam untuk antrean render final. Jalankan final hanya setelah check, preview dan inspeksi lulus.

```sh
python make_video.py estimate episode_41 --budget-seconds 3600
python make_video.py final episode_41 --budget-seconds 3600
```

Jika `over_budget` bernilai benar, target terlalu singkat menurut estimasi. Mesin mempertahankan ambang kualitas. Waktu sebenarnya dapat melebihi target. Tanpa target, mesin memilih estimasi tercepat yang lolos. `--samples` menetapkan batas bawah.

Pantau dari terminal kedua dengan `python make_video.py monitor episode_41 --watch`. Estimasi bisa berubah mengikuti kompleksitas adegan, suhu dan ketersediaan memori. Gunakan riwayat pada perangkat yang sama untuk mengevaluasi waktu render.

## Alur produksi

```mermaid
flowchart TD
    A[Verifikasi repo dan perangkat] --> B[Impor riwayat jika tersedia]
    B --> C[Pilih cerita dan tinjau naskah]
    C --> D[Rekam suara dan selaraskan kata]
    D --> E[Atur aksi, lokasi dan properti]
    E --> F[Estimasi dan check]
    F --> G{Temuan terselesaikan?}
    G -->|Belum| E
    G -->|Ya| H[Preview dan inspeksi setiap beat]
    H --> I{Gambar dan suara sesuai?}
    I -->|Revisi naskah| C
    I -->|Revisi adegan| E
    I -->|Ya| J[Render final dan periksa MP4]
    J --> K{QC akhir lulus?}
    K -->|Belum| E
    K -->|Ya| L[Paket upload dan evaluasi sesudah tayang]
```

## Referensi perintah

Awali setiap baris tabel berikut dengan `python make_video.py`. Gunakan `python make_video.py --help` untuk melihat seluruh opsi CLI. Pilih satu cara membuat draf untuk setiap nama baru.

| Perintah | Kegunaan |
|---|---|
| `audit episode_41` | Memeriksa bukti preview, laporan QC, sumber terkini, resolusi dan hash MP4 final |
| `hardware` | Memeriksa sistem dan renderer EEVEE aktual |
| `benchmark` | Mengukur ulang kemampuan render dan kualitas pada delapan kombinasi |
| `optimize` | Memvalidasi kalibrasi, memilih profil dan menghitung samples dasar V65 |
| `estimate episode_41` | Menghitung estimasi dan samples per beat setelah penyelarasan suara |
| `monitor episode_41 --watch` | Menampilkan perkembangan langsung. Hapus `--watch` untuk satu laporan |
| `resume episode_41` | Melanjutkan preview atau final dengan batas pekerjaan tersimpan. Tambahkan `--if-interrupted` untuk mengabaikan render yang sudah selesai |
| `performance` | Membaca riwayat performa lokal |
| `new episode_41 --generate` | Membuat draf. Pilih `--genre mystery`, `--target 70` atau `--slot 1` sesuai kebutuhan |
| `new episode_42 --script cerita.txt` | Memakai berkas naskah. Alternatifnya gunakan `--text "In this town..."` atau tanpa opsi untuk folder kosong |
| `story episode_41` | Memeriksa naskah dari rencana dan membuat laporan HTML serta JSON |
| `import-stories --folders bounce/clips/episode_01` | Mengimpor cerita dan lokasi yang dapat dipastikan dari arsip |
| `experiment` | Menyiapkan rencana eksperimen 12 episode |
| `learn analytics.csv --window-days 7` | Memperbarui analitik lokal |
| `cast` | Menampilkan daftar pemeran resmi |
| `voice episode_41` | Membuat narasi dan waktu kata. Gunakan `--redo` setelah revisi |
| `check episode_41` | Memeriksa setiap beat dan menyimpan `check55.json`. Kode keluar 1 menandakan masalah |
| `preview episode_41` | Membuat preview dan lembar kontak |
| `final episode_41` | Mengekspor MP4 setelah inspeksi |
| `post episode_41` | Merakit ulang dari segmen final valid untuk perubahan komposisi, caption atau audio |
| `demo` | Menjalankan contoh bawaan. `--final` memilih kualitas penuh untuk demo |
| `dub` | Perintah lama yang dapat menimpa naskah. Hindari pada produksi baru yang wajib memakai narasi Inggris |

Opsi tambahan meliputi `--samples`, `--jobs`, `--dof` untuk preview dan final, `--music-mood` dengan pilihan `playful`, `tense` atau `triumphant`, serta `--no-caption-highlight`. Gunakan `--force` hanya untuk menggambar ulang semua segmen. `--cinematic` dipertahankan untuk kompatibilitas. Semua modul sinematik sudah wajib.

## Kontrol kualitas

Baca [panduan validasi V55.2](bounce/VALIDATION55.md). Mesin memeriksa seluruh frame sebelum pengodean dan membaca ulang hasil MP4. Laporan tahap terakhir ada di `production_audit.json`. Final dan post memerlukan `preview55.json` yang cocok dengan sumber serta inspeksi manual.

Ikuti [prosedur inspeksi resmi](README-FINAL.md#pengawasan-produksi). Satu *beat* adalah bagian pendek cerita dengan aksi atau respons yang bisa diperiksa.

- [ ] Narasi cocok dengan teks. Pemeriksaan independen mencocokkan minimal 80% kata berurutan, median galat awal kata maksimal 0,20 detik dan selisih durasi maksimal 0,5 detik. Maksimal 10% pasangan kata boleh meleset lebih dari 0,5 detik.
- [ ] Aksi terlihat sejak detik pertama. Periksa objek, jumlah, pemilik aksi, arah tangan, ekspresi dan ketepatan waktu. Tindakan yang disangkal narasi tidak diperagakan.
- [ ] Baca temuan `PRODUCTION`, `V10 REVIEW`, `regression_v7` dan bagian `v25`, `v35`, `v45`, `v55` di `visual_review.json`. Periksa juga temuan versi sebelumnya dan pengecualian aktif.
- [ ] Tinjau setiap beat pada lembar kontak kecil, lalu buka frame penting, ambigu atau ditandai. Tulis `inspection.json` dengan `source` yang cocok dengan laporan dan satu catatan konkret berurutan per beat.
- [ ] Sesudah perubahan rencana, kode episode, audio, timing atau caption, buat ulang preview dan inspeksi. Jangan memakai pengecualian untuk menutupi kegagalan.
- [ ] Periksa `final_qc.json` dan MP4 hasil ekspor. Dengarkan suara, periksa jumlah frame, resolusi, sinkronisasi, kedipan, wajah dan teks. Laporkan peringatan yang belum selesai sebelum penyerahan.

## Analitik YouTube

Gunakan CSV UTF-8 dengan periode pengamatan yang sama sejak setiap video dipublikasikan. Contohnya, gunakan tujuh hari pertama untuk setiap episode. Masukkan satu baris per video. Biarkan nilai yang tidak diketahui tetap kosong.

```csv
video_id,duration,views,stayed,swiped,avd,apv,likes,comments,shares,subscribers,genre,hook,ending,slot
```

`stayed` adalah persentase penonton yang memilih menonton. `avd` adalah rata-rata durasi tonton dan `apv` persentase rata-rata ditonton. Isi `slot` hanya untuk eksperimen. Pemetaan dan kurva retensi bersifat opsional.

```sh
python make_video.py learn analytics.csv --window-days 7 --mapping mapping.csv --retention retention.csv
```

Gunakan kolom `video_id,clip` untuk pemetaan dan `video_id,seconds,retention` untuk kurva. Impor mengganti laporan sebelumnya. Sertakan semua video pembanding. Buka `bounce/clips/production_history/audience45.html` untuk melihat median kelompok dan penurunan retensi.

Untuk eksperimen durasi, jalankan `python make_video.py experiment` lalu baca `experiment45.json` di folder riwayat. Buat 12 episode unik dengan `--generate --slot 1` hingga `--slot 12`. Kelompok durasi mencakup 35–45, 50–65, 70–90 dan 110–145 detik. Periksa [syarat rekomendasi dan interpretasi data](bounce/STORY45.md).

Hanya video dengan `views` positif yang berkontribusi pada rekomendasi. Impor ulang CSV lama untuk memperbarui analitik. Laporan membedakan slot yang terisi, slot dengan genre dan durasi sesuai, serta slot dengan pasangan data `stayed` dan `apv`. Eksperimen lengkap membutuhkan seluruh 12 slot tervalidasi dan jendela pengamatan yang sama. Skor seri tidak menghasilkan rekomendasi kelompok.

## Pemecahan masalah

| Gejala | Langkah berikutnya |
|---|---|
| Python tidak menemukan modul | Aktifkan lingkungan virtual, ulangi instalasi dependensi dan jalankan `python setup_check.py`. |
| Blender gagal menjalankan EEVEE | Periksa driver, sesi grafis dan akses GPU. Uji kembali dengan `hardware`. CUDA saja tidak memastikan EEVEE bekerja. |
| Render sangat lambat | Periksa apakah renderer memakai llvmpipe, lihat beban RAM dan GPU serta batas `render_jobs`. Kalibrasi ulang setelah perubahan perangkat. |
| Suara gagal atau tidak sesuai | Periksa koneksi, penyedia dan suara aktual. Pastikan Andrew digunakan sebelum melanjutkan. Cocokkan kata naskah dengan rencana, lalu gunakan `voice episode_41 --redo`. |
| Pemeriksaan audio gagal | Periksa WAV, model Whisper `small`, `faster-whisper` dan `timings.json`. Periksa apakah pengunduhan model pertama berhasil. |
| Disk penuh atau Blender berhenti | Pastikan proses lama berhenti. Sediakan ruang, lalu jalankan `python make_video.py resume episode_41`. Hindari dua render bersamaan pada folder yang sama. |
| Final menolak bukti inspeksi | Tinjau log, buat ulang preview lengkap, periksa semua beat dan tulis ulang catatan berdasarkan gambar terbaru. |
| Cerita atau lokasi berulang | Periksa riwayat cerita dan lokasi sebelum membuat episode baru. Draf yang sudah diproses menyimpan acuan riwayatnya sendiri. |

## Riwayat versi

| Versi | Perubahan yang diwarisi produksi saat ini |
|---|---|
| V1–V3 | Dasar animasi, variasi kamera, respons pendengar, gerak mata dan perlindungan ekspresi |
| V4–V6 | Riwayat emosi, gestur, ekspresi saat bicara dan tinjauan visual |
| V7–V9 | Pemeriksaan ritme, arah tangan, kepemilikan aksi, kontak dan kesinambungan gerak |
| V10–V11 | Perbaikan kamera, visibilitas mata dan waktu respons khas tiap pemeran |
| V12–V15 | Pemeriksaan sorotan wajah, loudness, gerak pembuka dan cache segmen |
| [V16–V25](https://github.com/azhar0407/town-story-engine-pc/commit/cf1f6db) | Gerak halus, wajah, tubuh, kamera, pencahayaan, figuran, interaksi, audio, arahan cerita dan QC |
| [V26–V35](https://github.com/azhar0407/town-story-engine-pc/commit/386a74c) | Lokasi, properti, tata ruang, status benda, cuaca, kostum, aktivitas latar, fisika, pemilihan otomatis dan riwayat |
| [V36–V45](https://github.com/azhar0407/town-story-engine-pc/commit/6240239) | Ide, pembuka, durasi, struktur, emosi, kejutan, pengulangan, revisi, akhir dan analitik |
| [V46–V55](https://github.com/azhar0407/town-story-engine-pc/commit/01f6074) | Deteksi perangkat, benchmark, profil, antrean, estimasi, optimasi, cache, pemulihan, validasi dan riwayat render |
| [V55.1](bounce/STABILIZATION55.md) | Pemeriksaan lintas tahap, impor arsip gabungan, variasi furnitur, pemulihan per frame dan QC audio MP4 |
| [V55.2](bounce/VALIDATION55.md) | Bukti narasi Andrew, waktu kata, QC frame, kelayakan data penonton dan pengujian otomatis sebelum rilis |
| [V56–V65](bounce/RENDER55.md#kalibrasi-v56v65) | Kalibrasi samples, skor visual, optimasi CPU dan GPU terintegrasi, pilihan per beat, anggaran waktu serta pembelajaran dari riwayat |

### Pemeliharaan dan publikasi

Setiap peningkatan mesin wajib memperbarui README, panduan terkait dan pengujian sesuai [aturan rilis](AGENTS.md#finish-every-engine-upgrade). Periksa perubahan pada versi, perintah, konfigurasi, keluaran dan kompatibilitas arsip. Jalankan pemeriksaan berikut dari folder proyek.

```sh
python -m pip install espeakng-loader
python tools/release_tests.py
```

Dependensi suara lokal di atas hanya dipakai untuk tes. Skrip publikasi menjalankan tes otomatis sebelum commit, termasuk Blender dan FFmpeg. Untuk rilis mesin, tinjau diff lalu gunakan [skrip publikasi](tools/finish_upgrade.py) dengan `--public` selama GitHub menampilkan repo publik. Skrip memeriksa cabang `main`, commit dan dokumen di GitHub. Jangan sertakan kredensial, pengaturan perangkat, basis data, CSV pribadi, cache atau video. Produksi satu episode tidak memicu push.

## Lisensi dan aset

Kode dan dokumentasi berlisensi [MIT](LICENSE). Aset pihak ketiga mengikuti ketentuannya masing-masing. Item avatar dan model Roblox milik Roblox serta kreatornya. Ikuti ketentuan Roblox. Proyek ini tidak berafiliasi dengan Roblox.

Efek suara berasal dari Kenney (CC0) dan BigSoundBank yang melarang penjualan ulang berkas mentah. Lihat [lisensi efek suara](assets/sfx/LICENSES.md). Tekstur permukaan berasal dari ambientCG (CC0). Font Fredoka dan Montserrat menggunakan SIL Open Font License.

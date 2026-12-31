# Town Story Engine

![Versi V220](https://img.shields.io/badge/versi-V220-155E75)
![Status produksi aktif](https://img.shields.io/badge/status-produksi_aktif-166534)
![Blender 4.2+](https://img.shields.io/badge/Blender-4.2%2B-B45309)
![Format standar 1080 × 1920](https://img.shields.io/badge/format-1080%C3%971920-4338CA)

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
| [Katalog dan penduduk V111–V160](bounce/CITY160.md) | Memeriksa pakaian Roblox, memilih penduduk dan menata lingkungan | `city160.json`, `visual_review.json` |
| [Material dan cahaya V191–V220](bounce/VISUAL220.md) | Menyesuaikan shader, pencahayaan, warna dan pemeriksaan gambar dengan perangkat | `visual220.json`, `final_qc.json` bagian `v220` |
| [Shorts dan retensi V161–V190](bounce/RETENTION190.md) | Memilih durasi, menguji pembuka dan judul, memeriksa loop serta membandingkan umur tayang | `retention190.json`, `performance190.html`, `final_qc.json` |
| Story V36–V45 | Memeringkat 30 ide, menawarkan tiga pembuka, memeriksa tempo dan pengulangan | `story_report.html` |
| Acting V11 dan Cinematic V16–V25 | Mengatur reaksi, ekspresi, kamera, interaksi, tata cahaya dan suara | `studio.html`, `visual_review.json` |
| World V26–V35 | Memilih lokasi, menata dekorasi, menjaga kesinambungan benda dan memvariasikan cuaca | `world_report.json` |
| [Studio V81–V110](bounce/STUDIO110.md) | Mengikuti perubahan benda dan tokoh, mengarahkan kamera, membandingkan adegan dan menandai momen untuk inspeksi | `direction110.json`, `repairs110.json`, `review110.json` |
| [Render V46–V80](bounce/UNIVERSAL80.md) | Memilih profil perangkat, mengatur antrean, memulihkan frame dan memeriksa MP4 | `estimate55.json`, `monitor55.json`, `final_qc.json` |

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

Koleksi bawaan dapat dipakai luring. Impor pakaian R6 baru memerlukan Roblox di Windows dan akses resmi untuk aset yang belum tersimpan. Lihat [impor berizin](bounce/CITY160.md#menambahkan-aset-berizin).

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
```

V220 memakai node bawaan Blender dan NumPy bawaan Blender. AgX aktif secara default. Tampilan ACES asli membutuhkan konfigurasi OpenColorIO yang menyediakan tampilan tersebut. [Panduan warna dan profil ringan](bounce/VISUAL220.md) menjelaskan opsi serta jalur cadangannya.

Perbaiki setiap temuan `[MISSING]`. AUTO menguji renderer aktif dengan satu frame kecil per percobaan. Di Linux tanpa GPU, siapkan Mesa dengan llvmpipe dan bila diperlukan Xvfb serta xauth. Jika Blender tidak terdeteksi, isi lokasi aplikasi melalui `BLENDER` atau `blender` di `settings.json`. Lihat [contoh pengaturan](settings.example.json). Pertahankan pengaturan lokal dan kredensial di luar Git.

## Episode pertama

**Sudah punya arsip?** Impor riwayat cerita dan dunia [sebelum membuat draf](#lokasi-dan-properti). Jika tersedia, masukkan juga [analitik](#analitik-youtube). Episode menyimpan acuan riwayat agar hasilnya konsisten selama produksi.

**Jalur singkat dengan V220, retensi V190, katalog V160, Studio V110 dan AUTO V80**. Pilih nama baru untuk episode baru.

```sh
python make_video.py produce episode_41
```

[V220](bounce/VISUAL220.md) berjalan otomatis. Buka `bounce/clips/episode_41/visual220.json` setelah preview dan final untuk melihat profil efek serta hasil per adegan.

Untuk draf baru otomatis, [V190](bounce/RETENTION190.md) memulai uji 40 detik kecuali bila data sebanding mendukung durasi lain. Gunakan `--profile short` untuk menetapkan uji atau `--profile standard` untuk jalur genre.

Mesin membuat draf jika diperlukan, memeriksa suara dan menjalankan tahap yang belum selesai. Jika ada masalah naskah atau staging, perbaiki temuan lalu ulangi perintah. Setelah preview, [periksa setiap beat](README-FINAL.md#pengawasan-produksi) dan isi `inspection.json`. Ulangi perintah yang sama untuk final dan audit. Periksa `bounce/clips/episode_41/out.mp4` serta `upload-packages/episode-41-upload-package.md` sebelum mengunggah sendiri. Status terakhir ada di `production80.json` dalam folder episode.

Untuk menggunakan naskah sendiri dari awal, tambahkan `--script cerita.txt`. Ikuti langkah terpisah di bawah jika ingin menyunting draf sebelum membuat suara.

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
3. Gunakan AUTO tanpa kalibrasi berat. Biarkan versi otomatis, gaya `expressive`, arahan `crush_jumps`, kamera otomatis, kesinambungan dan seluruh modul produksi tetap aktif.
4. Gunakan satu sesi per episode atau tahap besar. Baca hanya folder dan berkas yang diperlukan. Hindari pemindaian rekursif `bounce/` dan cache. Gunakan lembar kontak kecil untuk inspeksi.
5. Laporkan kegagalan, peringatan dan pengecualian secara terbuka. Jangan membuat catatan inspeksi tanpa melihat gambar. Pisahkan produksi video dari publikasi perubahan mesin.

## Prompt produksi

Salin teks berikut ke agen yang dapat mengakses terminal, berkas dan hasil render di komputer Anda. Ganti nama episode, tema dan genre sesuai kebutuhan.

```text
Produksi episode_41 dari awal hingga MP4 final dan paket upload.
Tema misteri tentang kunci yang hanya bisa membuka pintu milik orang
yang pernah ditolong Noir. Gunakan profil short dengan sasaran 40 detik dan 90–110 kata.
Perlihatkan aturan di frame pertama dan ucapkan dalam dua detik.
Tinjau pengungkapan sebelum detik 30 dan sambungan akhir ke awal.

Baca README.md, AGENTS.md, AGENT.md, README-FINAL.md dan panduan modul.
Verifikasi GitHub, commit dan versi mesin terbaru tanpa menimpa pekerjaan
lokal. Gunakan AUTO sesuai perangkat aktif. Catat renderer, samples dan jobs.
Gunakan riwayat episode yang tersedia.

Tinjau 30 kandidat ide dan bandingkan tiga pembuka. Jika tema saya
belum terwakili, tulis naskah orisinal sesuai tema dan periksa dengan
perintah story. Jangan memaksakan kandidat yang melenceng dari tema.
Tulis narasi Inggris orang pertama dari Noir, mulai dengan “In this town”.
Gunakan pemeran resmi untuk peran cerita dan suara Edge en-US-AndrewNeural.
Pilih NPC dari registri V160. Semua pakaian wajib dari katalog Roblox.
Cek city160.json, pencahayaan, aksesori, kontak kaki dan penghalang kamera.
Jika saya memberikan naskah, pertahankan kata-katanya tanpa perubahan
kecuali saya meminta revisi.

Cek story_report sebelum dan sesudah voice. Lengkapi plan.json dengan
lokasi, properti, gerak, dialog dan reaksi yang terlihat. Gunakan waktu
kata asli. Tampilkan aksi sejak frame pertama dan Noir pada titik balik.
Periksa durasi, ruang disk, estimasi waktu dan risiko pengulangan.

Jalankan check, perbaiki temuan, lalu buat preview lengkap. Tinjau laporan
dunia, kamera, render dan lembar kontak. Periksa setiap beat dan tulis
inspection.json berdasarkan pengamatan nyata. Ulangi setelah revisi.

Baca direction110.json, repairs110.json dan review110.json. Cocokkan
setiap aksi dengan gambar sebelum, saat dan sesudahnya di review110-*.jpg.
Setelah lulus, render final dengan profil AUTO dan format episode yang
tersimpan. Pada renderer software gunakan 1080×1920 pada 24 fps.
Pantau render dan pulihkan bila terputus.
Periksa visual220.json tiap tahap, lalu tinjau wajah, pencahayaan dan kedipan pada final_qc.json bagian v220.
Jalankan audit setelah final. Baca production_audit.json dan final_qc.json.
Periksa video akhir, suara dan caption. Lengkapi paket
upload berbahasa Inggris. Siapkan dua judul maksimal 40 karakter,
masing-masing dengan satu emoji. Dahulukan akibat atau angka.

Laporkan lokasi MP4 dan paket upload, durasi aktual, profil perangkat,
hasil QC dan temuan tersisa. Jangan publikasikan video atau mengirim
berkas produksi ke GitHub. Jika terblokir, jelaskan tahap dan penyebabnya.
```

## Cerita dan durasi

[Story V36–V45](bounce/STORY45.md) menilai kebaruan, konflik, emosi, pembukaan, visual dan kecocokan panjang. Katalog berisi 36 cerita utama, 29 variasi dan delapan draf khusus uji Shorts. Skor editorial membantu memilih draf dan tidak menjamin jumlah penonton.

Untuk profil `short`, periksa 90–110 kata dan rekaman 35–45 detik. Tabel berikut berlaku untuk jalur standar.

| Genre CLI | Detik Untuk profil `short`, periksa 90–110 kata dan rekaman 35–45 detik. Tabel berikut berlaku untuk jalur standar.

| Genre CLI | Detik |
|---|---:|---|---:|
| `auto` | 55–75 | `comedy` | 30–45 |
| `weird` | 35–50 | `romance` | 45–65 |
| `mystery` | 55–85 | `horror` | 50–75 |
| `betrayal` | 60–90 | `drama` | 75–110 |
| `adventure` | 100–150 | | |

Pada `--profile standard`, genre `auto` dimulai dari **65 detik**. Untuk draf otomatis dengan cukup materi dan perubahan cerita, V83 dapat memilih 90–125 detik. Gunakan `--target 65` untuk menetapkan sasaran awal. Periksa pembuka, aturan, masalah pertama, akibat, eskalasi, harapan palsu, kejutan, klimaks dan akhir. Dengarkan tiga detik pertama. Jika durasi meleset, sesuaikan naskah yang boleh diedit dan rekam ulang dengan `voice episode_41 --redo`. Mesin membatasi percepatan suara baru hingga 1,06×.

## Pemeran dan animasi

**Noir adalah protagonis dan narator.** Sembilan pemeran pendukung resmi adalah Polly, Rex, Finn, Zoe, Miss Hart, Principal Cole, Mom, Grandma Rose dan Mayor Grant. Figuran dan pengikut memakai registri terpisah berisi 250 kombinasi identitas. Semua pemeran memakai pakaian katalog Roblox terverifikasi. Lihat [identitas dan tampilan pemeran](README-FINAL.md) serta [aturan cast](AGENT.md).

- Tetapkan `cast.hero` dan `narrator` ke `noir`. Tandai pembuka, titik balik dan penutup dengan `key_beat: true`. Pastikan Noir terlihat dan waktu tampilnya setidaknya sama dengan tiap pemeran pendukung.
- Tandai pembicara saat dialog ambigu. Lindungi ekspresi penting dengan `story_cues`. Periksa arah pandangan, kontak tangan, pendaratan dan respons pendengar.
- Biarkan kamera otomatis bekerja. Periksa mata, rambut, wajah yang terpotong dan benda yang menutupi aksi. Ikuti [panduan Cinematic V16–V25](bounce/CINEMATIC.md) untuk contoh pengaturan.

## Lokasi dan properti

[World V26–V35](bounce/WORLD.md) bersama [V111–V160](bounce/CITY160.md) menyediakan 300 lokasi dan 3.023 entri properti selain wearable. Ini mencakup 220 cabang set dan 2.500 varian geometri prosedural. Gunakan `set: auto` untuk pemilihan otomatis. Tentukan lokasi, benda dan pemilik aksi secara eksplisit jika cerita memerlukannya. Periksa [katalog dunia](bounce/core/world_catalog.py) dan laporan `world_report.json`.

Untuk memanfaatkan episode lama, jalankan impor gabungan dari yang terlama ke terbaru. Ganti contoh dengan folder episode selesai yang memiliki `plan.json`. Sertakan `timings.json` yang sesuai bila tersedia.

```sh
python make_video.py import-stories --folders bounce/clips/episode_01 bounce/clips/episode_02
```

Arsip tetap memakai konfigurasi aslinya. Gunakan nama baru untuk episode berikutnya. Riwayat di `bounce/clips/production_history/` tersimpan lokal dan ikut diperbarui setelah ekspor final penuh yang lolos QC.

## Render adaptif

[V55.2](bounce/VALIDATION55.md) berlaku otomatis pada produksi baru. Versi bawaan adalah `visual_version` 220, `retention_version` 190, `city_version` 160, `studio_version` 110, `render_version` 80 dan Acting V11. Dependensi Python dan Blender tetap sama. Rencana produksi nonarsip dengan nilai 55 atau 65 otomatis memakai 80 saat dibaca. Jalankan ulang `check`, preview dan inspeksi setelah memperbarui mesin. Segmen lama tanpa bukti integritas perlu digambar ulang.

**[AUTO V80](bounce/UNIVERSAL80.md) adalah mode bawaan.** Pada PC, laptop, VM atau cloud, mesin memeriksa CPU, RAM, daya, disk dan renderer Blender aktif. Uji singkat menentukan profil awal. Samples per adegan, kualitas Blender dan jumlah jobs menyesuaikan hasilnya. Studio V110 memilih format saat membuat episode melalui `produce`. Format tersebut tetap sepanjang produksi. Lihat [pilihan fps dan batas perangkat](bounce/STUDIO110.md#format-produksi). `--jobs` membatasi proses untuk satu perintah. Batas AUTO di `settings.json` memakai `auto_render_jobs` dengan nilai awal 6, terpisah dari `render_jobs` lama.

**Profil QUICK untuk renderer software**. AUTO menggunakan setelan berikut saat mendeteksi llvmpipe. Untuk memilihnya sendiri tanpa uji render, jalankan `python make_video.py produce episode_41 --mode quick`.

| Tahap | Resolusi 9:16 | FPS | Samples | Kualitas Blender | Jobs |
|---|---|---|---|---|---|
| `preview` | 540 × 960 | 24 | 1 | preview | 2 |
| `final` | 1080 × 1920 | 24 | 1 | preview | 2 |

Final menggambar ulang adegan pada resolusi penuh. Pemeriksaan frame, inspeksi, audio, sinkronisasi, MP4, cache dan pemulihan tetap aktif. Dua jobs adalah batas paralel. Mesin dapat mengurangi beban saat memori atau suhu tidak aman. Gunakan `--jobs 1` bila diperlukan. Periksa detail tipis dan kedipan saat meninjau hasil satu sample.

**Opsional** — [mode adaptif V65](bounce/RENDER55.md#kalibrasi-v56v65) diaktifkan dengan `--adaptive` pada perintah yang dipilih. Mode ini dapat memerlukan kalibrasi lama dan memakai minimal 6 samples serta render referensi pada final. Meminta `--quality final`, lebih dari satu sample atau target waktu juga mengaktifkan mode ini. Untuk kembali ke AUTO dari pekerjaan adaptif lama, jalankan `preview` atau `final` tanpa opsi setelah pemeriksaan yang sesuai. `resume` mengikuti mode tersimpan.

Target waktu bersifat opsional. Contoh berikut menargetkan satu jam untuk antrean render final. Jalankan final hanya setelah check, preview dan inspeksi lulus.

```sh
python make_video.py estimate episode_41 --budget-seconds 3600
python make_video.py final episode_41 --budget-seconds 3600
```

Jika `over_budget` bernilai benar, target terlalu singkat menurut estimasi. Mesin mempertahankan ambang kualitas. Waktu sebenarnya dapat melebihi target. Dalam mode adaptif tanpa target, mesin memilih estimasi tercepat yang lolos. `--samples` menetapkan batas bawah.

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

Periksa koleksi lokal dengan `python tools/collection160.py verify`. Gunakan subperintah `residents`, `locations`, `props` dan `search hoodie --offline` untuk pemilihan. Lihat [contoh wardrobe dan impor](bounce/CITY160.md).

Awali setiap baris tabel berikut dengan `python make_video.py`. Gunakan `python make_video.py --help` untuk melihat seluruh opsi CLI. Pilih satu cara membuat draf untuk setiap nama baru.

| Perintah | Kegunaan |
|---|---|
| `audit episode_41` | Memeriksa bukti preview, laporan QC, sumber terkini, resolusi dan hash MP4 final |
| `produce episode_41` | Mulai atau lanjutkan produksi. V220 mengikuti profil perangkat tanpa opsi tambahan. Pilih `--mode auto`, `--mode quick` atau `--mode adaptive`. Gunakan `--repair` untuk mengizinkan instalasi dependensi yang kurang |
| `produce episode_42 --delivery auto` | Pilih format pada pembuatan episode. Pilihan lain di `new` dan `produce` adalah `standard`, `fluid`, `smooth` dan `ultra`. Periksa hasil pemilihan di `plan.json` |
| `import-visuals --folders episode01.mp4 episode02.mp4` | Bandingkan tampilan video lama. Waktu peran cerita dari MP4 saja berupa perkiraan |
| `hardware` | Memeriksa sistem dan renderer EEVEE aktual |
| `benchmark` | Mengukur ulang kemampuan render dan kualitas pada delapan kombinasi |
| `optimize` | Memeriksa profil AUTO. Tambahkan `--adaptive` untuk kalibrasi V65 atau `--validate-cpu` untuk menguji kesesuaian visual Cycles |
| `estimate episode_41` | Menghitung kebutuhan disk dan estimasi waktu jika ada riwayat yang cocok |
| `monitor episode_41 --watch` | Menampilkan perkembangan langsung. Hapus `--watch` untuk satu laporan |
| `resume episode_41` | Melanjutkan preview atau final dengan batas pekerjaan tersimpan. Tambahkan `--if-interrupted` untuk mengabaikan render yang sudah selesai |
| `performance` | Membaca riwayat performa lokal |
| `produce episode_41 --profile short` | Uji 35–45 detik. Profil `auto`, `short` dan `standard` berlaku saat membuat episode melalui `produce` atau `new` |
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

Tinjau [panduan Studio](bounce/STUDIO110.md) saat menggunakan aturan dunia, transformasi atau perpindahan benda. Periksa urutan perbaikan pada `repairs110.json`, lalu lihat `review110-*.jpg` dan waktu di `review110.json`. Gunakan `import-stories` untuk arsip proyek atau `import-visuals` untuk MP4. Riwayat visual tersimpan lokal dalam `bounce/clips/production_history/images110.sqlite`.

Baca `qc_levels` di `production_audit.json`. Temuan `critical` menghentikan produksi. Tinjau `warning` meski ekspor lulus. Bagian `info` mencatat tahap dan revisi mesin.

Baca [panduan validasi produksi](bounce/VALIDATION55.md). Mesin memeriksa seluruh frame sebelum pengodean dan membaca ulang hasil MP4. Laporan tahap terakhir ada di `production_audit.json`. Final dan post memerlukan `preview55.json` yang cocok dengan sumber serta inspeksi manual.

Ikuti [prosedur inspeksi resmi](README-FINAL.md#pengawasan-produksi). Satu *beat* adalah bagian pendek cerita dengan aksi atau respons yang bisa diperiksa.

- [ ] Narasi cocok dengan teks. Pemeriksaan independen mencocokkan minimal 80% kata berurutan, median galat awal kata maksimal 0,20 detik dan selisih durasi maksimal 0,5 detik. Maksimal 10% pasangan kata boleh meleset lebih dari 0,5 detik.
- [ ] Aksi terlihat sejak detik pertama. Periksa objek, jumlah, pemilik aksi, arah tangan, ekspresi dan ketepatan waktu. Tindakan yang disangkal narasi tidak diperagakan.
- [ ] Baca temuan `PRODUCTION`, `V10 REVIEW`, `regression_v7` dan bagian `v25`, `v35`, `v45`, `v55`, `v110`, `v160` di `visual_review.json`. Periksa juga temuan versi sebelumnya dan pengecualian aktif.
- [ ] Tinjau setiap beat pada lembar kontak kecil, lalu buka frame penting, ambigu atau ditandai. Tulis `inspection.json` dengan `source` yang cocok dengan laporan dan satu catatan konkret berurutan per beat.
- [ ] Sesudah perubahan rencana, kode episode, audio, timing atau caption, buat ulang preview dan inspeksi. Jangan memakai pengecualian untuk menutupi kegagalan.
- [ ] Periksa `final_qc.json` dan MP4 hasil ekspor. Dengarkan suara, periksa jumlah frame, resolusi, sinkronisasi, kedipan, wajah dan teks. Laporkan peringatan yang belum selesai sebelum penyerahan.

- [ ] Periksa `visual220.json` per beat, warna aktual, kontak kaki dan refleksi. Tinjau waktu kedipan dan wajah gelap pada `final_qc.json` bagian `v220`.
- [ ] Periksa `retention190.json` setelah sinkronisasi, lalu tinjau gambar awal tanpa suara. Dengarkan sambungan akhir dan awal. Periksa bagian `v190` pada `final_qc.json`.

## Analitik YouTube

[Petunjuk V161–V190](bounce/RETENTION190.md) mencakup format CSV, penanda pengungkapan dan evaluasi tiga episode. Gunakan `--window-days 1` untuk 24 jam dan `--window-days 7` untuk tujuh hari. Mesin menyimpan keduanya di `bounce/clips/production_history/performance190.html` dan JSON senama. Simpan data ini secara lokal.

Gunakan CSV UTF-8 dengan periode pengamatan yang sama sejak setiap video dipublikasikan. Contohnya, gunakan tujuh hari pertama untuk setiap episode. Masukkan satu baris per video. Biarkan nilai yang tidak diketahui tetap kosong.

```csv
video_id,duration,views,engaged,stayed,swiped,avd,apv,likes,comments,shares,subscribers,genre,hook,ending,slot,trial
```

`stayed` adalah persentase penonton yang memilih menonton. `avd` adalah rata-rata durasi tonton dan `apv` persentase rata-rata ditonton. Isi `slot` hanya untuk eksperimen. Pemetaan dan kurva retensi bersifat opsional.

```sh
python make_video.py learn analytics.csv --window-days 7 --mapping mapping.csv --retention retention.csv
```

Gunakan kolom `video_id,clip` untuk pemetaan dan `video_id,seconds,retention` untuk kurva. Impor mengganti laporan V45 sebelumnya. V190 menyimpan riwayat berdasarkan ID dan umur. Sertakan semua video pembanding. Buka `bounce/clips/production_history/audience45.html` untuk melihat median kelompok dan penurunan retensi.

Untuk eksperimen durasi, jalankan `python make_video.py experiment` lalu baca `experiment45.json` di folder riwayat. Buat 12 episode unik dengan `--generate --slot 1` hingga `--slot 12`. Kelompok durasi mencakup 35–45, 50–65, 70–90 dan 110–145 detik. Periksa [syarat rekomendasi dan interpretasi data](bounce/STORY45.md).

Rekomendasi V190 memerlukan views positif, minimal 50 engaged views, stayed dan APV, dengan minimal tiga video per kelompok pembanding. Impor ulang CSV lama untuk memperbarui analitik. Laporan membedakan slot yang terisi, slot dengan genre dan durasi sesuai, serta slot dengan pasangan data `stayed` dan `apv`. Eksperimen lengkap membutuhkan seluruh 12 slot tervalidasi dan jendela pengamatan yang sama. Skor seri tidak menghasilkan rekomendasi kelompok.

## Pemecahan masalah

| Gejala | Langkah berikutnya |
|---|---|
| Python tidak menemukan modul | Aktifkan lingkungan virtual, ulangi instalasi dependensi dan jalankan `python setup_check.py`. |
| Blender gagal menjalankan EEVEE | Periksa driver, sesi grafis dan akses GPU. Uji kembali dengan `hardware`. CUDA saja tidak memastikan EEVEE bekerja. |
| Render sangat lambat | Jalankan `python make_video.py hardware`. Lihat renderer aktif, RAM, suhu dan jobs. Gunakan `--mode quick` bila perlu. |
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
| [V65.1](bounce/RENDER55.md) | QUICK menjadi bawaan. Preview dan final memakai 1 sample dan 2 jobs tanpa kalibrasi berat |
| [V65.2–V74](bounce/UNIVERSAL80.md) | AUTO sebagai bawaan, pengenalan perangkat, profil, uji singkat, pemulihan renderer, pemantauan, sampling, resume dan riwayat lokal |
| [V75–V80](bounce/UNIVERSAL80.md) | Perintah produce, dependensi, ruang disk, encoder H.264, pemulihan suara, tingkat QC dan pengujian rilis |
| [V81–V110](bounce/STUDIO110.md) | Aksi terikat kata, aturan dan properti persisten, respons lingkungan, riwayat tampilan, pilihan fps, inspeksi visual dan retensi |
| [V111–V160](bounce/CITY160.md) | Pakaian katalog wajib, penduduk sesuai perangkat, cabang lokasi, properti modular dan audit gambar |
| [V161–V190](bounce/RETENTION190.md) | Draf pendek, durasi adaptif, judul ponsel, analitik 24 jam dan 7 hari, pemeriksaan pembuka serta sambungan MP4 |
| [V191–V220](bounce/VISUAL220.md) | Material prosedural, pencahayaan adaptif, warna, deteksi kedipan dan pemeriksaan visual hasil ekspor |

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

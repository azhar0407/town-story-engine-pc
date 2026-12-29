# Studio V81–V110

Studio berjalan otomatis pada produksi baru bersama Acting V11, [Cinematic](CINEMATIC.md), [World](WORLD.md), [Story](STORY45.md) dan [AUTO](UNIVERSAL80.md). Gunakan Blender 4.2+ dan dependensi pada [petunjuk instalasi](../README.md#instalasi). Tidak perlu model AI atau layanan suara tambahan. Gunakan nama episode baru. Setelah memperbarui mesin, periksa ulang produksi yang belum selesai.

## Format produksi

```sh
python make_video.py produce episode_41 --delivery auto
python make_video.py estimate episode_41
python make_video.py produce episode_41
python make_video.py audit episode_41
```

Pada episode baru, `produce` dengan AUTO menguji renderer dan memilih format. `new` tanpa pilihan format mempertahankan standar. Untuk menetapkan batas atas, gunakan `--delivery` saat membuat episode. Perintah lanjutan mengikuti `plan.json`. Jangan mengubah fps di tengah render. Bila berpindah perangkat, profil gambar dan jobs dapat berubah. Untuk mengganti format, perbarui rencana lalu ulangi check, preview dan inspeksi. Cache lama yang tidak cocok akan digambar ulang.

| Pilihan | Final vertikal | FPS preview dan final | Beban piksel dibanding standar |
|---|---|---|---|
| `standard` | 1080×1920 | 24 | 1× |
| `fluid` | 1080×1920 | 30 | 1,25× |
| `smooth` | 1080×1920 | 60 | 2,5× |
| `ultra` | 1440×2560 | 60 | 4,44× |

Preview selalu 540×960. Pada software, QUICK memakai 1 sample, kualitas preview dan maksimal dua jobs. AUTO membatasi percobaan awal pada 30 fps, mengizinkan 60 fps dengan riwayat yang cukup, dan memerlukan permintaan khusus untuk ultra. GPU yang tidak cocok, baterai, RAM, ruang disk dan waktu uji dapat menurunkan pilihan. Rasio piksel bukan estimasi waktu selesai. Lihat `delivery110.json` bila ada dan `estimate55.json`. Waktu yang belum pernah diukur dapat bernilai null.

## Dari naskah ke aksi

```sh
python make_video.py new episode_42 --script cerita.txt --delivery auto
python make_video.py story episode_42
python make_video.py voice episode_42
python make_video.py check episode_42
python make_video.py produce episode_42
```

Pertahankan kata asli. Lengkapi `plan.json` setelah memeriksa draf. Contoh fragmen di bawah menunjukkan satu beat untuk menguji aturan dan animasi. Sebuah episode lengkap tetap memerlukan pembuka dengan aksi di detik pertama, perkembangan dan akhir.

```json
{
  "rules110": {
    "ink": {
      "trigger": "bell rang",
      "except": "twice",
      "limit": 1,
      "witnesses": ["polly"],
      "effects": [{"op": "palette", "color": "purple"}, {"op": "wind", "strength": 0.65}],
      "until": "silence returned",
      "restore": [{"op": "palette", "color": "normal"}, {"op": "wind", "strength": 0}]
    }
  },
  "beats": [{
    "text": "In this town I drew a key and the bell rang before silence returned again.",
    "place": {"hero": [0, 0, 0], "polly": [-3.5, 0, 0]},
    "key_beat": true,
    "set": "classroom",
    "do": [],
    "events110": [{
      "op": "draw", "who": "hero", "id": "drawing", "at": "w4",
      "duration": 0.8, "pos": [1.34, 1.42, 3.25], "reactions": {"polly": "recoil"}
    }]
  }]
}
```

`w0` adalah kata pertama dalam beat, dihitung berdasarkan spasi. Waktu berasal dari `timings.json` setelah suara diselaraskan. Durasi dalam detik, posisi dalam stud. `events110` menggantikan tebakan aksi khusus pada beat itu. Aturan eksplisit tetap berjalan. Satu perubahan aktif per id. Atur jarak waktu agar aksi tidak bertumpuk. Gunakan `reset_memory` pada perpindahan yang benar-benar memulai keadaan baru. Pemicu berbasis frasa Inggris dan pemeriksaan negasi sederhana tetap perlu ditinjau agen.

| Versi | Yang dijalankan dan yang perlu diperiksa |
|---|---|
| V81 | Tiga usulan kamera pembuka diberi skor berdasar gerak dan objek. Periksa pembuka terpilih tanpa suara. Skor ini belum membandingkan tiga render. |
| V82 | Aturan menyimpan pemicu, pengecualian langsung setelah frasa, batas penggunaan, saksi dan pemulihan kondisi. |
| V83 | Draf otomatis dapat memanfaatkan materi tambahan untuk 90–125 detik. Genre, slot eksperimen, target eksplisit dan data durasi yang dipilih didahulukan. |
| V84 | Draf mengisi pelaku, lokasi dan sebagian aksi. Periksa kutipan, negasi, kata kiasan, `attempt` pada pintu serta objek yang dimaksud. |
| V85 | Kamera mengikuti wajah dan titik aksi, dengan komposisi dua tokoh saat `pass` memungkinkan. |
| V86 | Pertahankan sudut selama goresan dan serah terima. Batas durasi shot dan peringatan lama tetap aktif. |
| V87 | Arah pandang, persiapan gerak, perubahan berat badan dan pemulihan berjalan di sekitar kata pemicu. |
| V88 | Periksa `take` lalu `pass` dengan `who`, `to` dan id sama. Dekatkan aktor bila tangan di luar jangkauan rig. Periksa juga tumpuan kaki di laporan gerak. |
| V89 | `write` memakai `text` hingga 32 karakter. Gunakan `strike`, `mark`, `erase`, `hide`, `reveal` pada id yang sama. `draw` membuat gambar dan kunci 3D dengan akhiran `.key`. |
| V90 | `review110-*.jpg` memperlihatkan tiga frame per aksi. `review110.json` memuat waktu, teks dan kamera. Posisi dalam bingkai belum membuktikan objek bebas penghalang. |
| V91 | `palette` menerima `color` blue, pink, purple, green, gold, red atau normal. Latar dan tanda bergaris pada torso berubah. |
| V92 | `transform` memakai `form` normal, giant, tiny, wings, tail, ribbon, cable atau gold. Gold memberi tanda emas. Periksa skala dan kontak saat berganti wujud. |
| V93 | Ekor, pita dan kabel memakai 12 ruas. Beri `aim` berupa tiga koordinat dan `obstacles110` pada beat berupa daftar lingkaran [x,y,radius]. Penghindaran hanya mencakup penghalang yang diberikan. |
| V94 | `follow` memakai `who` dan `animal` dog, firefly, ladybug atau beetle. `stop` mengakhiri perilaku. Periksa perpindahan di batas beat. |
| V95 | `wind` memakai `strength` dari −1 sampai 1. Periksa arah garis angin, rambut, tubuh dan kain yang tersedia. |
| V96 | Saat pertama memasuki kelas, petunjuk pengejaran, persembunyian dan percobaan memilih pola meja yang berbeda. `layout` eksplisit diutamakan. |
| V97 | `open` pada crate dengan `contains` key atau note membuat objek berakhiran `.inside`. Lanjutkan dengan `take`, `close` atau `damage`. `gauge` menerima `value` 0–1. `bridge` membentangkan jembatan. Letakkan prop sesuai lantai atau meja lewat `pos`. |
| V98 | Batasi pengamat dengan `witnesses`. `reactions` memilih watch, ignore, recoil atau help per pemeran resmi. Gerak manual dapat mengunci tangan. |
| V99 | Pencahayaan dan bahan memakai adegan Blender. Tinjau pemisahan rambut, wajah, tangan dan benda dari latar di layar kecil. |
| V100 | Riwayat lokal membandingkan gambar, posisi, aksi dan gaya cut dengan 40 episode terakhir. Tinjau maksimal tiga kemiripan per momen dan ubah penempatan, rute atau sudut. |
| V101 | Narasi Andrew membedakan pembukaan, kejutan dan pengejaran. Periksa `pace110.json` dan dengarkan hasilnya di speaker kecil. |
| V102 | Efek aksi mengambil sampel lokal. Aksen kontak dan pengungkapan menurunkan musik. Tinjau benturan bunyi dan narasi secara manual. |
| V103 | Caption satu kata putih bergaris gelap menghindari wajah, tangan dan benda. `caption_highlight` true memulihkan aksen warna. |
| V104 | `burst`, perubahan bentuk dan angin memakai geometri ruang 3D. Periksa kedalaman dan keterbacaan setelah efek berakhir. |
| V105 | Waktu kejadian dalam detik, konversi frame mengikuti fps rencana. Validasi keluaran memeriksa ukuran dan fps. |
| V106 | Uji perangkat, riwayat, baterai, memori dan disk membatasi format. GPU menjalankan sampel tambahan gerak, wajah sederhana dan kerumunan. |
| V107 | Mode ringan mengurangi dekorasi dan partikel, mempertahankan objek cerita. Periksa detail tipis pada 1 sample. |
| V108 | Baca urutan masalah di `repairs110.json` setelah check. Periksa `direction110.json`, preview dan `review_first`. Isi `inspection.json` berdasarkan pengamatan nyata sesuai [panduan](../README-FINAL.md). Ulangi produce. |
| V109 | Jalankan `python tools/check_studio110.py` untuk fixture offline dan `python tools/release_tests.py` untuk semua uji termasuk Blender. Ulangi di GPU tujuan sebelum menyatakan kualitasnya setara. |
| V110 | Impor retensi memakai [petunjuk analitik](../README.md#analitik-youtube). `direction110` dalam `audience45.json` menautkan penurunan terbesar ke beat, aksi dan cut bila data tersedia. Lihat jumlah episode, masa pengamatan, median, rentang dan status sparse. Korelasi belum membuktikan penyebab. |

## Riwayat visual

```sh
python make_video.py import-stories --folders arsip/episode01 arsip/episode02
python make_video.py import-visuals --folders episode03.mp4 episode04.mp4
```

Masukkan episode dari tertua ke terbaru. Arsip berisi rencana dan PNG sebelum caption memberi pembanding terlengkap. Video MP4 saja menghasilkan empat contoh perkiraan dengan caption yang mungkin sudah menyatu. Gunakan nama berbeda untuk setiap episode. Impor memperbarui catatan bernama sama pada `production_history/images110.sqlite`. File video tetap lokal. Seluruh laporan episode berada di `bounce/clips/<nama>/`. Hasil inspeksi, pemahaman cerita dan retensi aktual tetap perlu dinilai pada produksi nyata.

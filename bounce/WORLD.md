# World Expansion V26–V35

Produksi baru memakai V11, Cinematic V16–V25 dan World Expansion V26–V35. Buat episode dengan `python make_video.py new episode_name --script script.txt`. Mesin memasang `world_version` 35 dan `set` bernilai `auto` pada beat baru. Pertahankan aturan Noir, cast resmi, timing suara, pemeriksaan aksi dan persetujuan visual di [panduan produksi](../README-FINAL.md). Folder arsip asli tetap memakai versi masing-masing.

## Urutan kerja

1. Rencanakan dari narasi Inggris. Periksa setiap lokasi, jumlah benda dan pemilik aksi. Untuk draf lama, ubah hanya placeholder yang memang ingin dipilih ulang ke `"set": "auto"`. Lokasi yang ditulis eksplisit termasuk `baseplate` tetap berlaku.
2. Atur posisi aktor dan tandai beat kunci. Lengkapi interaksi yang kompleks secara eksplisit. Cocokkan timing dengan hasil penyelarasan audio sebelum memproduksi video. Gunakan `w0` untuk kata pertama di beat.
3. Jalankan check dan preview. Periksa `world_report.json`, bagian `v35` pada `visual_review.json`, serta pemeriksaan versi sebelumnya. Pastikan objek terlihat, tangan mencapai objek yang tepat, dan pembukaan serta klimaks sesuai cerita. Periksa refleksi, tutupan kamera, kesesuaian aksesori dengan rambut, penetrasi objek dan pose saat duduk.
4. Produksi final tetap 1080×1920, minimal 6 sampel dan jumlah pekerjaan adaptif melalui [V55](RENDER55.md). Riwayat diperbarui setelah ekspor ukuran penuh dan QC final tanpa error. Preview, segmen sebagian dan pengolahan ulang audio saja tidak menambah riwayat. Tinjau juga semua peringatan manual.

## V26 dan V27

Ada 60 set baru di enam kelompok dan 540 entri properti baru, termasuk 80 aksesori. Nama berbeda dalam satu keluarga dapat berbagi bentuk dasar. Lihat [katalog](core/world_catalog.py) untuk skala, bahan, massa, gaya, titik pemasangan, properti khas dan warna. [Model](render/world_items.py) dibangun sesuai kebutuhan dan salinan dalam satu render berbagi data mesh. Semua set baru memiliki titik `world_table` untuk `on` dan `world_chair` untuk duduk. Lantai tengah disediakan untuk aktor. Tempatkan benda tambahan dengan `pos` dalam satuan stud.

- **Sekolah**  `library` `science_lab` `school_restroom` `school_rooftop` `teachers_lounge` `principal_office` `nurse_room` `auditorium` `music_room` `sports_storage`
- **Rumah**  `living_room` `kitchen` `bathroom` `garage` `backyard` `basement` `attic` `polly_room` `rex_room` `finn_room`
- **Kota**  `minimarket` `supermarket` `mall` `restaurant` `cafe` `toy_store` `electronics_store` `bank` `police_station` `town_hall`
- **Alam dan ruang publik**  `beach` `lake` `forest` `mountains` `campsite` `bridge` `river` `garden` `soccer_field` `town_square`
- **Transportasi**  `bus_interior` `bus_stop` `train_station` `train_interior` `airport` `plane_interior` `terminal` `parking` `gas_station` `harbor`
- **Misteri dan fantasi**  `abandoned_house` `secret_lab` `castle` `cave` `tunnel` `shadow_dimension` `dream_world` `abandoned_city` `time_room` `upside_down_world`

## V28 dan V29

Seed berasal dari nama folder episode. Gunakan `world_seed` yang sama untuk meneruskan gaya visual. Satu episode memakai satu tata ruang per lokasi. Tuliskan `layout` saat lokasi itu pertama muncul. Ruang kelas mendukung `rows`, `clusters`, `computers`, `chalkboard`, `messy`, `night`, `exam`, `festival`, `empty_rain` dan `floating`. Warna, susunan jendela, isi meja dan poster dapat berubah. Posisi kursi kelas dipertahankan jika ada aktor yang menggunakan titik duduk. Lokasi lain memadukan penanda, posisi perabot, warna, isi dan pencahayaan menurut jenis ruang.

Contoh dua beat untuk menguji status benda dalam episode yang lebih panjang.

```json
[
  {
    "text": "In this town I opened the gift in the library.",
    "key_beat": true,
    "set": "library",
    "place": {"hero":[0,0,0]},
    "props": [{"prop":"gift","persistent_id":"parcel","on":"world_table"}],
    "prop_actions": [{"target":"gift","at":"w4","action":"open"}],
    "do": []
  },
  {
    "text": "A rose appeared inside the box and I froze.",
    "key_beat": true,
    "set": "library",
    "place": {"hero":[0,0,0]},
    "props": [{"prop":"gift","persistent_id":"parcel"}],
    "prop_actions": [{"target":"gift","at":"w2","action":"reveal","item":"rose"}],
    "do": []
  }
]
```

Pada contoh tersebut, posisikan Noir dekat meja dan tambahkan `"who": "hero"` pada aksi pertama untuk mengarahkan kontak tangan V22. Tanpa `who`, benda bergerak sendiri. Target memakai `name` unik atau nama model. Ulangi `persistent_id` saat benda muncul kembali. Gunakan `reset_memory` untuk memulai ulang kontinuitas pada batas cerita yang disengaja. Jangan mencampur jalur manual dan gerak otomatis pada benda yang sama.

[Daftar aksi](core/world_motion.py) berisi kombinasi keluarga dan kata kerja yang didukung. Kata kerja dapat berbagi gerak dasar. Contohnya pintu dan loker mendukung `lock`, `unlock`, `open`, `close` dan `break`. Tas mendukung `unzip`, `add`, `remove` dan `zip` dengan satu benda di dalamnya. Buku memakai `read` dan `flip`. Ponsel `smartphone` mendukung `type`, `call`, `photo` dan `hang_up`. Gunakan `sit` dan `stand` dengan aktor pada kursi, atau `board`, `drive`, `stop`, `exit` untuk kendaraan. Tentukan penumpang pada `board` dan `exit`. Gerakan makan dan minum pada properti menggambarkan perubahan isi secara stilisasi. Untuk gestur tangan ke mulut, gunakan aksi makan aktor dan periksa hasilnya.

## V30 sampai V33

- `weather` menerima `clear`, `light_rain`, `heavy_rain`, `thunderstorm`, `lightning`, `fog`, `snow`, `wind`, `leaves`, `puddles`, `rainbow`, `clouds`, `sunrise`, `sunset`, `day_to_night` dan `dust`. Cuaca mengikuti lokasi. Payung otomatis hanya dipakai di luar saat Noir tersedia dan tangannya bebas.
- `outfit` berlaku untuk beat atau episode. Gunakan `outfits` untuk pilihan per aktor. Gaya meliputi `uniform`, `sports`, `sleep`, `rain`, `beach`, `winter`, `formal`, `camping`, `hospital` dan `graduation`. Aksesori memakai `wear`, misalnya `"wear": {"hero":["uniform_pack","uniform_watch"]}`. Pilihan lainnya meliputi `cap`, `phones`, `glasses`, `glove`, `badge` dan `scarf` setelah nama gaya dan garis bawah.
- Latar mengaktifkan aktivitas yang sesuai seperti mobil, bus, lampu lalu lintas, pejalan kaki, pintu geser, burung, pohon dan lampu kota. Ambience di set baru menggunakan pustaka lokal dengan level rendah.
- Gerak V33 memakai lintasan terkontrol, termasuk `throw`, `bounce`, `roll`, `drop`, `flutter`, `fall`, `collapse`, `spill`, `shatter` dan `pop`. Tentukan `to` sebagai koordinat akhir, serta `duration` dalam detik. Massa memengaruhi respons tangan dan pantulan. Pecahan dan tumpahan adalah efek visual. Gerakan tidak menghitung semua tumbukan antarobjek.

## V34 dan V35

Riwayat lokal berada di `bounce/clips/production_history/world35.sqlite`. Impor folder episode yang sudah selesai secara berurutan dari terlama ke terbaru **sebelum** membuat preview episode baru. Ganti nama contoh dengan nama folder di PC produksi.

```sh
python bounce/tools/world35.py bounce/clips/episode_01 bounce/clips/episode_02
```

Perintah ini hanya membaca folder yang disebutkan. Import menggunakan laporan jika tersedia atau mengambil pola yang diketahui dari `plan.json`. Impor ulang memperbarui satu baris per nama folder. `world_snapshot.json` di folder episode menyimpan acuan riwayat untuk menjaga hasil antarproses, preview dan render ulang. Untuk mengadopsi riwayat baru pada draf yang sudah pernah diproses, hapus hanya snapshot draf itu, jalankan ulang check dan preview, lalu periksa kembali semua beat.

Otomatisasi berbasis kata kunci berbahasa Inggris. Mesin memprioritaskan lokasi dan benda eksplisit, mempertahankan lokasi sebelumnya bila narasi berlanjut, serta mencoba memilih pembukaan berbeda dari lima episode dan properti berbeda dari sepuluh episode terakhir. Penataan dekor memakai pilihan yang sesuai jenis lokasi. Mesin menandai pembukaan, klimaks, minimnya properti baru dan jumlah lokasi yang perlu ditinjau. Sasaran 3–6 lokasi dan tiga properti baru disesuaikan dengan cerita. Persentase kebaruan menghitung bagian pilihan unik yang belum terlihat dalam jendela pembanding. Risiko pengulangan adalah 100 dikurangi rata-rata skor yang tersedia. Nilai `null` berarti bukti belum cukup. Angka ini tidak mengukur kemiripan piksel atau mutu artistik.

Jika narasi ambigu, memuat banyak objek sekaligus, menyebut tindakan negatif, atau menuntut interaksi fisik presisi, tulis lokasi, properti dan koreografi pendukung secara eksplisit. Periksa keselarasan terhadap narasi dan jangan mengandalkan laporan saja.

## Pengujian

```sh
python tools/check_world35.py
python tools/check_production.py
blender -b --python-exit-code 1 -P tools/check_world_blender.py
```

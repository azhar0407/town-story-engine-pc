# Katalog, penduduk dan dunia V111–V160

Jalankan `python make_video.py produce episode_41` seperti biasa. Episode baru memerlukan `city_version` 160 bersama Acting V11, World V35, Render V80 dan Studio V110. Profil perangkat pada pembuatan otomatis disimpan di `city_profile`. Episode tanpa profil penduduk memakai batas QUICK. Perubahan mesin membatalkan bukti render lama. Ulangi check dan preview sebelum inspeksi. Arsip mempertahankan jalur lama.

## Memeriksa koleksi

```sh
python tools/collection160.py verify
python tools/collection160.py search hoodie --offline
python tools/collection160.py residents
python tools/collection160.py locations
python tools/collection160.py props
```

Snapshot menyimpan 134 ID publik, meliputi 41 shirt, 35 pants dan 58 aksesori. Ada 45 konfigurasi R6 dengan 40 pasangan pakaian berbeda. Nama konfigurasi menunjuk sumber atlas, bukan izin memerankan karakter lama. Metadata berasal dari `economy.roblox.com/v2/assets/{id}/details`. Ganti ID di `https://www.roblox.com/catalog/{id}` untuk membuka detail resmi. ID aksesori Rosa yang tidak terkonfirmasi dikeluarkan bersama konfigurasi itu.

Identitas pemeran memakai kepala dan aksesori asli. Renderer mengambil atlas pakaian klasik dan menyesuaikan warna kulit terbuka berdasarkan jarak warna. Tinjau tepi lengan dan warna kain yang mirip warna kulit. Tidak ada lukisan pakaian, jaket atau dasi prosedural untuk produksi baru. Dua alat cerita lama, `speed_dial` dan `off_switch`, tetap tersedia. Efek transformasi sementara seperti sayap bukan pilihan kostum.

## Contoh plan

Gabungkan pilihan ini ke rencana yang sudah memiliki naskah. Gunakan waktu yang berasal dari narasi saat mengatur aksi.

```json
{
  "wardrobe": {"hero": {"default": "noir", "rain": "dad_rain", "formal": "principal"}},
  "city_seed": "first-neighborhood",
  "beats": [
    {
      "text": "In this town I waited for Polly at the mall.",
      "key_beat": true,
      "set": "cedar_mall_mall",
      "place": {"hero": [0,0,0], "polly": [-4,0,0]},
      "life": [4,1],
      "residents": ["resident_185"],
      "catalog_looks": {"polly": "polly"},
      "do": []
    }
  ]
}
```

`catalog_looks` pada beat mengalahkan pilihan `wardrobe` per peran. Selanjutnya mesin memakai konteks `outfit`, `outfits`, musim atau penampilan asli. `season` menerima spring, summer, autumn, winter atau christmas. Beberapa konteks memilih pakaian kasual terdekat dari koleksi. Tetapkan pasangan secara eksplisit jika cerita memerlukan seragam tertentu. Jika atlas otomatis tidak tersedia, mesin dapat kembali ke penampilan asli yang terverifikasi. Berkas berubah, ID asing dan permintaan eksplisit yang hilang memerlukan perbaikan.

Penduduk memakai 24 sumber kepala dan kombinasi pakaian serta aksesori berbeda. `residents` mengatur prioritas, terpisah dari `cast`. Gunakan `life` untuk jumlah pejalan kaki dan kelompok diam, atau biarkan otomatis. Nilai [0, 0] mengosongkan keramaian otomatis. Jumlah aktual dapat lebih kecil karena ruang, kursi, lintasan, pemotongan kamera dan prioritas cerita. Pengikut yang diminta eksplisit tetap mengikuti jumlah dalam cerita. Pilih layout rows untuk murid duduk. Hindari kursi yang dipakai pemeran.

## Menambahkan aset berizin

```sh
python tools/collection160.py search hoodie
python tools/collection160.py import-look teal --shirt 10837896774 --pants 6460587931 --licensed
```

Pencarian daring memakai katalog Roblox dan dapat kembali ke indeks lokal. Impor baru memerlukan izin pemilik yang sesuai dan akses resmi untuk data yang belum ada di cache. Lihat [petunjuk Open Cloud](../CHARACTERS.md). Untuk membangun atlas R6 baru, gunakan Windows dengan Roblox terpasang. Opsi `--accessory ID` dapat diulang untuk memvalidasi aksesori bersama rig impor. Pemilihan `local160_teal` sebagai pakaian mempertahankan aksesori kepala karakter. Rig impor tidak menambah pemeran cerita. Layered clothing R15 tidak didukung.

Untuk model, gunakan `python tools/collection160.py import-model ID --licensed` dengan ID numerik dari Creator Store yang boleh digunakan. Konverter membaca geometri, material dan tekstur tanpa menjalankan skrip model. Pada beat, isi `store_models` dengan daftar objek yang memiliki `id`, `pos` berupa tiga angka dalam stud, serta `yaw` dan `scale` opsional. Tempatkan dekorasi di luar area akting. Uji framing dan skala sebelum final.

Simpan salinan pengambilan lokal di `bounce/clips/production_history/catalog160/`. Salin entri yang diizinkan beserta receipt ke lokasi yang sama di VM. Jangan publikasikan kredensial atau file impor. Metadata dan checksum membantu menelusuri sumber serta mendeteksi perubahan lokal. Keduanya tidak membuktikan lisensi atau menjamin ketersediaan aset Roblox.

## Pemeriksaan gambar

Buka `city160.json` dan `visual_review.json` setelah preview. Cocokkan daftar pemeran, ID pakaian dan NPC dengan lembar inspeksi Studio. Sampel awal, tengah dan akhir mengukur cahaya serta kontras di sekitar proyeksi torso. Pemeriksaan ini tidak mengidentifikasi gambar pakaian secara semantik. Tinjau potongan aksesori, duplikasi kepala, telapak kaki, arah pandang, objek menembus tubuh dan perubahan pakaian antarbeat. Perbaiki sumber lalu ulangi preview dan inspeksi.

## Cakupan versi

| Versi | Implementasi dan batas |
|---|---|
| V111 | Pencarian resmi serta impor R6 klasik |
| V112 | ID, jenis, kreator, nama dan checksum |
| V113 | Validasi atlas, rig dan aksesori pada rencana dan render |
| V114 | Pilihan pakaian per peran |
| V115 | Sepuluh konteks penampilan dari World |
| V116 | Pilihan lima musim dan perayaan |
| V117 | Registri aksesori katalog dan validasi ID |
| V118 | Pemeriksaan titik kait, data mesh dan batas R6. Periksa clipping secara visual |
| V119 | Pilihan konsisten untuk peran dan konteks yang sama |
| V120 | Cache luring dan pemulihan ke konfigurasi asli |
| V121 | Registri 250 penduduk terpisah |
| V122 | ID stabil dari resident_001 sampai resident_250 |
| V123 | Dua belas kelompok pekerjaan dan peran |
| V124 | Pasangan aksesori dan pakaian unik per identitas |
| V125 | Berjalan, duduk di kelas, menunggu dan gestur sesuai peran |
| V126 | Tatapan dan gestur berpasangan |
| V127 | Reaksi bertahap mengikuti kejadian dan bunyi |
| V128 | Pemeriksaan jalur terhadap aktor lain dan penghalang kamera. Tidak ada navigasi penuh dengan navmesh |
| V129 | Penduduk berulang menurut lokasi dan seed |
| V130 | Target QUICK 3–6, LOW 4–8, INTEGRATED atau ENTRY 5–12, MID 8–20, HIGH 15–35 dan WORKSTATION 25–60 |
| V131 | Impor model Creator Store berizin |
| V132 | 3.023 entri non-wearable termasuk 2.500 varian prosedural |
| V133 | Detail geometri berdasarkan keluarga bentuk |
| V134 | Respons permukaan sepuluh material |
| V135 | Kanal manipulasi mengikuti bentuk dasar |
| V136 | Rak, panel kursi, laci dan tata letak interior |
| V137 | Kendaraan dengan rak atap, lampu, bumper dan roda |
| V138 | Hiasan makanan serta aksi makan dari World |
| V139 | Retak, pecah, tumpah dan runtuh pada tipe yang mendukung |
| V140 | Uji geometri, material, ukuran dan interaksi |
| V141 | Dua belas kelompok lingkungan baru |
| V142 | Variasi fasad, kanopi, tiang dan lampu |
| V143 | Interior modular dengan furnitur dan rak |
| V144 | Landmark, isi rak dan dekorasi sesuai fungsi lokasi |
| V145 | Lampu lalu lintas dan putaran roda mengikuti perjalanan |
| V146 | Pergerakan dedaunan, burung dan aktivitas latar |
| V147 | Genangan, respons cuaca dan penampilan hujan |
| V148 | Pencahayaan lokal, pengaturan waktu dan warna langit |
| V149 | 300 lokasi termasuk 220 cabang dari desain dasar. Riwayat membantu rotasi set otomatis |
| V150 | Alamat stabil serta kesinambungan objek lewat persistent_id dalam episode |
| V151 | Principled, metalness, roughness dan bump prosedural pada varian |
| V152 | Cahaya aksen dan pencahayaan World mengikuti kondisi |
| V153 | Bayangan EEVEE, oklusi dan siluet dunia dari pipeline V9 |
| V154 | Lintasan dan pantulan berbobot dari World, tanpa simulasi rigid body penuh |
| V155 | Rambut tertinggal saat kepala bergerak dan respons angin |
| V156 | Ekspresi reaksi NPC terikat aksi |
| V157 | Volume langkah menurut peran, jarak dan jumlah NPC |
| V158 | Framing pembuka bersyarat dengan pemeriksaan mata dan halangan |
| V159 | Prototipe mesh, culling dekorasi dan detail adaptif V55 |
| V160 | Sampel piksel, bukti per beat dan audit sebelum penyerahan |

Jumlah lokasi dan properti mencakup varian dari aset dasar. Alat ini tidak berisi 3.000 model independen dari Creator Store. Blok V151–V159 menggabungkan perubahan baru dengan fitur yang sudah ada. Gunakan [referensi produksi](../README.md) untuk pengujian dan ekspor.

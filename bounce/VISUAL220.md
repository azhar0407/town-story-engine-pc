# Material, pencahayaan dan pemeriksaan gambar V191–V220

Berlaku otomatis untuk produksi baru. Jalankan dari direktori utama setelah [menyiapkan perangkat](../README.md). Gunakan nama episode baru dan ulangi perintah yang sama setelah inspeksi.

```sh
python make_video.py produce episode_41 --profile short
```

Profil `short` mengatur [cerita](RETENTION190.md). [AUTO V80](UNIVERSAL80.md) memilih renderer, kualitas, samples dan jobs. V218 memakai informasi yang sama untuk mengatur biaya shader. V220 tidak mengubah waktu, FPS, resolusi, bentuk karakter atau asal pakaian. Bukti render lama tidak berlaku untuk tahap baru yang memakai V220. Simpan episode historis seperti semula.

## Pengaturan di plan.json

Contoh ini hanya potongan atribut tingkat episode untuk digabungkan ke rencana yang sudah ada. Nilai bawaan adalah `visual_version` 220 dan `color_profile` agx. Tanpa jam khusus, mesin mengikuti cuaca, suasana dan set.

```json
{
  "visual_version": 220,
  "color_profile": "agx",
  "time_of_day": 17.5
}
```

Gunakan angka jam lokal mulai 0 hingga kurang dari 24. Contoh 17.5 berarti pukul 17.30. Jam di satu beat mengalahkan jam episode. Pilih set dan cuaca yang sesuai dengan jam tersebut. Arah cahaya dapat berubah antar-beat, sedangkan profil warna tetap sama sepanjang episode. Setelah perubahan, ulangi preview dan amati sambungan dua beat.

| Profil warna | Penggunaan |
|---|---|
| `agx` | AgX dengan kontras menengah tinggi untuk menjaga detail area terang. |
| `agx_high` | AgX dengan kontras tinggi. Periksa detail rambut dan baju gelap. |
| `stylized` | AgX Punchy dengan tambahan saturasi. |
| `standard` | Transformasi Standard dari Blender. |
| `aces` | Meminta tampilan ACES yang dikenali dalam konfigurasi OpenColorIO aktif. Jika tidak tersedia, mesin mencatat peringatan dan mencoba AgX. |
| `aces_fit` | Kurva pendekatan per kanal melalui compositor dan tampilan Standard. Tidak memenuhi spesifikasi alur kerja ACES penuh. |

AgX dapat beralih ke Standard jika tidak tersedia. Gunakan konfigurasi Blender bawaan untuk alur biasa. Konfigurasi OCIO kustom juga harus mendukung ruang warna dan tampilan yang digunakan oleh Blender dan aset proyek. Periksa `view` aktual sebelum menyimpulkan bahwa render memakai ACES.

## Cakupan

| Versi | Yang dilakukan mesin |
|---|---|
| V191 | Mengenali jenis material dari nama material dan objek. Melewati klasifikasi ambigu, lampu dan permukaan khusus. |
| V192 | Menghasilkan pola noise yang tetap melekat pada objek. Profil ringan memakai tekstur 96×96 berulang dengan seed tetap. |
| V193 | Mengatur bump menurut jenis permukaan dan mempertahankan masukan normal yang sudah terhubung. |
| V194 | Menggabungkan roughness asli, nilai dasar material dan variasi tekstur. |
| V195 | Menyediakan preset aspal, beton, kayu, ubin, logam, kaca, daun, kain, plastik, air, cat, makanan, lilin dan batu. |
| V196 | Menambahkan variasi halus pada warna permukaan sambil mempertahankan tekstur asli. |
| V197 | Menyesuaikan ukuran pola dengan skala objek per sumbu. Material bersama mengacu pada objek terbesarnya. |
| V198 | Memberi variasi aus pada permukaan luar. Profil di atas quick menambahkan pola terpisah berukuran lebih besar. |
| V199 | Menggelapkan dan menurunkan roughness secara lokal saat hujan di luar. |
| V200 | Memeriksa koneksi shader, skala dan jumlah material yang diubah atau dilewati. |
| V201 | Mengatur ambient occlusion EEVEE sesuai dukungan renderer. Jalur ringan mengandalkan penggelapan kontak tanpa ray tracing. |
| V202 | Mengatur bayangan terarah mengikuti sumber cahaya matahari aktif. |
| V203 | Mengikuti posisi Noir untuk menggelapkan area kontak pada lantai yang sesuai. |
| V204 | Menyesuaikan ukuran sumber, resolusi dan sampling bayangan. |
| V205 | Memakai subsurface scattering selektif di kepala, lilin, dedaunan dan makanan pada medium dan high. |
| V206 | Memilih maksimal satu bidang refleksi statis yang sesuai pada high. Permukaan miring atau bergerak tidak dipakai. |
| V207 | Memberi cahaya tepi Fresnel pada material tokoh utama dan subjek yang mendukung. |
| V208 | Menggunakan kembali lampu key, fill dan rim V25. Melengkapi lampu yang belum tersedia. |
| V209 | Membedakan pencahayaan interior dan eksterior berdasarkan tampilan set. |
| V210 | Mengatur matahari dan warna cahaya sesuai jam dan suasana. |
| V211 | Mengatur kabut jarak pada eksterior dan mengurangi intensitasnya ketika volume aktif. |
| V212 | Menambah hamburan volumetrik di sekitar area aksi untuk cuaca yang sesuai pada high. Volume terbatas menjaga langit dan pantulan tetap terlihat. |
| V213 | Mengendalikan ambang dan kekuatan bloom pada cahaya terang. |
| V214 | Menghitung kompensasi exposure dari pencahayaan satu beat agar stabil antar-frame. |
| V215 | Memilih transformasi tampilan dan mencatat profil yang benar-benar dipakai. |
| V216 | Menyesuaikan saturasi dan kontras berdasarkan tampilan adegan. |
| V217 | Menjaga pemisahan tokoh dengan lampu dan rim serta memeriksa area wajah Noir yang terlihat. |
| V218 | Membatasi biaya efek sesuai perangkat. Jika renderer gagal pada tingkat lebih tinggi, mencoba ulang satu tahap dengan efek ringan. |
| V219 | Mendeteksi kilatan singkat pada MP4 dengan membandingkan tiga frame, mengabaikan pergantian kamera dan kilatan terencana yang ditandai. |
| V220 | Memeriksa bukti render setiap beat, meninjau preview dan mengukur hasil MP4 setelah encoding. |

## Batas biaya dan bukti

| Tingkat | Batas material | Batas bump | Refleksi |
|---|---:|---:|---|
| quick | 6 | 1 | Lingkungan |
| low | 14 | 5 | Lingkungan |
| medium | 32 | 16 | Screen trace bila tersedia |
| high | 64 | 40 | Screen trace dan bidang planar jika cocok |

Renderer software, CPU, daya baterai dan memori sangat terbatas memicu profil efek ringan. Pada VM llvmpipe, AUTO mempertahankan profil QUICK standar dengan 540×960 untuk preview, 1080×1920 untuk final, 24 fps, satu sample, kualitas preview dan paling banyak dua jobs. Perangkat lain mengikuti hasil pemeriksaan. Konfigurasi efek lebih tinggi dapat menambah waktu dan memori. Blender tetap harus bisa merender di perangkat tersebut.

Periksa folder `bounce/clips/episode_41/` setelah setiap tahap.

1. Baca `visual220.json` untuk tahap terakhir. Periksa `budget`, `view`, `materials`, `reflection`, `volumetric` dan `warnings` per beat. Permukaan yang tidak cocok boleh dilewati. Tinjau set jika jumlah material yang diubah nol.
2. Periksa bukti per segmen di `segs/<indeks>/render_stamp.json`. Profil dan konfigurasi warna ikut menentukan apakah frame dapat dipakai ulang. Jika bukti tidak valid, render ulang tahap terkait.
3. Ikuti [inspeksi preview](../README-FINAL.md#pengawasan-produksi). Cek wajah dan siluet Noir, kontak kaki, motif baju katalog, kilau, refleksi dan perpindahan cahaya. Bukti V220 wajib pada setiap beat baru.
4. Buka `final_qc.json` bagian `v220` bersama MP4. Periksa `review`, waktu `flicker`, `dark_hero`, `flat_hero` dan jumlah frame dengan highlight terpotong. Jika sampel wajah nol, periksa posisi tokoh secara manual. Deteksi ini memberi petunjuk untuk inspeksi, bukan jaminan kualitas atau pengganti peninjauan video.

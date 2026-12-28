# Town Story · Cinematic V16–V25

Mode ini memakai karakter resmi dan kontrak produksi lama. Buat proyek baru dari direktori utama.

```sh
python make_video.py new episode_baru --script script.txt
```

Perintah ini membuat kerangka. Lengkapi lokasi, posisi pemeran, properti, aksi, penanda `key_beat` dan `story_cues` di `plan.json`. Ikuti aturan di [README-FINAL](../README-FINAL.md) untuk narasi, alignment dan pemeriksaan. Setiap produksi memakai V11 dan kesepuluh modul V16–V25. Mesin mengisi pengaturan yang tidak ditulis, termasuk pada plan buatan tangan. Angka 16–25 mengacu ke modul. Jangan mengisi `acting_version` dengan 25.

```sh
python make_video.py voice episode_baru
python make_video.py check episode_baru
python bounce/tools/studio_cine.py bounce/clips/episode_baru --storyboard
python make_video.py preview episode_baru
```

Buka `studio.html` dalam folder episode. Periksa juga `visual_review.json`, tulis `inspection.json`, selesaikan temuan dan ulangi preview bila plan berubah. Gunakan `python make_video.py final episode_baru` setelah pemeriksaan. Gunakan [AUTO V80](UNIVERSAL80.md) dengan 1080×1920 dan 24 fps. Biarkan mesin menentukan samples, kualitas dan jobs. Tinjau hasil akhir dan paket unggahan sesuai prosedur produksi.

## Kontrol

Perintah lama dengan `--cinematic` masih diterima. Semua modul sudah aktif tanpa flag itu. Produksi menolak versi lama, gaya selain `expressive`, arahan selain `crush_jumps`, modul yang dimatikan dan beat dengan `manual_direction: true`. Waiver tidak dapat mengecualikan aturan ini. Modul aktif menyesuaikan adegan, misalnya interaksi hanya terjadi ketika ada target dan waktu yang sesuai.

Untuk melanjutkan draft lama, hapus `acting_version` dan `cinematic` dari plan agar mesin memilih versi terbaru, atau tulis `"acting_version": 11` dan `"cinematic": true`. Hapus `manual_direction` dan pertahankan aksi di `do`. Jalankan ulang pemeriksaan, preview dan inspeksi. Final memerlukan bukti V25 pada setiap beat. Post dan render parsial memeriksa stamp sebelum memakai kembali segmen lama. Nama folder arsip asli dicadangkan untuk pemutaran ulang. Gunakan nama baru untuk episode baru.

| Versi dan kunci | Perilaku |
|---|---|
| V16 `life` | Napas, stres yang berangsur reda, gerak asimetris dan kebiasaan tiap pemeran. Gerak tambahan menghindari aktor dengan aksi tertulis. |
| V17 `face` | Saccade, kelopak, kedipan, ekspresi kecil, ukuran mata dan progres senyum sesuai kemampuan aset. Bentuk mulut memakai jalur fonem lama ditambah amplitudo WAV. Polly memakai shape key, Noir memakai tekstur. Aset klasik memiliki kontrol lebih terbatas. |
| V18 `body` | Antisipasi putaran, penyaringan pembalikan cepat kepala, koreksi kaki tumpu pada langkah, kompensasi panggul dan ayunan rambut. Rig R6 memiliki lengan dan kaki kaku tanpa siku dan lutut. |
| V19 `camera` | Usulan per cut diperiksa terhadap garis aksi, mata, pemeran dan properti. Jika berisiko, sudut dasar dipakai kembali. Pilih `cinema_shot` pada beat, misalnya `auto`, `push`, `reveal`, `snap`, `wide`, `low`, `high`, `track`, `handheld`, `hold`, `shoulder` atau `rack`. Perpindahan fokus membutuhkan DOF aktif. |
| V20 `lighting` | Key, fill mengikuti kamera, rim, warna lingkungan dan exposure. Pilihan `lighting` per beat meliputi `morning`, `school_day`, `sunset`, `romantic`, `mystery`, `horror`, `sad`, `comedy`, `night`, `dramatic`. Periksa clipping hasil jadi. |
| V21 `world` | Figuran merespons suara dan pemeran lain, menghindari kerumunan secara terbatas, serta mengurangi aktivitas pada beat penting. Jam koridor bergerak. Angin berlaku pada mesh terpisah dengan nama leaf, leaves, foliage atau curtain. |
| V22 `interaction` | Titik temu tangan, kontak bahu, rangkulan, respons dorongan dan tarikan, inverse kinematics untuk meraih atau memegang target dengan dua tangan. Tetap gunakan aksi bawaan untuk perpindahan tubuh, duduk, berdiri dan transfer kepemilikan barang. |
| V23 `audio` | Pan stereo mengikuti kamera dan posisi sumber saat efek dimulai, pantulan ruang, variasi sampel, transisi ambience bila diaktifkan, serta jeda dramatis. `silence` membisukan musik dan efek selama interval yang dipilih. Narasi tetap terdengar dan sinkron. |
| V24 `story` | Aturan kata kunci bahasa Inggris, sikap terhadap pasangan, respons terlambat, pengalihan perhatian, interupsi gestur otomatis dan pemilihan reaction shot. Gunakan cue eksplisit untuk makna ambigu. Sistem ini membutuhkan staging dan tidak menulis skenario lengkap. |
| V25 `qc` | Storyboard proyeksi sederhana, dashboard lokal, pengecekan PNG dan cache per segmen, catatan kinerja, perbandingan gambar, baris caption sesuai kamera akhir, pemeriksaan gerak, tumpang tindih, ekspresi dan jarak kontak. |

## Contoh pengaturan satu beat

Gabungkan dengan beat setelah narasi diukur. `w0` adalah kata pertama pada beat. Angka durasi memakai detik. Pastikan adegan cukup panjang. Semua peran harus ada di `place`.

```json
{
  "set": "school_hall",
  "place": {"hero":[0,0,0], "rex":[3,0,0], "polly":[-3,0,0], "finn":[6,0,0]},
  "lighting": "school_day",
  "direction_cue": {"who":"hero", "other":"rex", "intent":"discover", "at":"w4", "affinity":1},
  "interactions": [{"kind":"handshake", "who":"hero", "other":"rex", "at":"w2", "duration":1.0}],
  "world_events": [{"kind":"sound","at":"w4"}],
  "silence": [["w3","w4"]]
}
```

- Intent dapat berupa `listen`, `discover`, `hide`, `flee`, `challenge`, `comfort` atau `celebrate`. Nilai hubungan dibatasi dari −3 hingga 3. Untuk melanjutkan ke episode lain, masukkan isi `episode_state.json` ke field plan `episode_state`. Gunakan `reset_memory:true` pada beat untuk memulai ulang.
- Ulangi `persistent_id` pada properti di lokasi yang sama dan hilangkan `pos` dan `on` untuk mewarisi posisi terakhir. Pastikan jalur berakhir sebelum beat selesai. Identitas prop dan kapan prop harus muncul tetap ditentukan oleh penulis.
- `handshake`, `pat`, `hug`, `push` dan `pull` memakai `other`. Hindari interval interaksi bertabrakan. Jangan menambahkan aksi tertulis kepada peserta pada beat yang sama. Untuk `reach` dan `two_hands` pakai `target:[x,y,z]` atau `prop_name` sesuai nama unik properti library. Tangan dapat mengikuti jalur properti. `weight` mengatur respons beban 0–1, `width` mengatur jarak genggaman. Cek hasil di layar dan kecilkan jarak bila muncul `unreachable`.
- `world_events` dengan `kind:"sound"` memicu respons visual. Pasang bunyi melalui `sfx`. Untuk `door` atau `locker` di `school_hall`, tentukan titik gagang di dunia. Contoh pintu `[-10.55,-8.6,4.1]`. Gunakan satu event per panel. Di `interactions`, tangan mengikuti gagang. Di `world_events`, panel bergerak sendiri. Panel merupakan dekorasi dinding sehingga tidak mendukung lewat ke ruangan lain.

## Pemeriksaan dan pemulihan

- Jalankan `python tools/check_cinematic_v25.py` untuk tes offline. Tes memakai data sintetis dan tidak menggantikan alignment audio asli.
- `studio.json` dan `studio.html` menampilkan status segmen, gambar pertama tiap cut, serta timestamp peringatan. Untuk membandingkan dengan render terdahulu, jalankan `python bounce/tools/studio_cine.py bounce/clips/episode_baru --baseline PATH_RENDER_LAMA`. Nilai Δ ialah rata-rata selisih kanal RGB pada frame yang sama setelah diperkecil. Nilai tinggi hanya menunjukkan perubahan.
- Ulangi perintah render setelah interupsi. Segmen lengkap dengan stamp valid digunakan kembali. Segmen rusak atau belum lengkap dirender ulang. `--force` merender ulang semua segmen yang diminta.
- `benchmark.json` mencatat durasi dan exit code. Pasang `psutil` untuk RSS proses. VRAM memakai total penggunaan GPU sistem bila `nvidia-smi` tersedia. Metrik yang tidak tersedia bernilai null.
- QC berbasis geometri dan heuristik. Tinjau overlap, slide, jerk, expression, unreachable dan contact_frame. Kamera, siluet dan deteksi tabrakan tidak menguji setiap segitiga mesh. Periksa kontak, rambut dan keterbacaan mata pada preview dan MP4 final.

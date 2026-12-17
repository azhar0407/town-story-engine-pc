# Lima Video — paket render (17 Des 2026)

5 video Town Story siap render. Semua: Noir utama/narator, cast baru,
animasi natural, suara EN gratis edge-tts Andrew (sudah dibuat, jangan
jalankan ulang `voice`), durasi 60–70 detik, check 0 problem.

| # | Klip | Judul | Durasi | Beat |
|---|------|-------|--------|------|
| 1 | empty_chair | Never Sit in the Empty Chair | 62,0 dtk | 30 |
| 2 | last_name_spoken | The Last Name You Say Before Sleep | 64,7 dtk | 33 |
| 3 | dont_waste_lunch | Don't Waste Lunch in This Town | 60,4 dtk | 29 |
| 4 | lying_illegal | Lying Is Illegal in This Town | 66,0 dtk | 33 |
| 5 | shadow_swap | Never Step on a Shadow | 70,4 dtk | 36 |

## Syarat sebelum render
- Engine di PC sudah memakai paket perbaikan terakhir (animasi natural +
  never-blink-fix + never-blink-fix2). Kalau belum, ekstrak paket itu dulu.
- Cast baru sudah terbangun di PC (noir, polly, rex, finn, miss_hart,
  principal_cole, mom, grandma_rose). Zoe/mayor_grant tidak dipakai di
  kelima video ini.

## Cara render
1. Ekstrak zip ini menimpa folder engine
   (`D:\1. Noirblox\Luna\town-story-engine-pc`).
2. Buka PowerShell di folder engine, lalu jalankan antrean render:

```powershell
.venv\Scripts\activate
.\render_all.ps1
```

`render_all.ps1` mengecek lalu merender kelimanya berurutan,
1080×1920, samples 6, jobs 2. Perkiraan ±25 menit per video,
total ±2 jam. Render bisa dilanjutkan (resume): kalau terputus,
jalankan lagi perintah yang sama, segmen yang sudah jadi dilewati.
Hasil: `bounce\clips\<klip>\out.mp4`.

Render satu-satu juga bisa:

```powershell
python make_video.py check empty_chair
python make_video.py final empty_chair --samples 6 --jobs 2
```

## Urutan & jarak upload (target 5 sehari)
Upload package tiap video ada di folder `upload-packages\`
(judul, deskripsi, tag, komentar pin, pengaturan — tinggal tempel).
Urutan yang disarankan, hook terkuat dulu dan set bervariasi:

1. **empty_chair** — pagi (±07.00 WIB)
2. **lying_illegal** — ±10.00 WIB
3. **shadow_swap** — ±13.00 WIB
4. **last_name_spoken** — ±16.00 WIB
5. **dont_waste_lunch** — ±19.00 WIB

Jarak ±3 jam antar-upload supaya tiap Short dapat jendela distribusi
sendiri. Pakai judul rekomendasi dari upload package (bukan nama file),
set **Public**, lalu kirim link-nya ke Luna untuk dicek.

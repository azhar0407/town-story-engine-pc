# Tes Samples 24 vs 12 vs 6

Tujuan: kunci setting render tercepat untuk PC Azhar (i3-10105F, 16 GB, GTX 1050 Ti 4 GB)
sebelum render penuh Huruf S Ilegal / Santa Noir / Off Switch.

## Cara jalan
1. Salin `tes-samples.ps1` ke folder studio (yang ada `make_video.py`).
2. Pastikan paket Huruf S Ilegal sudah diekstrak (clip `letter_s_noir` ada).
3. Tutup browser/aplikasi berat lain.
4. Dari PowerShell di folder studio:

```powershell
powershell -ExecutionPolicy Bypass -File .\tes-samples.ps1
```

## Yang terjadi
- Render segment 26 (sirene di lorong sekolah), frame 15–26 saja, 1080×1920, quality final.
- Tiga kali: samples 24, 12, 6. Berurutan, satu Blender saja — aman untuk VRAM 4 GB.
- Clip asli tidak disentuh; semua output di folder `tes-samples\`.

## Hasil yang dilihat
- `tes-samples\banding-samples-24.png`, `-12.png`, `-6.png` — frame yang sama, bandingkan di layar HP/zoom 100%.
- `tes-samples\hasil.txt` — waktu tiap run. Kirim isinya ke Luna untuk hitung estimasi render penuh.

Perkiraan kasar: beberapa menit total, bukan puluhan menit.

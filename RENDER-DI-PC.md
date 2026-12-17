# Render Town Story di PC kamu

Paket ini berisi engine lengkap + staging "Santa Takes Peekers" (EN + ID) yang
sudah jadi. Di PC dengan GPU, render final 1080x1920 yang di VM Luna butuh
berjam-jam bisa selesai jauh lebih cepat.

## 1. Install 3 hal ini (sekali saja)
- Python 3.12: https://www.python.org/downloads/ (Windows: centang "Add python.exe to PATH")
- Blender 5.x: https://www.blender.org/download/ (engine menargetkan Blender 5.x;
  4.2-4.5 juga bisa, sudah ada fallback-nya)
- FFmpeg: Windows `winget install Gyan.FFmpeg` | macOS `brew install ffmpeg` | Linux `sudo apt install ffmpeg`

## 2. Setup engine (sekali saja)
Buka terminal di folder hasil ekstrak paket ini, lalu:

    python -m venv .venv
    # Windows:
    .venv\Scripts\activate
    # macOS/Linux:
    source .venv/bin/activate
    pip install -r requirements.txt faster-whisper
    python setup_check.py --fix

Lalu edit `settings.json`:
- "blender": isi path Blender di PC kamu, contoh Windows:
  "C:\\Program Files\\Blender Foundation\\Blender 5.0\\blender.exe"
  (pakai garis miring dobel, atau garis miring biasa "C:/Program Files/...")
- "render_jobs": 2 sampai 4 kalau RAM 16 GB+ dan ada GPU; 1 kalau ragu.

## 3. Tes dulu (10 detik)
    python make_video.py demo
Hasil: bounce/clips/demo/out.mp4. Kalau ini jadi, setup beres.

## 4. Render final Santa Takes Peekers 1080x1920
    python make_video.py final santa_peekers
Hasil: bounce/clips/santa_peekers/out.mp4 (1080x1920, samples 24, kualitas penuh)

Versi Indonesia: frame-nya sama, jadi setelah final EN selesai, salin folder
bounce/clips/santa_peekers/segs ke bounce/clips/santa_peekers_id/segs, lalu:
    python bounce/tools/story_render.py bounce/clips/santa_peekers_id --only-post
Hasil: bounce/clips/santa_peekers_id/out.mp4 dengan caption + suara Indonesia.

## 5. Video berikutnya
Alur normalnya tetap: Luna menulis naskah + staging + suara di sini, kamu
tinggal render final-nya di PC. Atau buat sendiri:
    python make_video.py new <nama> --text "In this town, ..."
    python make_video.py voice <nama> --target 45
    python make_video.py check <nama>
    python make_video.py preview <nama>
    python make_video.py final <nama>

## Kalau ada error
Kirim pesan error-nya ke Luna (screenshot/teks), jangan kirim password/API key.
keys.env di paket ini kosong dan memang tidak wajib diisi: suara gratis
edge-tts sudah jalan tanpa key.

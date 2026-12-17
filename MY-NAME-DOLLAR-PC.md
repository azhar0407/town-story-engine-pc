# My Name Is Worth $1 — render di PC (EN only)

Video seri Noir, 41 adegan, 65 detik, EN saja. Staging lolos check
0 problem, memakai ruang kelas baru, sfx bel/sting/gasp, musik playful,
caption kata kunci berwarna.

## Syarat
- Karakter Noir sudah dibuat di PC ini
- Paket upgrade engine 2-4 dan 5 sudah diekstrak ke folder engine
- settings.json: provider elevenlabs, voice Adam pNInz6obpgDQGcFmaJgB
- keys.env berisi ELEVENLABS_API_KEY (hanya di PC ini)

## Pasang paket
Ekstrak my-name-dollar-pack.zip ke folder engine:
bounce\clips\my_name_dollar\

## Suara Adam (ElevenLabs)
    .venv\Scripts\activate
    python make_video.py voice my_name_dollar --redo --target 65
Terminal harus menunjukkan suara dibuat dengan elevenlabs.
Kalau tertulis edge, ElevenLabs gagal dan memakai cadangan gratis.

## Render final 1080x1920
    python make_video.py final my_name_dollar
Sudah otomatis samples 6, resume segment aktif, sekitar 28 menit.
Hasil: bounce\clips\my_name_dollar\out.mp4

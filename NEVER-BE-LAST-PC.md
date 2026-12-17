# Never Be Last — render di PC (EN only)

Video seri Noir, 41 adegan, 67 detik, EN saja. Staging lolos check
0 problem, musik tense, sfx bel/sting/gasp, caption kata kunci berwarna.

## Pasang paket
Ekstrak never-be-last-pack.zip ke folder engine:
bounce\clips\never_be_last\

## Suara Adam (ElevenLabs)
    .venv\Scripts\activate
    python make_video.py voice never_be_last --redo --target 67
Terminal harus menunjukkan suara dibuat dengan elevenlabs.

## Render final 1080x1920
    python make_video.py final never_be_last
Otomatis samples 6, resume segment aktif, sekitar 29 menit.
Hasil: bounce\clips\never_be_last\out.mp4

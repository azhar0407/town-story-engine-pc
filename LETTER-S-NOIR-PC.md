# Huruf S Ilegal (Letter S Illegal) — render di PC

Video seri Noir, 41 adegan, 72 detik, EN + ID. Staging lolos check
0 problem, suara dan caption sudah jadi.

## Syarat
Karakter Noir sudah dibuat di PC ini:
    python new_character.py noir --copy-user noirlucilfer

## Pasang paket
Ekstrak letter-s-noir-pack.zip ke folder engine, sehingga ada:
bounce\clips\letter_s_noir\ dan bounce\clips\letter_s_noir_id\

## Render final EN 1080x1920 (41 segment)
Kualitas penuh:
    python make_video.py final letter_s_noir
Lebih ringan (samples 12, hampir sama di layar HP):
    python bounce\tools\story_render.py bounce\clips\letter_s_noir --res 1080x1920 --samples 12 --quality final --jobs 2
Hasil: bounce\clips\letter_s_noir\out.mp4

## Versi Indonesia (tanpa render ulang)
    Copy-Item -Recurse -Force bounce\clips\letter_s_noir\segs bounce\clips\letter_s_noir_id\segs
    python bounce\tools\story_render.py bounce\clips\letter_s_noir_id --only-post
Hasil: bounce\clips\letter_s_noir_id\out.mp4

# Speed Dial Noir — render di PC

Video seri Noir, 42 adegan, 69 detik, EN + ID. Staging lolos check
0 problem, suara dan caption sudah jadi.

## Syarat
Karakter Noir sudah dibuat di PC ini:
    python new_character.py noir --copy-user noirlucilfer

## Pasang paket
Ekstrak speed-dial-noir-pack.zip ke folder engine, sehingga ada:
bounce\clips\speed_dial_noir\ dan bounce\clips\speed_dial_noir_id\

## Render final EN 1080x1920 (42 segment)
Setting tetap hasil tes samples (3x lebih cepat, nyaris identik):
    python bounce\tools\story_render.py bounce\clips\speed_dial_noir --res 1080x1920 --samples 6 --quality final --jobs 2
Hasil: bounce\clips\speed_dial_noir\out.mp4 (sekitar 30 menit)

## Versi Indonesia (tanpa render ulang)
    Copy-Item -Recurse -Force bounce\clips\speed_dial_noir\segs bounce\clips\speed_dial_noir_id\segs
    python bounce\tools\story_render.py bounce\clips\speed_dial_noir_id --only-post
Hasil: bounce\clips\speed_dial_noir_id\out.mp4

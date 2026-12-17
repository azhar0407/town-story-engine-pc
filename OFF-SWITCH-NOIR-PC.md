# Off Switch Noir — render di PC

Video baru seri Noir, 40 adegan, 74 detik, EN + ID. Staging lolos check
0 problem, suara dan caption sudah jadi.

## Syarat
Karakter Noir sudah dibuat di PC ini:
    python new_character.py noir --copy-user noirlucilfer
(keys.env diisi sendiri, jangan kirim key lewat chat.)

## Pasang paket
Ekstrak off-switch-noir-pack.zip ke folder engine, sehingga ada:
bounce\clips\off_switch_noir\ dan bounce\clips\off_switch_noir_id\

## Render final EN (1080x1920, 40 segment, perkiraan 1,5-2 jam)
    python make_video.py final off_switch_noir
Hasil: bounce\clips\off_switch_noir\out.mp4

Tips lebih cepat: naikkan render_jobs di settings.json ke 3-4 kalau RAM 16 GB+.

## Versi Indonesia (tanpa render ulang)
    Copy-Item -Recurse -Force bounce\clips\off_switch_noir\segs bounce\clips\off_switch_noir_id\segs
    python bounce\tools\story_render.py bounce\clips\off_switch_noir_id --only-post
Hasil: bounce\clips\off_switch_noir_id\out.mp4

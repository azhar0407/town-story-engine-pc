# Perbaikan adegan uji animasi (klip tanpa narasi)

Ekstrak menimpa folder engine. Dua perbaikan:
1. audio_tools/mix.py: klip tanpa audio/vo.wav tidak lagi crash - narasi senyap
   sepanjang klip, musik/SFX tetap dimix, log jelas "silent narration track".
2. bounce/tools/story_render.py: cap cache segment kini mencatat anim_style
   (TOWN_ANIM_STYLE menimpa plan, default legacy), jadi frame legacy dan
   natural tidak pernah saling memakai cache. --force tidak perlu lagi untuk
   berganti gaya; segment otomatis dirender ulang saat gayanya beda.

## Render ulang adegan uji (tanpa --force)
```powershell
.venv\Scripts\activate
python make_video.py final anim_test_10s --samples 6 --jobs 2
Rename-Item bounce\clips\anim_test_10s\out.mp4 anim-baru.mp4
$env:TOWN_ANIM_STYLE = "legacy"
python make_video.py final anim_test_10s --samples 6 --jobs 2
Rename-Item bounce\clips\anim_test_10s\out.mp4 anim-lama.mp4
Remove-Item Env:TOWN_ANIM_STYLE
```
Catatan: kedua run merender ulang 5 segment (10 detik) - run pertama karena
cap lama belum punya anim_style dan frame di disk sekarang versi legacy,
run kedua karena gayanya berganti. Itu memang benar, bukan error.
Keberhasilan: log mix "silent narration track", lalu "done -> ...out.mp4".

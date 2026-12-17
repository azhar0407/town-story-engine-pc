# Animasi baru + adegan uji 10 detik

Ekstrak zip ini menimpa folder engine. Klip uji: `bounce/clips/anim_test_10s`
(Noir walk-stop, Rex run-turn-push, Polly celebrate, dialog close-up Noir/Polly,
walk out bersama; tanpa narasi, 10 detik, cast noir/rex/polly harus sudah terbangun
di PC ini).

## Render versi BARU (natural, dari plan)
```powershell
.venv\Scripts\activate
python make_video.py check anim_test_10s
python make_video.py final anim_test_10s --samples 6 --jobs 2 --force
Rename-Item bounce\clips\anim_test_10s\out.mp4 anim-baru.mp4
```

## Render versi LAMA (legacy, klip sama persis)
```powershell
$env:TOWN_ANIM_STYLE = "legacy"
python make_video.py final anim_test_10s --samples 6 --jobs 2 --force
Rename-Item bounce\clips\anim_test_10s\out.mp4 anim-lama.mp4
Remove-Item Env:TOWN_ANIM_STYLE
```

## Preview cepat (540x960)
```powershell
python make_video.py preview anim_test_10s --samples 6 --jobs 2 --force
```

Nilai tanpa suara, sekali tonton: versi baru harus terasa jelas lebih hidup —
jalan lebih lambat berbobot, badan bergoyang mengikuti langkah, berbalik dengan
langkah pivot bukan berputar seperti gasing, kamera medium/close sehingga akting
terlihat. Kalau belum terasa, langkah berikutnya rig siku/lutut.

# Tes quality final vs preview - 12 frame yang sama, 1080x1920 samples 6
# Jalankan dari folder studio: powershell -ExecutionPolicy Bypass -File .\tes-preview.ps1
$ErrorActionPreference = "Stop"
if (-not (Test-Path ".\make_video.py")) { Write-Host "Jalankan dari folder studio." -ForegroundColor Red; exit 1 }
if (-not (Test-Path ".\bounce\clips\letter_s_noir\story.py")) { Write-Host "Clip letter_s_noir tidak ketemu." -ForegroundColor Red; exit 1 }
python -c "import cv2" 2>$null
if ($LASTEXITCODE -ne 0) { Write-Host "cv2 tidak ada - aktifkan venv dulu: .venv\Scripts\activate" -ForegroundColor Red; exit 1 }
$env:SEG = "26"
$hasil = @()
foreach ($q in @("final","preview")) {
    $out = "tes-preview\$q"
    Write-Host "=== Quality $q (12 frame, 1080x1920, samples 6) ===" -ForegroundColor Cyan
    $t = Measure-Command {
        python bounce\run.py bounce\clips\letter_s_noir\story.py --fps 24 --res 1080x1920 --samples 6 --quality $q --frames 15-26 --sheet-only --out $out
        if ($LASTEXITCODE -ne 0) { throw "Render quality $q gagal (exit $LASTEXITCODE)" }
    }
    $detik = [math]::Round($t.TotalSeconds,1); $per = [math]::Round($t.TotalSeconds/12,2)
    Write-Host "Quality $q : $detik detik total, $per detik/frame" -ForegroundColor Green
    $hasil += "Quality $q : $detik detik total, $per detik/frame"
    Copy-Item "$out\frames\0020.png" "tes-preview\banding-$q.png" -Force
}
$hasil | Out-File "tes-preview\hasil.txt" -Encoding utf8
Write-Host "Selesai. Kirim isi tes-preview\hasil.txt dan folder tes-preview ke Luna."

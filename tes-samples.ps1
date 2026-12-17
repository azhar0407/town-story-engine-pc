# Tes samples 24 vs 12 vs 6 - Town Story Engine
# Jalankan dari folder studio (folder yang berisi make_video.py):
#   powershell -ExecutionPolicy Bypass -File .\tes-samples.ps1
#
# Yang dites: segment 26 dari letter_s_noir (adegan sirene di lorong sekolah),
# frame 15-26 (12 frame), resolusi final 1080x1920, quality final.
# Hasil: folder tes-samples\ berisi frame per samples + hasil.txt (waktu tiap run).
# Folder clip asli tidak disentuh; output tes terpisah.

$ErrorActionPreference = "Stop"

if (-not (Test-Path ".\make_video.py")) {
    Write-Host "Jalankan script ini dari folder studio (yang ada make_video.py)." -ForegroundColor Red
    exit 1
}
if (-not (Test-Path ".\bounce\clips\letter_s_noir\story.py")) {
    Write-Host "Clip letter_s_noir tidak ketemu. Ekstrak dulu paket Huruf S Ilegal ke studio." -ForegroundColor Red
    exit 1
}

$env:SEG = "26"
$hasil = @()

foreach ($s in 24, 12, 6) {
    $out = "tes-samples\s$s"
    Write-Host ""
    Write-Host "=== Samples $s (12 frame, 1080x1920) ===" -ForegroundColor Cyan
    $t = Measure-Command {
        python bounce\run.py bounce\clips\letter_s_noir\story.py --fps 24 --res 1080x1920 --samples $s --quality final --frames 15-26 --sheet-only --out $out
        if ($LASTEXITCODE -ne 0) { throw "Render samples $s gagal (exit $LASTEXITCODE)" }
    }
    $detik = [math]::Round($t.TotalSeconds, 1)
    $perFrame = [math]::Round($t.TotalSeconds / 12, 2)
    Write-Host "Samples $s : $detik detik total, $perFrame detik/frame" -ForegroundColor Green
    $hasil += "Samples $s : $detik detik total, $perFrame detik/frame"
    Copy-Item "$out\frames\0020.png" "tes-samples\banding-samples-$s.png" -Force
}

$hasil | Out-File "tes-samples\hasil.txt" -Encoding utf8
Write-Host ""
Write-Host "Selesai. Bandingkan gambarnya di folder tes-samples\ :" -ForegroundColor Cyan
Write-Host "  banding-samples-24.png / banding-samples-12.png / banding-samples-6.png"
Write-Host "Waktu tiap run ada di tes-samples\hasil.txt - kirim isinya ke Luna."
Write-Host "Catatan: tiap run termasuk waktu buka Blender + bangun scene, jadi"
Write-Host "selisih antar-samples di render penuh akan terasa lebih besar dari tes ini."

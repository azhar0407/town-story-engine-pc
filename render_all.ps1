# Antrean render 5 video Town Story — jalankan dari folder engine.
# Samples 6, jobs 2 (setting terkunci PC Azhar). Resume aman:
# jalankan ulang kalau terputus, segmen jadi dilewati.
$ErrorActionPreference = "Continue"
$py = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
$clips = @("empty_chair", "lying_illegal", "shadow_swap", "last_name_spoken", "dont_waste_lunch")
foreach ($clip in $clips) {
    Write-Host "`n=== CHECK $clip ===" -ForegroundColor Cyan
    & $py make_video.py check $clip
    if ($LASTEXITCODE -ne 0) { Write-Host "CHECK GAGAL: $clip, dilewati" -ForegroundColor Red; continue }
    Write-Host "`n=== RENDER $clip (samples 6, jobs 2) ===" -ForegroundColor Cyan
    & $py make_video.py final $clip --samples 6 --jobs 2
    if ($LASTEXITCODE -eq 0) {
        Write-Host "SELESAI: bounce\clips\$clip\out.mp4" -ForegroundColor Green
    } else {
        Write-Host "RENDER GAGAL: $clip (jalankan lagi render_all.ps1 untuk resume)" -ForegroundColor Red
    }
}
Write-Host "`nAntrean selesai. Hasil di bounce\clips\<klip>\out.mp4" -ForegroundColor Green

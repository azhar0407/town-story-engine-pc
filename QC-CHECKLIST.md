# QC checklist

- GitHub read-only: HEAD d22d4db, acting V5 default.
- Suara edge-tts en-US-AndrewNeural +30%, 144.98 detik.
- Alignment faster-whisper small word timestamps: 518/525 kata cocok persis, sisanya interpolasi urutan; caption/timing dari alignment audio, bukan perkiraan.
- Continuity dan expression continuity aktif; place eksplisit tiap beat.
- Teleport native V5 lock_path ke belakang target, variasi siklus 3.
- Story cues blushing/shock/happy/grin dengan exact_hold.
- Simulasi check lokal: 20 problem tersisa (overlap/block grup dan lost expression), turun dari 140; bukan 0. Bukti final check di PC.
- Periksa frame: occluded kuning/merah lama, teleport peak, close-up pengakuan beat 28-30, tangkap tangan beat 35.

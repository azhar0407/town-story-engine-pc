# Aturan cast Town Story

Semua agen wajib mengikuti [aturan produksi](AGENTS.md#mandatory-production-rules)
dan [prosedur pemeriksaan](README-FINAL.md#pengawasan-produksi). Baca ketiga panduan
sebelum bekerja. Periksa repositori dan visibilitas GitHub dan sebutkan versi serta commit sebelum
ide, naskah, audio, animasi, kamera, ekspresi maupun QC.

Setelah setiap upgrade mesin, ikuti [prosedur verifikasi dan push otomatis](AGENTS.md).

Ikuti [README-FINAL.md](README-FINAL.md) untuk semua video baru. Noir selalu pemeran utama
dan narator. Hanya Noir, Polly, Rex, Finn, Zoe baru, Miss Hart, Principal Cole, Mom,
Grandma Rose dan Mayor Grant yang boleh memegang peran cerita. Gunakan [V111–V160](bounce/CITY160.md)
untuk figuran dan pengikut. Semua pakaian wajib memakai atlas katalog Roblox terverifikasi.
Periksa city160.json dan sampel pakaian sebelum final. Pertahankan kumis
Principal Cole dan semua identitas visual resmi. Cast lama termasuk Milo, Mia, Jax, Nora,
Ben, Zoe lama dan semua karakter bundel lain sudah pensiun. Jangan ubah episode arsip.

Gunakan [V191–V220](bounce/VISUAL220.md) otomatis. Periksa `visual220.json`, ekspresi Noir, cahaya tepi, bayangan kaki dan kesesuaian warna pakaian katalog di preview. Tinjau peringatan `v220` pada `final_qc.json`.

Gunakan [AUTO V80](bounce/UNIVERSAL80.md) untuk produksi baru. Gunakan [Studio V81–V110](bounce/STUDIO110.md) untuk semua produksi baru. Biarkan `produce` memilih format saat membuat episode. Standar menggunakan preview 540×960 dan final 1080×1920 pada 24 fps. Pertahankan format terpilih saat melanjutkan. Tinjau `direction110.json`, `repairs110.json`, `review110.json` dan `review110-*.jpg` untuk setiap beat. Mesin memilih profil sesuai renderer aktif. QUICK untuk llvmpipe memakai 1 sample, kualitas preview dan maksimal 2 jobs. Pilih kalibrasi adaptif hanya jika diminta.

Setiap produksi wajib menjalankan [Story V36–V45](bounce/STORY45.md). Tinjau `story_report.html` sebelum dan sesudah penyelarasan audio. Gunakan [V161–V190](bounce/RETENTION190.md). Draf otomatis memulai uji 40 detik, kecuali jika data pembanding mendukung durasi lain. Tinjau `retention190.json` dan `final_qc.json` bagian `v190`. Untuk uji pendek, periksa 90–110 kata, rekaman 35–45 detik, aturan terlihat sejak frame pertama dan diucapkan dalam dua detik, pengungkapan sebelum detik 30 serta sambungan audiovisual saat diulang. Siapkan dua judul pendek dengan satu emoji per judul. Simpan data channel di luar Git. Ikuti rentang genre atau slot eksperimen bila dipilih. Pertahankan naskah manual, periksa pengulangan dan pastikan pembukaan terlihat jelas dalam tiga detik pertama.

Setiap produksi wajib memakai [World Expansion V26–V35](bounce/WORLD.md) dan [semua modul V16–V25](bounce/CINEMATIC.md) di atas V11 dengan gaya
`crush_jumps`. Biarkan mesin memilih versi otomatis dan susunan kamera untuk adegan biasa.
Periksa `world_report.json`, bagian `v35`, `v25`, `v10`, `v9`, `v8`, `v7`, `regression_v7`, temuan V6 yang diwarisi, `V10 REVIEW` dan hasil preview setiap kali memproduksi episode. Episode arsip mempertahankan versi asalnya.

Tandai setiap beat kunci dengan `key_beat: true`, hadirkan Noir, tulis narasi dari sudut
pandangnya dan jalankan `make_video.py check`. Contoh staging lama tidak mengubah aturan ini.

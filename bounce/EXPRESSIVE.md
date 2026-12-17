# Animasi expressive

Video baru otomatis menggunakan mode expressive. Pengaturan berasal dari bounce/tools/video_defaults.py. Perintah new menulisnya ke plan.json dan loader melengkapi nilai yang hilang pada rencana baru. Pilihan eksplisit dalam plan tetap berlaku. TOWN_ANIM_STYLE dapat mengganti gaya saat render. Klip yang sudah ada sebelum perubahan tetap memakai konfigurasi sebelumnya.

Gerak tubuh, napas, kedipan, profil karakter, kontinuitas posisi dan ekspresi, pelacakan look_at, gerakan rambut dan pemrosesan fonem aktif secara bawaan. Poni Rex dan Finn disesuaikan berdasarkan avatar. Gerakan spesifik tetap mengikuti aksi cerita. Face talk otomatis mengikuti audio/vo.wav jika tersedia sampai ekspresi berikutnya. Narasi biasa tidak menggerakkan semua mulut. Aksi speak eksplisit mengendalikan dialog aktor itu dalam segmen tersebut. Gunakan auto_lip_sync false untuk menonaktifkan pembacaan otomatis talk.


Gunakan `"anim_style": "expressive"` di plan.json untuk profil gerak, napas, pelacakan pandangan dan gaya jalan natural. Episode lama tetap memakai pilihan gayanya. Perbaikan waktu kedip, urutan ekspresi, wajah saat berjalan dan pemilihan aset wajah juga berlaku saat episode lama dirender ulang. Hasil lama mungkin berubah. Gunakan salinan klip saat membandingkan versi dan gunakan --force jika cache lama masih ada.

## Pengaturan plan

```json
{
  "anim_style": "expressive",
  "auto_idle": true,
  "auto_blink": true,
  "dynamic_gaze": true,
  "character_profiles": true,
  "continuity": true,
  "expression_continuity": true,
  "expression_modes": {"polly": "texture_only", "noir": "hybrid"},
  "hair_sway": {"noir": 0.13},
  "hair_lift": {"rex": 0.19},
  "profiles": {"rex": {"walk_speed": 1.08, "bounce": 1.24, "arm_swing": 1.25,
    "reaction_speed": 1.2, "head_motion": 0.95, "idle_energy": 1.08, "blink_frequency": 0.84}}
}
```

Profil bawaan memakai nama avatar noir, polly, rex, finn, miss_hart dan principal_cole. Ubah nilai per nama aktor dalam rentang 0.1 sampai 3. Gunakan hair_lift dalam stud bila poni menutup mata. Hair_sway memberi sedikit rotasi susulan pada aksesori kepala yang ditandai hair, termasuk beberapa topi. Video baru memakai hair_sway_default 0.10 dan auto_hair_fit untuk Rex dan Finn.

Continuity mewariskan posisi dan ekspresi terakhir yang dicatat plan. Matikan expression_continuity bila hanya ingin posisi. Tulis face neutral pada awal adegan baru untuk mengakhiri emosi sebelumnya. Gerak sendi tidak diwariskan antarsegmen.

## Contoh aksi di dalam do

```json
[
  {"who":"noir","do":"look_at","target":"polly","at":0,"duration":2,"track":true,"eyes_first":true},
  {"who":"noir","do":"double_blink","at":"w2"},
  {"who":"polly","do":"react","emotion":"fear","intensity":0.92,"at":0.6},
  {"who":"rex","do":"gesture","gesture":"facepalm","at":1.2},
  {"who":"polly","do":"speak","at":0.1,"dur":1.5}
]
```

- Waktu angka dihitung dalam detik. w0 berarti kata pertama. blink, double_blink, slow_blink, rapid_blink, wink dan eyes_closed mendukung dur, count dan gap. Wink menerima side left atau right. auto_blink dengan on mengatur kedipan otomatis mulai waktu tersebut. blink dengan on tetap berfungsi seperti auto_blink. Matikan auto_blink di plan untuk hitungan manual yang pasti.
- Look_at mengikuti posisi horizontal target dengan putaran kepala dan bahu. Gunakan nod untuk vertikal. Noir memakai pergeseran area mata pada tekstur, Polly memakai shape key iris, dan wajah klasik memakai posisi mata pada decal. Track false memakai arah saat perintah dimulai.
- React menerima happy, fear, angry, sad dan surprise dalam tiga tingkat intensitas atau nama ekspresi langsung. Gesture opsional memilih gestur pengganti. Daftar lengkap 34 gestur ada di core/performance.py pada GESTURES. Pacing membutuhkan ruang untuk berjalan. Hand_over dan grab_shoulder menerima target. Posisi tangan dan jarak tetap perlu dicek, terutama saat bertukar benda. Rig R6 tidak memiliki jari terpisah.
- Speak mengukur volume vo.wav 16-bit PCM di waktu adegan. Untuk berkas lain gunakan audio dan offset. Berkas terpisah perlu dicampur ke audio video seperti dalam clips/expressive_lab/assemble.py. Gunakan phonemes berupa [[0,0.1,"M"],[0.1,0.3,"AA"]] untuk label bunyi bertanda waktu atau visemes berupa [[0,0.1,"REST"],[0.1,0.3,"A"]] untuk kontrol langsung. Waktu relatif terhadap awal speak. Bentuk yang diterima REST, A, E, O, U, M, B, P, F dan V. Polly memakai derajat bukaan mulut. Gunakan transcript atau auto_phonemes untuk pemrosesan lokal dengan PocketSphinx.

## Ekspresi dan aset

Hybrid memilih kepala personal jika tersedia lalu varian wajah lokal dan aset cadangan. Texture_only menggunakan kepala asal. Character_heads meminta head.json personal untuk emosi eksplisit. Global_heads memprioritaskan kepala bersama. Kedipan atau ucapan bisa sementara menggunakan lapisan tekstur identitas. Noir dan Polly punya pemetaan khusus untuk kepala Rebellious dan Princess yang sekarang. Saat mengganti model, cek ulang UV dan bentuk mulut. Enam belas ekspresi tambahan memakai parameter alis, mata, mulut dan pipi di core/expression.py untuk wajah klasik. Kepala khusus tetap memakai pemetaan masing-masing dan beberapa ekspresi berbagi bentuk dasar. Gunakan react untuk menambah perbedaan gestur.

## Uji dari root proyek

```powershell
.venv/Scripts/python.exe bounce/tools/test_expressive.py
.venv/Scripts/python.exe bounce/tools/animation_check.py
.venv/Scripts/python.exe bounce/tools/animation_check.py expressive_lab never_blink --deep
```

Pemeriksaan biasa memvalidasi plan dan referensi ekspresi. Deep membangun data per frame dan tekstur sementara tanpa Blender. Gunakan make_video.py check untuk kamera dan tabrakan. Peringatan HOOK pada expressive_lab muncul karena pembuka sengaja menguji wajah dari dekat.

## Membuat ulang video tes 12 detik

Perintah berikut menulis ulang hanya keluaran klip tes. Suara pendek memakai hello.wav lokal. Setiap segmen memakai durasi sekitar 2.4 detik. Urutan tes adalah Noir, Polly, Rex, pelacakan dan selebrasi.

```powershell
$d = "bounce/clips/expressive_lab"
foreach ($i in 0..4) {
    $env:SEG = "$i"
    .venv/Scripts/python.exe bounce/run.py "$d/story.py" --res 432x768 --samples 4 --out "$d/segs/$i" --sheet-only
    if ($LASTEXITCODE) { throw "Render gagal" }
}
Remove-Item Env:SEG
.venv/Scripts/python.exe "$d/assemble.py"
```

Assemble menggunakan FFmpeg dan frame 432 x 768 pada 24 fps. Penghitung kedipan berasal dari waktu animasi di bake.json. Gunakan frame render untuk memeriksa visibilitas mata. Cadangan enam berkas lama berada di backup-before-expressive/bounce.


## Gesture Lab

Video clips/gesture_lab/out.mp4 memuat 34 gestur selama 55 detik dan 7 panel berisi 41 ekspresi pada Rex selama 24,5 detik. Penanda bab disertakan dalam MP4. Setiap klip memakai 24 fps. Nomor render dimulai dari 1 sedangkan direktori segs dimulai dari 0.

### Dialog otomatis

Contoh untuk suara berbahasa Inggris dalam berkas WAV PCM 16-bit.

```json
{"who":"polly","do":"speak","at":0.25,"audio":"explain.wav","transcript":"look over here"}
```

Transkrip memicu penyelarasan kata dan fonem memakai PocketSphinx lokal. Gunakan kata yang ada dalam kamus bahasa Inggris model. Tanpa transkrip, pakai "auto_phonemes":true untuk perkiraan bunyi dari audio. Pelafalan nama, ucapan bahasa Indonesia, dan musik latar dapat menurunkan akurasi. Gunakan phonemes atau visemes manual bila perlu. Pengaturan lama berbasis volume tetap tersedia. Speak menggerakkan mulut. Audio terpisah perlu ikut dicampur seperti di assemble.py.

### Kontak tangan

- Untuk write, desk adalah koordinat [x,y,z] permukaan kertas. Untuk lean_on_desk gunakan pusat meja di ketinggian permukaan. Geometri meja ditambahkan terpisah pada props.
- Hand_over dengan phone dan grab_shoulder memakai penyelesaian posisi lengan R6 pada saat bake. Tempatkan kedua aktor berhadapan pada sumbu X, dengan pemberi di kiri dunia. Contoh jarak pusat 3.68 stud untuk ponsel dan 2.38 stud untuk bahu. Perhatikan jangkauan lengan dan periksa secara visual. Gunakan contact false untuk gerakan generik.
- Kepala Princess menggerakkan iris dan mulut lewat shape key. Penyesuaian mata Finn diterapkan ke tekstur klasik ekspresif untuk menempatkan mata di tengah kacamata.

### Render ulang

Jalankan dari root proyek. build_plan.py menulis ulang plan dan timings dari definisi contoh. Lewati langkah tersebut bila sudah menyunting plan secara manual.

```powershell
$d = "bounce/clips/gesture_lab"
.venv/Scripts/python.exe "$d/build_plan.py"
.venv/Scripts/python.exe "$d/render.py"
.venv/Scripts/python.exe bounce/run.py "$d/portrait.py" --res 360x640 --samples 4 --out "$d/portraits" --sheet-only
.venv/Scripts/python.exe "$d/assemble.py"
```

Untuk mengulang gestur tertentu gunakan render.py 26 27 lalu assemble.py. Video tes memakai WAV sintetis Windows lokal dan musik yang dibuat oleh assemble.py. Backup kode tahap kedua berada di backup-before-gesture-lab/bounce.


## Penyempurnaan gestur dan uji sebelum-sesudah

Gaya expressive memakai kurva baru di core/gesture_motion.py secara bawaan. Gunakan `"gesture_polish": false` di plan untuk memakai kembali kurva lama, atau `"polish": false` pada aksi gesture atau react untuk menonaktifkan kurva tubuh baru pada satu aksi. Pengaturan per aksi tidak mematikan penyempurnaan kontak dan kedipan tingkat plan.

- Kepala, badan, lengan dominan dan lengan pendamping memakai waktu mulai, puncak dan pelepasan yang berbeda. Tidak semua gerak dilambatkan. Freeze sengaja memiliki jeda tenang dan stomp tetap memiliki titik hentakan.
- Blink manual menambahkan satu frame kelopak setengah tertutup di kedua sisi rentang waktu kedipan. Waktu tertutup penuh tetap sesuai perintah. Polly memakai shape key, sedangkan wajah klasik dan Noir memakai lapisan tekstur.
- Aksi back_away atau pull_away dengan distance meninggalkan offset posisi sampai akhir segmen. Offset ini aditif pada gerakan selanjutnya dan belum diwariskan oleh continuity. Tempatkan karakter secara eksplisit di segmen berikutnya bila diperlukan.
- Untuk write, titik desk harus berada tepat di atas permukaan kertas supaya garis tinta tidak tertutup meja. Handoff ponsel mengatur jangkauan penerima setelah pemberi mulai mengulurkan tangan.
- Gunakan --force untuk merender ulang cache klip lama ketika menilai perubahan kode. Buat salinan klip sebelum merender ulang bila ingin menyimpan keluaran lama.

Pengujian disimpan di clips/gesture_polish. Video perbandingan menggunakan frame Blender asli yang sudah disimpan di clips/gesture_lab/segs sebagai sisi kiri. Simpan folder itu agar perbandingan tetap dapat dibuat ulang. Kedua sisi menggunakan jadwal shot, durasi, karakter dan audio yang sama. Kamera otomatis dapat bergeser sedikit karena framing mengikuti pose. Galeri statis versi pertama tidak diulang.

```powershell
$d = "bounce/clips/gesture_polish"
.venv/Scripts/python.exe "$d/render.py"
.venv/Scripts/python.exe "$d/check.py"
.venv/Scripts/python.exe "$d/compare.py"
```

Untuk sebagian nomor, gunakan render.py 3 4 20. Pemeriksaan check.py --bake-only tidak memerlukan Blender. Hasil motion_metrics.json berisi dua angka untuk setiap versi, yaitu perubahan terbesar pada satu komponen rotasi sendi dalam derajat per frame dan perpindahan terbesar pusat karakter dalam stud per frame. Keduanya adalah petunjuk untuk menemukan gerakan mendadak, bukan ukuran kualitas akting.

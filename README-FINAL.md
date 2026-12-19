# Town Story — cast resmi

Setiap video baru memakai **Noir sebagai protagonis dan narator**. Cerita mengikuti keputusan
Noir dan akibatnya. Sembilan karakter lain hanya berperan sebagai pendukung. Daftar ini berlaku
juga untuk figuran dan pengikut. Tidak semua karakter harus hadir di setiap episode.

| ID aset | Karakter dan ciri yang dipertahankan |
|---|---|
| `noir` | **Noir** — wajah netral Rebellious Face with Black Eyes, topi camo, kacamata, kaos grafis, celana ungu. |
| `polly` | **Polly** — sahabat baik yang menyukai Noir. Noir tidak peka. Sering “kebetulan” membawa bekal ekstra. Wajah netral Animated Pink Sweet Anime Princess Face, cap biru muda, rambut blonde, baju biru kucing Hachiware. |
| `rex` | **Rex** — rival nakal dan sombong, rambut merah spiky, jaket varsity merah hitam. |
| `finn` | **Finn** — sahabat setia yang penakut, rambut hitam berantakan, kacamata bulat, hoodie hijau. |
| `zoe` | **Zoe baru** — gadis terpintar, bob lavender dan blazer sekolah navy. Jangan gunakan Zoe lama. |
| `miss_hart` | **Miss Hart** — guru, sanggul cokelat, cardigan krem, rok hitam panjang. |
| `principal_cole` | **Principal Cole** — kepala sekolah tegas, rambut abu-abu botak sebagian dan setelan abu-abu. Kumis abu-abu wajib selalu dipertahankan. |
| `mom` | **Mom** — ibu Noir, rambut hitam panjang, gaun apron kotak biru. |
| `grandma_rose` | **Grandma Rose** — nenek bijak, sanggul putih, cardigan dan rok ungu. |
| `mayor_grant` | **Mayor Grant** — wali kota, rambut politisi abu-abu, setelan biru tua. |

**Pensiun untuk video baru** — Milo, Mia, Jax, Nora, Ben, Zoe lama dan seluruh cast bundel
di luar sepuluh identitas resmi. Aset arsip tetap di disk untuk episode lama. Contoh lama dan
gambar lineup bundel hanya untuk referensi arsip.

## Staging

Video baru otomatis memakai [animasi V6](bounce/STORY_PIPELINE.md#acting-version-6)
dengan gaya kamera `crush_jumps`. V6 mempertahankan senyum Polly saat bicara dan saat jeda,
mengikuti tinggi lawan bicara, memvariasikan gerak tubuh dan mengatur efek suara sesuai aksi.
Biarkan `shots` kosong agar kamera otomatis memilih kapan menyorot pembicara, lawan bicara
atau keduanya. Gunakan `manual_direction: true` untuk mempertahankan koreografi manual.

Gunakan `peak_at` untuk menyelaraskan aksi dengan
kata tertentu, `story_cues` untuk ekspresi penting dan `approach`, `retreat` atau
`teleport` untuk perpindahan terhadap karakter lain. Sisakan ruang gerak di posisi awal.
Untuk `fly` dan `land`, `peak_at` menentukan waktu tiba di ketinggian tujuan. Gunakan
`flight_style: "slow"` untuk gerak lambat dan `lock_time: true` untuk mengunci waktu manual.
Tinjau peringatan `V6 REVIEW` dari `make_video.py check` dan bagian `v6` di `visual_review.json`
setelah preview. Keterbacaan wajah dihitung dari proyeksi kamera. Periksa mata, senyum,
arah pandang, kontak, volume efek suara dan tempo lelucon pada hasil preview.
Episode terdahulu tetap memakai versi masing-masing.

Gunakan `"cast": {"hero": "noir", "friend": "polly"}` dan `"narrator": "noir"`.
Jika tidak dicantumkan, hero dan narator otomatis Noir. Jangan mengubah identitas lewat alias.
Hadirkan Noir di pembuka, penutup, dan setiap beat penting. Tandai klimaks dan titik balik
dengan `"key_beat": true`. Karakter pendukung boleh tampil sendiri di sela adegan.
Durasi adegan Noir minimal menyamai tiap pemeran pendukung. Pastikan naskah memakai sudut
pandang Noir karena pemeriksaan metadata tidak dapat menilai makna narasi.

Gunakan `python make_video.py cast` untuk daftar resmi dan `python make_video.py check <nama>`
sebelum produksi. Perbaiki pesan CAST atau DIRECTION sebelum ekspor.

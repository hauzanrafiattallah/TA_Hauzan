# Analisis kesalahan IndoBERT + SupCon pada label aktual Negatif

Skenario 03 menggunakan SupCon dengan α = 0,7 tanpa warmup-decay. Pada setiap seed, data uji memuat 144 pasangan tweet–aspek berlabel konsensus Negatif, yaitu 46 pasangan distribusi dan 98 pasangan kualitas pangan. Pasangan yang sama dievaluasi pada seed 42, 123, dan 2024.

## 1. Jumlah kesalahan pada tiga seed

| Aspek | Jumlah prediksi untuk label asli Negatif | Diprediksi Netral | Diprediksi Positif |
|---|---:|---:|---:|
| Distribusi | 138 | 13 | 1 |
| Kualitas pangan | 294 | 22 | 4 |

Jumlah di atas menghitung satu prediksi per pasangan dan per seed. Pada aspek distribusi, satu-satunya prediksi Positif untuk label asli Negatif terjadi pada seed 2024.

## 2. Contoh kesalahan dan konteks tweet

Kelima pasangan tweet–aspek berikut berasal dari skenario 03 (SupCon, α = 0,7). Tanda […] menandai bagian teks bersih yang dipendekkan. Prediksi dan seed diambil dari hasil uji. Penjelasan di kolom terakhir merupakan interpretasi atas isi komentar. Pengaruh setiap frasa terhadap keputusan model belum diuji.

| Aspek dan ID | Kutipan komentar | Label asli | Prediksi salah dan seed | Dasar pembacaan label Negatif | Kemungkinan alasan prediksi model |
|---|---|---|---|---|---|
| Distribusi · `pair_002921` | “program mbg punya niat baik untuk tingkatkan gizi anak […] tapi laporan dari jppi dan media catat ribuan kasus keracunan sejak 2025 karena masalah higiene rantai pasok dan pengawasan lemah saran lakukan audit” | Negatif | Netral (seed 42, 123, 2024) | “Pengawasan lemah” dan seruan audit mengkritik pengelolaan rantai pasok. | **Netral:** dukungan pada pembuka (“punya niat baik”) disusul gaya pelaporan (“laporan dari jppi dan media”). Jika peralihan setelah “tapi” terlewat, tweet dapat terbaca sebagai rangkuman dua pandangan. |
| Kualitas pangan · `pair_000912` | “kalau mbg mau lanjut harus diperbaiki sistemnya […] kalau tidak profesional ya tidak higienis […] bakteri bisa dari mana saja” | Negatif | Netral (seed 42, 123, 2024) | “Harus diperbaiki” menyatakan ketidakpuasan terhadap cara makanan ditangani. | **Netral:** susunan “kalau tidak profesional” dan penjelasan “bakteri bisa dari mana saja” menyerupai nasihat umum tentang kebersihan. Kritiknya terletak pada hubungan antara penjelasan itu dan tuntutan perbaikan di awal. |
| Kualitas pangan · `pair_006140` | “mbg makin ngawur saja menunya somay kata gua mah stop saja nih program buang buang anggaran” | Negatif | Netral (seed 123, 2024) | Kata “ngawur” langsung menilai menu, lalu penulis menyerukan penghentian program. | **Netral:** “menunya somay” sendiri hanya menyebut hidangan. Jika “ngawur” dibaca sebagai kritik umum terhadap program, terutama karena penutupnya membahas anggaran, penilaian negatif terhadap menu bisa terlewat. |
| Kualitas pangan · `pair_006122` | “hebatnya program mbg alih2 berikan makan bergizi dan menghasilkan anak2 cerdas yang ada para siswa banyak keracunan […] bgn amp pemerintah klaim berhasil” | Negatif | Netral (seed 42), Positif (seed 2024) | “Alih2” mempertentangkan tujuan program dengan laporan siswa keracunan. Pertentangan ini mengubah “hebatnya” menjadi sindiran. | **Netral:** bagian tentang siswa dan klaim pemerintah dapat terbaca sebagai penyampaian laporan. **Positif:** jika dibaca harfiah, “hebatnya”, “makan bergizi”, dan “anak2 cerdas” terdengar seperti pujian. Makna sindiran baru jelas ketika pembuka dibaca bersama akibat yang disebut penulis. |
| Distribusi · `pair_006121` | “hebatnya program mbg […] yang ada para siswa banyak keracunan dan hal tsb juga terjadi di beberapa daerah […] bgn amp pemerintah klaim berhasil” | Negatif | Netral (seed 42), Positif (seed 2024) | Tweet mengecam kejadian yang dilaporkan di berbagai daerah. Konsensus memberi label Negatif untuk distribusi, meski teks lebih tegas membahas keamanan pangan. | **Netral:** “terjadi di beberapa daerah” menyebut lokasi tanpa merinci masalah penyaluran. **Positif:** “hebatnya program mbg” dan “klaim berhasil” dapat terbaca sebagai penilaian positif terhadap pelaksanaan program jika nada sindiran dan sumber klaim terlewat. |

Kelima pasangan mewakili empat tweet. Pasangan `pair_006121` dan `pair_006122` adalah satu tweet yang dinilai pada dua aspek. Pada seed 2024, keduanya diprediksi Positif. Bukti sindiran paling jelas terdapat pada aspek kualitas pangan karena penulis secara langsung menyebut siswa yang keracunan. [Prediksi uji SupCon](03-indobert-supcon-no-warmup-v2/test_predictions_full.csv)


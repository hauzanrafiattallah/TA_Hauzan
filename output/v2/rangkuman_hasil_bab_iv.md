# Rangkuman sementara hasil eksperimen IndoBERT untuk analisis sentimen MBG

Dari tiga skenario yang sudah dievaluasi, IndoBERT dengan SupCon (α = 0,7) memperoleh rerata Macro F1 uji tertinggi, yaitu **0,9404**, dan Silhouette Score backbone tertinggi, yaitu **0,6647**. Hasil skenario 04, yang menggabungkan SupCon dan linear warmup-decay, masih menunggu keluaran eksperimen.

## 1. Pemilihan konfigurasi berdasarkan data validasi

Konfigurasi dipilih berdasarkan rerata Macro F1 validasi tertinggi dari seed 42, 123, dan 2024. Setiap nilai setelah tanda ± merupakan simpangan baku sampel antarseed. Baseline menggunakan satu konfigurasi dengan Macro F1 validasi **0,9433 ± 0,0147**.

| Skenario | Kandidat | Macro F1 validasi (rerata ± SD) |
|---|---|---:|
| 02 · Warmup-decay | Warmup 5% | 0,9490 ± 0,0039 |
| 02 · Warmup-decay | Warmup 10% | 0,9477 ± 0,0058 |
| 02 · Warmup-decay | **Warmup 15% (terpilih)** | **0,9497 ± 0,0031** |
| 03 · SupCon | α = 0,3 | 0,9447 ± 0,0073 |
| 03 · SupCon | α = 0,5 | 0,9450 ± 0,0021 |
| 03 · SupCon | **α = 0,7 (terpilih)** | **0,9482 ± 0,0054** |

Pada skenario 02, warmup 15% mengungguli kandidat terdekat, warmup 5%, sebesar 0,00064 dan memiliki SD terkecil. Pada skenario 03, α = 0,7 mengungguli α = 0,5 sebesar 0,00323. Kedua selisih dihitung sebelum pembulatan. [Validasi baseline](01_baseline_indobert_ce/validation_grid_summary.csv) · [Validasi warmup-decay](02-indobert-ce-warmup-decay-v2/validation_grid_summary.csv) · [Validasi SupCon](03-indobert-supcon-no-warmup-v2/validation_grid_summary.csv)

## 2. Kinerja klasifikasi dan kualitas representasi pada data uji

Setiap checkpoint terpilih dievaluasi pada 1.000 pasangan tweet–aspek uji yang sama. Macro F1 merangkum F1 ketiga kelas sentimen dengan bobot yang sama. Silhouette Score dihitung menggunakan label sentimen aktual pada embedding token [CLS] backbone IndoBERT berdimensi 768.

| Skenario | Konfigurasi | Macro F1 uji (rerata ± SD) | Silhouette Score backbone (rerata ± SD) |
|---|---|---:|---:|
| 01 · Baseline | Cross-entropy berbobot | 0,9334 ± 0,0099 | 0,4313 ± 0,0681 |
| 02 · Warmup-decay | Warmup 15% | 0,9325 ± 0,0055 | 0,3610 ± 0,0352 |
| 03 · SupCon | α = 0,7 | **0,9404 ± 0,0058** | **0,6647 ± 0,0161** |
| 04 · SupCon + warmup-decay | Menunggu hasil seleksi | — | — |

Dibandingkan baseline, rerata Macro F1 uji SupCon lebih tinggi 0,0070, sedangkan warmup-decay lebih rendah 0,0009. Pada ketiga skenario ini, urutan rerata Silhouette Score juga mengikuti urutan Macro F1 uji. Perbandingan ini bersifat deskriptif. Uji signifikansi model usulan terhadap setiap pembanding memerlukan skor uji per seed dari skenario 04. [Metrik uji baseline](01_baseline_indobert_ce/metrics/final_overall_per_seed.csv) · [Metrik uji warmup-decay](02-indobert-ce-warmup-decay-v2/final_overall_per_seed.csv) · [Metrik uji SupCon](03-indobert-supcon-no-warmup-v2/final_overall_per_seed.csv)

## 3. Analisis kesalahan pada label aktual Negatif

Pada seed 42 terdapat 144 pasangan tweet–aspek uji berlabel aktual Negatif, terdiri dari 46 pasangan aspek distribusi dan 98 pasangan aspek kualitas pangan. Baseline salah mengklasifikasikan 11 dari 144 pasangan, warmup-decay 15 pasangan, dan SupCon 13 pasangan. Tabel berikut mengambil tiga contoh dari skenario 03 pada seed 42. Tanda […] menunjukkan bagian teks bersih yang dipendekkan. [Kesalahan baseline](01_baseline_indobert_ce/negative_actual_errors_only.csv) · [Kesalahan warmup-decay](02-indobert-ce-warmup-decay-v2/negative_actual_errors_only.csv) · [Kesalahan SupCon](03-indobert-supcon-no-warmup-v2/negative_actual_errors_only.csv)

| ID pasangan | Aspek | Kutipan teks uji | Label asli | Prediksi |
|---|---|---|---|---|
| pair_002921 | Distribusi | “program mbg punya niat baik untuk tingkatkan gizi anak […] tapi laporan dari jppi dan media catat ribuan kasus keracunan sejak 2025 karena masalah higiene rantai pasok dan pengawasan lemah” | Negatif | Netral |
| pair_006122 | Kualitas pangan | “hebatnya program mbg alih2 berikan makan bergizi dan menghasilkan anak2 cerdas yang ada para siswa banyak keracunan […]” | Negatif | Netral |
| pair_000912 | Kualitas pangan | “kalau mbg mau lanjut harus diperbaiki sistemnya […] kalau tidak profesional ya tidak higienis […] bakteri bisa dari mana saja” | Negatif | Netral |

- **Penilaian berbeda dalam satu tweet (pair_002921).** Penulis mendukung tujuan program pada awal kalimat, lalu mengkritik higiene rantai pasok dan lemahnya pengawasan. Ketiga skenario pada seed 42 memprediksi Netral untuk distribusi. Untuk aspek kualitas pangan pada tweet yang sama (pair_002922), ketiganya memprediksi Negatif sesuai label konsensus.
- **Sindiran tentang keamanan pangan (pair_006122).** Kata “hebatnya” terdengar seperti pujian jika dibaca sendiri. Ungkapan “alih2” mengarahkan pembaca pada pertentangan antara tujuan pemberian makanan bergizi dan laporan siswa mengalami keracunan. Ketiga skenario pada seed 42 memprediksi Netral untuk pasangan ini.
- **Kritik melalui peringatan bersyarat (pair_000912).** Penulis menyatakan sistem perlu diperbaiki, lalu menggunakan kata “kalau” untuk menjelaskan risiko kebersihan saat menyiapkan makanan. Pada seed 42, baseline dan warmup-decay mengenali sentimen Negatif, sedangkan SupCon memprediksi Netral.

### Pilihan contoh per aspek dan jenis kesalahan

Keempat baris berikut berasal dari skenario 03 (SupCon, α = 0,7) dan berlabel konsensus **Negatif**. Tabel memakai seed 42 untuk contoh prediksi Netral dan seed 2024 untuk contoh prediksi Positif. Dari seluruh hasil skenario 01–03 yang diperiksa, hanya satu pasangan aspek distribusi yang pernah diprediksi Positif saat label aktualnya Negatif, yaitu pair_006121 pada skenario 03, seed 2024.

| Aspek | Label asli | Prediksi | Seed | ID pasangan | Kutipan teks uji | Interpretasi |
|---|---|---|---:|---|---|---|
| Distribusi | Negatif | Netral | 42 | pair_002921 | “program mbg punya niat baik […] tapi laporan dari jppi dan media catat ribuan kasus keracunan sejak 2025 karena masalah higiene rantai pasok dan pengawasan lemah saran lakukan audit” | Penulis mendukung tujuan program, lalu secara khusus mengkritik rantai pasok dan pengawasan. Bagian setelah “tapi” menentukan arah penilaian terhadap distribusi. |
| Distribusi | Negatif | Positif | 2024 | pair_006121 | “hebatnya program mbg […] para siswa banyak keracunan dan hal tsb juga terjadi di beberapa daerah […]” | Penulis menyindir klaim keberhasilan program dan menyebut kejadian di beberapa daerah. Kaitannya dengan distribusi bersifat tidak langsung. Teks tidak menyebut keterlambatan pengiriman atau ketimpangan penyaluran. |
| Kualitas pangan | Negatif | Netral | 42 | pair_000912 | “kalau mbg mau lanjut harus diperbaiki sistemnya […] kalau tidak profesional ya tidak higienis […] bakteri bisa dari mana saja” | Penulis menyampaikan kritik terhadap kebersihan penanganan makanan dalam bentuk saran dan peringatan bersyarat. Frasa “harus diperbaiki” memperjelas sikap penulis. |
| Kualitas pangan | Negatif | Positif | 2024 | pair_006122 | “hebatnya program mbg alih2 berikan makan bergizi dan menghasilkan anak2 cerdas yang ada para siswa banyak keracunan […]” | Kata “hebatnya” tampak seperti pujian jika dibaca sendiri. Frasa “alih2” dan penyebutan siswa yang keracunan memperjelas sindiran terhadap keamanan makanan. |

**Pair_006121 dan pair_006122 merupakan satu tweet yang dinilai untuk dua aspek.** Jadi, empat baris tabel mewakili tiga tweet. Pada seed 2024, SupCon memprediksi Positif untuk kedua aspek tweet tersebut. Pada seed 42, prediksinya Netral untuk keduanya. Kritik terhadap keamanan pangan tampak langsung pada kata “keracunan”, sedangkan penilaian terhadap distribusi lebih sulit ditentukan dari teks. [Prediksi SupCon seed 42](03-indobert-supcon-no-warmup-v2/final_test_predictions_seed_42.csv) · [Prediksi SupCon seed 2024](03-indobert-supcon-no-warmup-v2/final_test_predictions_seed_2024.csv)

Dua kasus tambahan memperlihatkan jenis ambiguitas yang berbeda.

- **Distribusi, Negatif → Netral (pair_000371).** Teks lengkapnya berbunyi “196 warga gemolong keracunan makanan program mbg dprd sragen desak evaluasi total”. Seluruh sembilan prediksi dari tiga skenario dan tiga seed menghasilkan Netral untuk aspek distribusi. Teks berbentuk judul berita dan memuat desakan evaluasi, tetapi tidak merinci persoalan penyaluran. Kasus ini cocok untuk membahas kesulitan menentukan sasaran kritik.
- **Kualitas pangan, Negatif → Positif (pair_000240).** Pada seed 42, baseline dan SupCon memprediksi Positif untuk kutipan “dengan program mbg kita dapat bersama sama perbaiki persoalan gizi buruk”. “Gizi buruk” merujuk pada masalah yang hendak diatasi, sedangkan sikap penulis terhadap program terdengar mendukung. Kasus ini cocok untuk membahas ambiguitas label konsensus. Untuk membahas kegagalan mengenali sindiran negatif, pair_006122 memberikan bukti tekstual yang lebih jelas.

Contoh di atas berasal dari tiga skenario yang tersedia dalam [notebook hasil eksperimen](../../notebook/hasil_run/). Untuk melengkapi Bab IV, hasil skenario 04 diperlukan bagi tabel sembilan kombinasi α dan warmup, evaluasi uji, uji signifikansi, serta pemilihan contoh kesalahan model usulan.

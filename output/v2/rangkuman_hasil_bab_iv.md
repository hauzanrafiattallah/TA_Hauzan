# Rangkuman hasil eksperimen IndoBERT untuk analisis sentimen MBG

Dari empat skenario yang dievaluasi, IndoBERT dengan SupCon (α = 0,7) memperoleh rerata Macro F1 uji tertinggi, yaitu **0,9404**, dan Silhouette Score backbone tertinggi, yaitu **0,6647**. Model usulan (skenario 04) menempati peringkat kedua pada kedua metrik, dengan Macro F1 uji **0,9342** dan Silhouette Score backbone **0,5580**. [Output notebook skenario 04](../../notebook/hasil_run/04-indobert-supcon-warmup-decay-v2.ipynb)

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

### Pemilihan kombinasi alpha dan warmup pada skenario 04

| Alpha SupCon | Warmup 5% | Warmup 10% | Warmup 15% |
|---|---:|---:|---:|
| 0,3 | **0,9500 ± 0,0052** | 0,9456 ± 0,0033 | 0,9437 ± 0,0036 |
| 0,5 | 0,9484 ± 0,0018 | 0,9450 ± 0,0058 | 0,9471 ± 0,0032 |
| 0,7 | 0,9494 ± 0,0022 | 0,9418 ± 0,0042 | 0,9427 ± 0,0023 |

Warmup 5% menghasilkan rerata Macro F1 validasi tertinggi untuk setiap alpha. Kombinasi terpilih (α = 0,3, warmup 5%) unggul 0,00063 atas kandidat terdekat (α = 0,7, warmup 5%). Ketiga checkpoint konfigurasi terpilih berasal dari epoch 3. [Output notebook skenario 04](../../notebook/hasil_run/04-indobert-supcon-warmup-decay-v2.ipynb)

## 2. Kinerja klasifikasi dan kualitas representasi pada data uji

Setiap checkpoint terpilih dievaluasi pada 1.000 pasangan tweet–aspek uji yang sama. Macro F1 merangkum F1 ketiga kelas sentimen dengan bobot yang sama. Silhouette Score dihitung menggunakan label sentimen aktual pada embedding token [CLS] backbone IndoBERT berdimensi 768.

| Skenario | Konfigurasi | Macro F1 uji (rerata ± SD) | Silhouette Score backbone (rerata ± SD) |
|---|---|---:|---:|
| 01 · Baseline | Cross-entropy berbobot | 0,9334 ± 0,0099 | 0,4313 ± 0,0681 |
| 02 · Warmup-decay | Warmup 15% | 0,9325 ± 0,0055 | 0,3610 ± 0,0352 |
| 03 · SupCon | α = 0,7 | **0,9404 ± 0,0058** | **0,6647 ± 0,0161** |
| 04 · SupCon + warmup-decay | α = 0,3 dan warmup 5% | 0,9342 ± 0,0064 | 0,5580 ± 0,0077 |

Dibandingkan baseline, rerata Macro F1 uji SupCon lebih tinggi 0,0070, sedangkan warmup-decay lebih rendah 0,0009. Model usulan memperoleh Macro F1 uji 0,0062 lebih rendah daripada SupCon. Kedua skenario menggunakan alpha terpilih yang berbeda (0,3 dan 0,7), sehingga selisih tersebut juga mencerminkan perbedaan konfigurasi. [Metrik uji baseline](01_baseline_indobert_ce/metrics/final_overall_per_seed.csv) · [Metrik uji warmup-decay](02-indobert-ce-warmup-decay-v2/final_overall_per_seed.csv) · [Metrik uji SupCon](03-indobert-supcon-no-warmup-v2/final_overall_per_seed.csv)

### Perbandingan Silhouette Score pada projection head SupCon

Tabel berikut membandingkan pemisahan kelas sentimen pada data uji menggunakan embedding projection head 128 dimensi dari konfigurasi terpilih masing-masing skenario.

| Skenario | Seed 42 | Seed 123 | Seed 2024 | Rerata ± SD |
|---|---:|---:|---:|---:|
| 03 · SupCon (α = 0,7) | 0,7717 | 0,7686 | 0,7886 | **0,7763 ± 0,0108** |
| 04 · SupCon + warmup-decay (α = 0,3, warmup 5%) | 0,7123 | 0,7060 | 0,7221 | 0,7135 ± 0,0081 |

Skenario 03 memperoleh Silhouette Score lebih tinggi pada ketiga seed, dengan selisih rerata 0,0629 (dihitung sebelum skor tiap skenario dibulatkan). Hasil ini menunjukkan pemisahan kelas sentimen yang lebih baik pada ruang proyeksi skenario 03 menurut metrik silhouette. Perbandingan ini mencakup perbedaan nilai α dan penggunaan scheduler. [Metrik uji SupCon](03-indobert-supcon-no-warmup-v2/final_overall_per_seed.csv) · [Output model usulan](../../notebook/hasil_run/04-indobert-supcon-warmup-decay-v2.ipynb)

### Skor model usulan per seed dan uji berpasangan

| Seed | Macro F1 uji | Silhouette backbone | Silhouette projection head |
|---:|---:|---:|---:|
| 42 | 0,938589 | 0,561950 | 0,712262 |
| 123 | 0,926882 | 0,549121 | 0,706038 |
| 2024 | 0,937268 | 0,563064 | 0,722059 |

Perbandingan berikut dihitung dari selisih Macro F1 uji model usulan dikurangi pembanding pada seed yang sama. Skor skenario 04 tersedia hingga enam desimal dalam output notebook. Kedua uji menggunakan hipotesis dua sisi.

| Pembanding | Rerata selisih | t (df = 2) | p uji t berpasangan | p Wilcoxon eksak |
|---|---:|---:|---:|---:|
| 01 · Baseline | +0,0009 | 0,127 | 0,910 | 1,000 |
| 02 · Warmup-decay | +0,0018 | 0,285 | 0,802 | 0,750 |
| 03 · SupCon | −0,0062 | −1,825 | 0,210 | 0,500 |

Seluruh nilai p melebihi 0,05. Dengan tiga seed, kemampuan uji untuk mendeteksi perbedaan terbatas.

## 3. Analisis kesalahan model usulan pada label aktual Negatif

Dari 144 pasangan aktual Negatif per seed, model usulan salah pada 12 pasangan untuk seed 42 (11 Netral, 1 Positif), 12 untuk seed 123 (12 Netral), dan 10 untuk seed 2024 (9 Netral, 1 Positif). Tabel merangkum jumlah prediksi antarseed dan persentase terhadap support aspek masing-masing.

| Aspek | Support per seed | Rerata diprediksi Netral | Rerata diprediksi Positif |
|---|---:|---:|---:|
| Distribusi | 46 | 3,33 (7,25%) | 0 (0%) |
| Kualitas pangan | 98 | 7,33 (7,48%) | 0,67 (0,68%) |

Contoh berikut diambil dari tabel kesalahan pada seed 42 dalam notebook. Tanda […] menunjukkan kutipan yang dipendekkan.

| ID pasangan | Aspek | Kutipan teks uji | Label asli | Prediksi | Interpretasi |
|---|---|---|---|---|---|
| pair_002921 | Distribusi | “program mbg punya niat baik […] karena masalah higiene rantai pasok dan pengawasan lemah saran lakukan audit” | Negatif | Netral | Dukungan pada tujuan program diikuti kritik terhadap rantai pasok dan pengawasan. |
| pair_006122 | Kualitas pangan | “hebatnya program mbg alih2 berikan makan bergizi dan menghasilkan anak2 cerdas yang ada para siswa banyak keracunan […]” | Negatif | Netral | Penyebutan keracunan membalik makna pujian pada pembuka dan memperjelas sindiran. |
| pair_006140 | Kualitas pangan | “mbg makin ngawur saja menunya somay kata gua mah stop saja nih program buang buang anggaran” | Negatif | Netral | “makin ngawur” menilai menu secara langsung. Kritik kemudian meluas ke penggunaan anggaran. |
| pair_003362 | Kualitas pangan | “[…] memprioritaskan pangan lokal sehingga tidak hanya mendukung kesehatan masyarakat namun juga kelestarian lingkungan lanjutkan mbg keren” | Negatif | Positif | Dukungan eksplisit pada penutup membuat prediksi Positif dapat dipahami, meskipun berbeda dari label konsensus. |

Seluruh kesalahan distribusi berujung pada prediksi Netral di ketiga seed. Dua prediksi Positif yang keliru untuk label aktual Negatif sama-sama terjadi pada aspek kualitas pangan. [Output notebook skenario 04](../../notebook/hasil_run/04-indobert-supcon-warmup-decay-v2.ipynb)

## 4. Contoh pembanding dari skenario 01–03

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

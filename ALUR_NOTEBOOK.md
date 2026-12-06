# Alur kerja notebook penelitian sentimen Program Makan Bergizi Gratis

Penelitian dimulai dari **5.000 tweet**. Setiap tweet dinilai dari dua aspek, yaitu distribusi dan kualitas pangan, sehingga terbentuk **10.000 pasangan tweet–aspek**. Satu pasangan memiliki satu label sentimen. Karena itu, sebuah tweet dapat bernilai Positif untuk kualitas pangan dan Negatif untuk distribusi.

## Diagram alur notebook

```mermaid
flowchart TD
    R["absa_raw_unlabeled.csv<br/>5.000 tweet mentah"]
    R --> E["eda_raw_mbg.ipynb"]
    E --> G["Grafik EDA<br/>Panjang tweet, slang, word cloud"]
    A["absa_experiment_1.csv, _2.csv, _3.csv<br/>Suara tiga anotator"]
    A --> K["00-fleiss-kappa-calculation.ipynb"]
    K --> H["Tabel kesepakatan anotator"]
    R --> P["preprocessing_absa_mbg.ipynb"]
    A --> P
    P --> D["absa_experiment_final_v2_resplit.csv<br/>Teks bersih, label mayoritas, split"]
    D --> T["Notebook v2 01–04<br/>Pelatihan dan evaluasi empat skenario"]
    T --> F["test_predictions_full.csv<br/>Satu file prediksi uji per skenario"]
    F --> U["05-uji-signifikansi-v2.ipynb"]
    U --> V["Tabel uji t berpasangan<br/>Enam perbandingan Macro F1"]
```

EDA dan preprocessing sama-sama membaca CSV mentah. EDA menghasilkan grafik untuk Bab III, sedangkan preprocessing menggabungkan teks yang dibersihkan dengan suara anotator untuk membentuk dataset pelatihan.

## 1. Mengenali data mentah

Mulai dari kolom `raw_text` di [dataset tanpa label](final_dataset/absa_raw_unlabeled.csv). Pada tahap ini, satu baris mewakili satu tweet. [Notebook EDA](notebook/eda_raw_mbg.ipynb) memeriksa nilai kosong, teks berulang, panjang tweet, URL, mention, hashtag, slang, dan kata penanda kedua aspek. Kata penanda membantu menggambarkan topik percakapan sebelum anotator menilai sentimennya.

Khusus untuk word cloud dan tabel frekuensi pendampingnya, notebook memakai kolom `clean_text` yang sudah tersedia di CSV mentah. Penyaringan kata umum dan nama akun hanya berlaku untuk visualisasi ini. Di bagian akhir EDA, tabel bulanan memakai data yang sudah diringkas. Cakupannya 3.674 tweet bertanggal UTC atau 7.348 pasangan, dan tabel sentimen bulanan sudah menggunakan label final.

## 2. Memeriksa kesepakatan tiga anotator

Ketiga anotator menilai 10.000 pasangan yang sama dengan pilihan Negatif, Netral, dan Positif. [Notebook 00](notebook/00-fleiss-kappa-calculation.ipynb) membaca [suara anotator 1](final_dataset/absa_experiment_1.csv), [anotator 2](final_dataset/absa_experiment_2.csv), dan [anotator 3](final_dataset/absa_experiment_3.csv). Suara disejajarkan berdasarkan `pair_id`, lalu kecocokan aspek diperiksa agar tiga suara benar-benar merujuk pada pasangan yang sama.

Fleiss’ κ mengukur kesepakatan ketiga anotator sebelum konsensus, sedangkan Cohen’s κ dihitung untuk tiap pasangan anotator. Keduanya dilihat secara keseluruhan dan per aspek. Dari 10.000 pasangan, 8.500 memperoleh tiga suara yang sama dan 1.500 memperoleh mayoritas dua lawan satu. Fleiss’ κ keseluruhan mencapai 0,8325.

## 3. Membersihkan teks dan membentuk dataset final

[Notebook preprocessing](notebook/preprocessing_absa_mbg.ipynb) membaca kembali tweet mentah dan tiga berkas anotasi. Notebook ini membangun ulang `clean_text` dari `raw_text`, menyatukannya dengan aspek, lalu menetapkan label mayoritas per `pair_id`.

Contoh berikut berasal dari tweet dengan `source_row_id` 35.

| Bentuk data | Isi |
|---|---|
| Teks mentah | `@uknowmefi 11 12 sama junjungan gemoynya yg liat murid keracunan mbg cuma angka🙄` |
| Teks bersih | `uknowmefi 11 12 sama junjungan gemoynya yang liat murid keracunan mbg cuma angka` |
| Pasangan pertama | `pair_000071` · distribusi · Negatif |
| Pasangan kedua | `pair_000072` · kualitas pangan · Negatif |

Pada contoh ini, simbol @ dan emoji hilang, nama akun tetap terbaca, dan *yg* menjadi *yang*. Secara umum, preprocessing juga mengubah huruf menjadi kecil, membuang URL dan karakter non-ASCII, serta mempertahankan isi hashtag setelah tanda pagar dihapus. Dataset final menyimpan teks mentah dan teks bersih agar keduanya dapat ditelusuri kembali.

Notebook yang sama menyusun split dengan menjaga seluruh anggota `tweet_group_id` dalam satu bagian. Tweet dengan teks bersih identik dan tiga pasangan tweet nyaris identik yang telah diperiksa juga ditempatkan bersama. Hasilnya adalah [dataset final v2](final_dataset/absa_experiment_final_v2_resplit.csv) dengan **8.000 pasangan latih, 1.000 validasi, dan 1.000 uji**.

## 4. Melatih dan memilih model pada empat skenario

Keempat notebook v2 membaca dataset final v2. Tokenizer IndoBERT menerima `clean_text` dan `aspect_text` sebagai pasangan masukan. Dengan demikian, model membaca tweet bersama aspek yang sedang dinilai. Bobot kelas untuk *cross-entropy* (CE) dihitung dari label data latih. Ketiga seed pelatihan (42, 123, dan 2024) memakai anggota split yang sama.

| Notebook | Prosedur yang dibandingkan | Jumlah pelatihan |
|---|---|---:|
| [01 · Baseline](notebook/v2/01-baseline-indobert-v2.ipynb) | CE berbobot | 3 |
| [02 · Warmup-decay](notebook/v2/02-indobert-ce-warmup-decay-v2.ipynb) | CE berbobot dengan scheduler dan rasio warmup 5%, 10%, atau 15% | 9 |
| [03 · SupCon](notebook/v2/03-indobert-supcon-no-warmup-v2.ipynb) | CE berbobot dipadukan dengan supervised contrastive loss (SupCon), dengan bobot α sebesar 0,3, 0,5, atau 0,7 | 9 |
| [04 · Model usulan](notebook/v2/04-indobert-supcon-warmup-decay-v2.ipynb) | Kombinasi tiga nilai α SupCon dan tiga rasio warmup | 27 |

Untuk setiap konfigurasi dan seed, notebook menyimpan checkpoint pada epoch dengan **Macro F1 validasi tertinggi**. Setelah semua kandidat selesai, satu konfigurasi dipilih per skenario berdasarkan rerata Macro F1 validasi tertinggi dari tiga seed. Jika seri, prioritasnya adalah simpangan baku sampel terkecil, kemudian α terkecil dan rasio warmup terkecil jika berlaku.

## 5. Mengevaluasi checkpoint terpilih

Evaluasi uji berlangsung di masing-masing notebook 01–04. Tiga checkpoint dari konfigurasi terpilih memprediksi **1.000 pasangan uji yang sama**. Macro F1 adalah rerata F1 kelas Negatif, Netral, dan Positif. Bab IV melaporkan rerata dan simpangan baku sampel dari tiga skor Macro F1 uji per skenario.

Untuk melihat letak perbedaan model, hasil juga dirinci melalui F1 tiap kelas beserta jumlah contoh aktualnya (*support*), Macro F1 tiap aspek, dan confusion matrix. Silhouette mengukur pemisahan kelas sentimen pada embedding [CLS] IndoBERT 768 dimensi. Skenario 03 dan 04 juga mengevaluasi embedding SupCon 128 dimensi. Grafik UMAP menggunakan seed 42 sebagai visualisasi representatif.

Setiap folder skenario di [arsip hasil v2](output/v2/) memuat `test_predictions_full.csv` dengan 3.000 baris, yaitu 1.000 pasangan yang masing-masing diprediksi pada tiga seed. Kolom `pair_id` dan `seed` menghubungkan prediksi untuk kasus yang sama antarskenario. Jika menjalankan ulang eksperimen, letakkan hasil keempat skenario di folder yang dibaca notebook 05. Lokasi keluaran pelatihan lokal dan Kaggle dijelaskan di [panduan eksekusi v2](notebook/v2/README.md).

## 6. Menguji signifikansi perbedaan Macro F1

[Notebook 05](notebook/05-uji-signifikansi-v2.ipynb) membaca empat berkas prediksi dari `output/v2/` dan menghitung ulang Macro F1 uji dari `gold_label` dan `predicted_label` untuk setiap seed. Empat skenario menghasilkan enam perbandingan dua skenario.

Untuk setiap perbandingan, skor kedua model dipasangkan pada seed yang sama. Misalnya, Macro F1 Usulan pada seed 42 dikurangi Macro F1 Baseline pada seed 42. Perhitungan diulang untuk seed 123 dan 2024. **Tiga selisih skor** inilah yang masuk ke uji t berpasangan dua sisi, sehingga derajat bebasnya dua. Seribu pasangan uji berperan dalam penghitungan setiap skor Macro F1.

Pada hasil yang tersimpan, perbandingan Usulan dengan Baseline menghasilkan p = 0,910. Keenam perbandingan menghasilkan p > 0,05. Dengan tiga seed pada satu split uji, bukti yang tersedia belum cukup untuk menyimpulkan adanya perbedaan rerata Macro F1 antarskenario.

[Bahan Bab III](notebook/bahan_bab_3.ipynb) menghimpun contoh data, tabel, dan gambar untuk penulisan metode. Untuk pembahasan setelah eksperimen, tersedia [rangkuman hasil Bab IV](output/v2/rangkuman_hasil_bab_iv.md) dan [analisis kesalahan SupCon](output/v2/analisis_kesalahan_supcon.md).

# Panduan teknis proyek TA

@/Users/hauzanrafi/.codex/RTK.md

Gunakan awalan `rtk` untuk perintah shell. Saat mulai bekerja di folder ini, baca juga [Preferensi penulisan dan cara kerja](PREFERENSI.md).

## Konteks penelitian

Proyek ini menggunakan IndoBERT untuk analisis sentimen berbasis aspek pada tweet tentang Program Makan Bergizi Gratis (MBG). Satu tweet dinilai untuk dua aspek, yaitu distribusi dan kualitas pangan. Bedakan jumlah tweet dari jumlah pasangan tweet–aspek saat menyajikan hasil. Rujukan struktur pembahasan adalah [naskah TA](dokumen/TA_Hauzan_Rafi_Attallah.pdf).

## Sumber dan alur data

| Berkas dalam `final_dataset/` | Peran |
|---|---|
| `absa_raw_unlabeled.csv` | Sumber 5.000 tweet. Gunakan `raw_text` untuk EDA awal. Kolom `clean_text` historis juga tersedia. |
| `absa_experiment_1.csv`, `absa_experiment_2.csv`, `absa_experiment_3.csv` | Masing-masing berisi suara satu anotator untuk 10.000 pasangan yang sama. Selaraskan berdasarkan `pair_id` dan periksa kecocokan aspek sebelum membandingkan suara. |
| `absa_experiment_final.csv` | Dataset konsensus dengan pembagian awal. |
| `absa_experiment_final_v2_resplit.csv` | Dataset acuan untuk pelatihan berikutnya. Label akhir berasal dari suara mayoritas tiga anotator. |
| `absa_experiment_final_resplit_moves.csv` | Catatan 44 pasangan yang berpindah split dari versi awal ke v2. |

Split v2 berisi 8.000 pasangan latih, 1.000 validasi, dan 1.000 uji. Saat mereproduksinya, pertahankan seluruh anggota `tweet_group_id` dalam satu split. Teks bersih yang identik dan tiga pasangan tweet nyaris identik yang tercatat di notebook preprocessing juga harus berada dalam split yang sama. Ketentuan ini berlaku untuk reproduksi v2.

## Notebook dan hasil

- [EDA](notebook/eda_raw_mbg.ipynb) menghitung ulang grafik Bab 3.2 dari data unlabeled. Word cloud memakai `clean_text` dan filter kata khusus visualisasi. Grafik PNG tersimpan di `output/eda_raw_mbg/gambar/`. Dua CSV bulanan dibaca dari `output/eda_raw_mbg/csv/`. Tabel bulanan mencakup 3.674 tweet bertanggal UTC, setara dengan 7.348 pasangan.
- [Preprocessing](notebook/preprocessing_absa_mbg.ipynb) membangun ulang teks bersih dari `raw_text`, menghitung label mayoritas, menyusun split, lalu menulis CSV final v2 ke `final_dataset/`. Target reproduksi adalah isi dan urutan yang identik dengan v2.
- [Notebook 00](notebook/00-fleiss-kappa-calculation.ipynb) menghitung Fleiss’ κ ketiga anotator dan Cohen’s κ per pasangan anotator, secara keseluruhan serta per aspek. Gunakan suara sebelum konsensus.
- Notebook 01–04 memuat empat skenario IndoBERT. Konfigurasi yang tersimpan masih mencari `absa_experiment.csv`. Saat diminta menjalankan eksperimen v2, periksa path input dan folder hasil agar fitur *resume* membaca progres eksperimen yang tepat.
- Untuk kode yang membaca atau menulis file proyek, bangun path dari root agar notebook dapat dijalankan dari root maupun dari `notebook/`.

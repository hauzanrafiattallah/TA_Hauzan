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
- Untuk kode yang membaca atau menulis file proyek, bangun path dari root agar notebook dapat dijalankan dari root maupun dari `notebook/`.

## Versi notebook eksperimen

Kedua versi memakai CSV final v2. Nomor versi notebook menandai perbedaan prosedur eksperimen.

| Folder | Prosedur | Hasil lokal |
|---|---|---|
| [notebook/v1](notebook/v1/) | Alur terdahulu dengan lima seed (42, 123, 2024, 7, 99). Alpha SupCon dipilih per seed. Skenario 04 mengikuti alur v1 dengan SupCon dan warmup 10%. | `results/v2_resplit/<scenario_name>/` |
| [notebook/v2](notebook/v2/) | Acuan untuk perbandingan empat skenario di Bab IV. Tiga seed (42, 123, 2024) memakai split yang sama dan satu konfigurasi terpilih per skenario. | `results_v2/<scenario_name>/` |

### Pelatihan dan seleksi v2

Keempat notebook v2 mandiri dan memakai sel yang sama di luar `CONFIG`. Pertahankan keseragaman ini saat mengubah metrik atau prosedur bersama. Seed mengatur pengacakan pelatihan. Keanggotaan data latih, validasi, dan uji mengikuti kolom `split` dan diperiksa melalui sidik jari pasangan `pair_id`–`split`.

| Skenario | Alpha SupCon | Rasio warmup | Pelatihan untuk tiga seed |
|---|---|---|---:|
| 01 · Baseline, CE berbobot | — | — | 3 |
| 02 · CE berbobot + scheduler | — | 5%, 10%, 15% | 9 |
| 03 · SupCon | 0,3 / 0,5 / 0,7 | — | 9 |
| 04 · SupCon + scheduler | 0,3 / 0,5 / 0,7 | 5%, 10%, 15% | 27 |

1. Gunakan pasangan `clean_text` dan `aspect_text` sebagai input IndoBERT. Hitung bobot kelas dari data latih. Untuk setiap kombinasi parameter dan seed, simpan epoch dengan Macro F1 validasi tertinggi.
2. Setelah grid skenario lengkap, pilih konfigurasi dengan **rerata Macro F1 validasi tertinggi dari tiga seed**. Jika seri, dahulukan SD sampel terkecil, lalu alpha terkecil dan warmup terkecil.
3. Evaluasi **tiga checkpoint dari konfigurasi terpilih** pada 1.000 pasangan uji. Laporkan rerata dan SD sampel (`ddof=1`) dari tiga skor per-seed. Gunakan seed 42 untuk grafik representatif. Peringkat keempat skenario mengikuti hasil uji aktual, termasuk bila model usulan memperoleh skor lebih rendah.

### Metrik dan analisis Bab IV

- **Tabel utama:** Macro F1 uji keseluruhan dan `silhouette_backbone`. Silhouette dihitung per seed dengan label sentimen aktual pada embedding [CLS] asli 768 dimensi dari checkpoint terpilih. Skenario 03–04 juga menghitung `silhouette_projection_head` pada embedding SupCon 128 dimensi. UMAP dua dimensi digunakan untuk visualisasi.
- **Diagnostik klasifikasi:** tersedia metrik keseluruhan, F1 tiap label, Macro F1 tiap aspek, F1 tiap kombinasi aspek–label, serta confusion matrix keseluruhan dan per aspek. Saat membaca F1 kelas, sertakan support, yaitu jumlah contoh berlabel aktual tersebut. Istilah *Macro F1* merujuk pada rerata F1 ketiga kelas.
- **Prediksi lengkap:** `test_predictions_full.csv` berisi 3.000 baris per skenario (1.000 pasangan uji × 3 seed), termasuk teks, aspek, label aktual, prediksi, dan probabilitas. Gunakan `pair_id` dan `seed` untuk membandingkan kasus yang sama antarskenario.
- **Kesalahan pada label Negatif:** `negative_actual_all_predictions.csv` memuat seluruh kasus aktual Negatif beserta prediksi benar dan salah. `negative_actual_errors_only.csv` memuat kasus Negatif yang diprediksi Netral atau Positif. `negative_confusion_summary.csv` menyajikan jumlah dan persentase per seed. Ada 144 pasangan aktual Negatif per seed, terdiri dari 46 distribusi dan 98 kualitas pangan.

### Eksekusi dan pemulihan

Gunakan `DRY_RUN=True` untuk memeriksa dataset dan grid. Skor yang dikutip dalam TA harus berasal dari evaluasi checkpoint eksperimen. Di Kaggle, keluaran v2 berada di `/kaggle/working/absa_results_v2/<scenario_name>/`. Resume memeriksa manifest, identitas konfigurasi dan dataset, metadata, checksum checkpoint, serta riwayat validasi per triplet. Untuk pemulihan lintas sesi, simpan folder skenario lengkap beserta bobot. Langkah eksekusi dan backup tersedia di [panduan Kaggle v2](notebook/v2/README.md).

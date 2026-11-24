# Eksperimen ABSA dengan split final v2

Keempat notebook berdiri sendiri. Untuk satu eksperimen Kaggle, unggah satu notebook dan pasang `final_dataset/absa_experiment_final_v2_resplit.csv` melalui **Add Input**. Jika ada beberapa file dengan nama yang sama, tetapkan `ABSA_DATA_PATH` ke file yang dipilih. Saat dijalankan dari folder proyek, notebook mencari CSV di `final_dataset/`.

| Notebook | Loss | Alpha SupCon | Warmup linear | Run |
|---|---|---|---|---:|
| [01 · Baseline](01-baseline-indobert-v2.ipynb) | CE berbobot | — | — | 3 |
| [02 · CE + scheduler](02-indobert-ce-warmup-decay-v2.ipynb) | CE berbobot | — | 5%, 10%, 15% | 9 |
| [03 · SupCon](03-indobert-supcon-no-warmup-v2.ipynb) | CE berbobot + SupCon | 0,3; 0,5; 0,7 | — | 9 |
| [04 · SupCon + scheduler](04-indobert-supcon-warmup-decay-v2.ipynb) | CE berbobot + SupCon | 0,3; 0,5; 0,7 | 5%, 10%, 15% | 27 |

## Menjalankan eksperimen

1. Dengan bawaan **DRY_RUN=False**, notebook langsung menjalankan training. Aktifkan accelerator GPU dan izinkan akses ke dependensi dan model awal. Gunakan **DRY_RUN=True** untuk memeriksa split dan kombinasi eksperimen tanpa mengunduh backbone.
2. Notebook membaca kolom split yang sudah ditetapkan (8.000 train, 1.000 validation, 1.000 test). Ketiga seed (42, 123, 2024) menggunakan baris yang sama. Notebook memeriksa ID pasangan, label, pemisahan grup tweet, teks bersih identik, dan tiga pasangan nyaris identik yang sudah diaudit.
3. Setiap triplet menyimpan epoch dengan Macro F1 validasi terbaik. Satu konfigurasi per skenario dipilih berdasarkan mean tiga seed. Jika seri, urutan berikutnya adalah SD sampel terkecil, alpha terkecil, dan warmup terkecil. Setelah konfigurasi terpilih, notebook menampilkan Macro F1 uji semua kandidat di `test_grid_summary.csv` dan `test_grid_per_seed.csv` sebagai informasi. Laporan uji utama dan diagnostik memakai tiga checkpoint pemenang. Seed 42 menyediakan grafik.
4. Pantau `training.log`, `run_manifest.json`, dan `run_progress.json` dalam `/kaggle/working/absa_results_v2/<scenario_name>/`. Untuk eksekusi lokal hasilnya berada di `results_v2/<scenario_name>/` pada proyek. Gunakan satu proses penulis per folder skenario.

## Membaca hasil

- Tabel utama Bab IV menggunakan Macro F1 keseluruhan dan silhouette backbone [CLS] 768 dimensi. Silhouette projection head 128 dimensi tersedia pada 03–04. Kedua skor memakai label aktual dan embedding asli sebelum UMAP.
- Ringkasan memuat mean dan SD sampel dari tiga nilai per-seed. Precision, recall, dan F1 tersedia dalam versi macro, micro, dan weighted. Support adalah jumlah contoh berlabel aktual. Pada tabel per label, TP/FP/FN/TN dihitung dengan satu label sebagai kelas positif. Jika suatu label tidak muncul dalam subset, support nol dan metrik dengan penyebut nol mengikuti `zero_division=0`.
- `test_predictions_full.csv` memuat 3.000 baris untuk tiga seed, termasuk ID, teks lengkap, aspek, label aktual, prediksi, dan probabilitas. Prediksi ini cukup untuk menghitung ulang metrik klasifikasi dan confusion matrix. Menghitung ulang silhouette memerlukan embedding atau inferensi kembali dari checkpoint.
- Tabel `test_per_label_*`, `test_per_aspect_*`, dan `test_per_aspect_label_*` juga tersedia di `metrics/` bersama ringkasan JSON dan confusion matrix keseluruhan serta per aspek. Data aktual Negatif lengkap ada di `negative_actual_all_predictions.csv`; kasus salah ada di `negative_actual_errors_only.csv`. Gunakan `show_page(tabel, page=2)` untuk membaca halaman berikut tanpa memotong teks.

## Simpan dan pulihkan

Setelah evaluasi selesai, unduh satu file `/kaggle/working/absa_results_v2/<scenario_name>.zip` dari panel Output. ZIP memuat seluruh folder skenario, termasuk tabel, prediksi, grafik, log, `checkpoints/`, `tokenizer_shared/`, snapshot konfigurasi, dan manifest. Untuk resume dari ZIP, ekstrak folder skenario dan kembalikan ke lokasi hasil semula. Folder kerja Kaggle bersifat sementara. Saat training masih berjalan, simpan folder skenario secara berkala untuk pemulihan lintas sesi. Periksa ruang penyimpanan karena ZIP lengkap memuat semua bobot.

Gunakan **Save Version** dengan penyimpanan output dan periksa bahwa output versi benar-benar tersedia. **Save & Run All** memulai eksekusi tersendiri. Untuk backup manual, buat Kaggle Dataset privat dari folder skenario lengkap melalui antarmuka Kaggle atau CLI dengan kredensial milik sendiri. Periksa visibilitas dan daftar file pada versi yang selesai diunggah. Pada sesi baru, pasang backup lewat **Add Input**, salin kembali ke direktori hasil yang sama, lalu jalankan notebook. Run lengkap diverifikasi terhadap versi konfigurasi, hash dataset, checksum bobot, metadata dan riwayat validasi. Run yang terputus atau checkpoint yang rusak diulang dari awal triplet. Jika runtime hilang sebelum backup selesai, hanya run yang tersimpan persisten yang dapat dipulihkan.

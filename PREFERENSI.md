# Preferensi penulisan dan cara kerja

## Menulis notebook

- Gunakan bahasa Indonesia yang natural, ringkas, dan cocok untuk naskah TA. Pilih keterangan yang menyebut data, keputusan, atau hasil yang perlu dipahami pembaca.
- Pakai judul utama dan header bagian bernomor. Sebelum setiap cell kode, tulis satu atau dua kalimat Markdown yang menjelaskan kegunaannya. Contoh: “Bobot tiap kelas dihitung dari frekuensi label pada data latih.”
- Beri satu komentar singkat tepat di atas setiap fungsi atau metode. Jelaskan apa yang dihitung atau alasan suatu langkah diperlukan. Hindari emoji, penanda revisi, dan komentar yang hanya mengulang nama fungsi.
- Lakukan pemeriksaan reproduksi, perbandingan dengan file acuan, dan pemeriksaan hash secara internal. Tampilkan hasil analisis yang memang diminta di notebook, misalnya tabel kesepakatan anotator pada notebook 00.

## Menampilkan hasil

- Gunakan biru dengan garis tepi gelap untuk histogram dan diagram batang EDA. Word cloud memakai palet bawaan yang berwarna-warni.
- Khusus word cloud dan tabel frekuensi pendampingnya, gunakan teks bersih dan saring kata umum, kata pengisi percakapan, serta nama akun. Batasi filter ini pada visualisasi tersebut agar teks untuk analisis sentimen tetap lengkap.
- Gunakan label sumbu dan judul tabel dalam bahasa Indonesia. Nyatakan satuannya dengan jelas, misalnya jumlah tweet, jumlah pasangan tweet–aspek, jumlah kemunculan kata, atau persentase.

## Bekerja bersama

- Jika saya meminta rencana dulu, jelaskan file yang akan disentuh, cara pengerjaan, dan hasil yang akan saya periksa. Tunggu ACC sebelum mengedit. Jika saya langsung meminta perubahan, kerjakan sesuai lingkup permintaan.
- Untuk perapian notebook training 01–04, pertahankan output dan nomor eksekusi yang tersimpan. Saya akan menjalankan ulang training sendiri, kecuali saya meminta sebaliknya.
- Saat saya meminta commit, simpan di Git lokal. Push ke GitHub memerlukan permintaan tersendiri.

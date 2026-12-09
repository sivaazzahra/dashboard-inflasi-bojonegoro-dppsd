# Checklist Pengujian TC-05 (Dashboard)

Jalankan di link dashboard yang sudah dideploy. Centang setelah kamu melihat sendiri hasilnya.

| No | Yang diperiksa | Hasil yang diharapkan | Lulus? |
|---|---|---|---|
| 1 | Link dibuka dari HP / jendela incognito | Dashboard tampil tanpa login dan tanpa instal | [ ] |
| 2 | Tab **Ringkasan status** | Kartu: Aman 8, Waspada 4, Siaga 0, Bulan anomali 35 | [ ] |
| 3 | Tab **Detail seri**, pilih "Umum" | Grafik aktual, tren, titik merah Feb dan Mar 2025, proyeksi 3 bulan; Status Aman, model SES, MAE 0,361 | [ ] |
| 4 | Tab **Ringkasan status**, grafik andil, bulan Sep 2026 | Makanan, Minuman, dan Tembakau terbesar (0,18) | [ ] |
| 5 | Slider ambang di sisi kiri = 3,5 | Bulan anomali turun menjadi 29; Feb dan Mar 2025 tidak ditandai | [ ] |
| 6 | Tab **Kualitas data** | 396 pengamatan, 0 kosong, 0 duplikat, 48 bulan-kelompok rangkaian nol, terpanjang 10 bulan | [ ] |
| 7 | Tab **Metode dan evaluasi** | Uji kepekaan 49 / 35 / 29; rata-rata penurunan MAE 30,6%, median 32,1% | [ ] |
| 8 | Tidak ada data harga pangan di mana pun | Hanya data inflasi | [ ] |

Jika ada yang tidak lulus, ubah status di laporan (Tabel 22 baris TC-05 dan Tabel 23 baris KPI-05) sesuai kenyataan.

Pengujian logika (TC-01 sampai TC-04) dijalankan dengan `python tests_pipeline.py`.

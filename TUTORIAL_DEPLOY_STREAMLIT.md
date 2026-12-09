# Tutorial: Dashboard Streamlit yang Bisa Dibuka Lewat Link

Hasil akhirnya: dashboard bisa dibuka siapa saja lewat satu link (tanpa instal apa pun), gratis lewat Streamlit Community Cloud.

## A. Cara tercepat: perbarui repo lama (link tetap SAMA)

Link lama kamu: `https://dashboard-inflasi-bojonegoro-qfecwhyspjyfgopp46w98f.streamlit.app/`
Kalau repo GitHub-nya sama, isinya cukup diganti. Link tidak berubah, jadi link di laporan tetap benar.

1. Buka repo GitHub dashboard lamamu di browser.
2. **Hapus file lama** yang berisi harga pangan atau metode lama: buka file, klik ikon tempat sampah, lalu *Commit changes*. Hapus juga `app.py`/`requirements.txt` lama kalau mau bersih.
3. Klik **Add file > Upload files**. Seret **semua isi folder ini** (bukan folder luarnya): `app.py`, `pipeline.py`, `requirements.txt`, folder `data`, folder `.streamlit`, dan file lainnya. Pastikan struktur akhirnya seperti ini:

```
repo-kamu/
├── app.py
├── pipeline.py
├── requirements.txt
├── data/
│   ├── data_inflasi.xlsx
│   └── hasil_model.csv
└── .streamlit/config.toml
```
4. Klik **Commit changes**.
5. Buka link dashboard. Streamlit otomatis memasang ulang dalam 1-3 menit. Kalau belum berubah: klik **Manage app** (pojok kanan bawah) lalu **Reboot app**.
6. Cek di tab "Detail seri" bahwa tidak ada lagi harga pangan, dan tab "Metode dan evaluasi" menampilkan metode MAD dan rolling-origin.

> Tips: folder `.streamlit` itu tersembunyi di beberapa komputer. Kalau tidak terlihat, boleh dilewati (dashboard tetap jalan, hanya warna tema yang berbeda).

## B. Kalau mau buat repo dan link baru

1. Login ke https://github.com, klik **New repository**, beri nama misalnya `dashboard-inflasi-bojonegoro`, pilih **Public**, klik **Create repository**.
2. Klik **uploading an existing file**, seret semua isi folder ini, lalu **Commit changes**.
3. Buka https://share.streamlit.io, login dengan akun GitHub.
4. Klik **Create app** > **Deploy a public app from GitHub**, lalu isi:
   - Repository: `usernamekamu/dashboard-inflasi-bojonegoro`
   - Branch: `main`
   - Main file path: `app.py`
   - App URL (opsional): pilih nama yang mudah diingat, mis. `inflasi-bojonegoro`
5. (Opsional) Klik **Advanced settings** dan pilih Python 3.11 atau 3.12.
6. Klik **Deploy**. Tunggu 2-5 menit sampai dashboard tampil.
7. **Ganti link di laporan** (3 tempat): halaman *Ringkasan Visual*, subbab *3.4 Pengembangan Prototipe Solusi*, dan *Lampiran 2* (E-06).

## C. Menjalankan di komputer sendiri (untuk mencoba dulu)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```
Browser otomatis terbuka di http://localhost:8501. Uji juga logikanya tanpa tampilan: `python tests_pipeline.py` (harus menampilkan 4 baris LULUS).

## D. Masalah yang sering muncul

| Gejala | Penyebab | Solusi |
|---|---|---|
| `ModuleNotFoundError: plotly` | `requirements.txt` belum ikut terunggah | Pastikan file ada di folder paling luar repo, lalu Reboot app |
| `FileNotFoundError: data/data_inflasi.xlsx` | Folder `data` tidak terunggah / salah letak | Unggah folder `data` beserta isinya |
| Tampilan masih lama | Cache atau belum redeploy | Manage app > Reboot app, lalu tekan Ctrl+F5 |
| "This app has gone to sleep" | Aplikasi gratis tidur bila lama tidak dibuka | Klik **Yes, get this app back up** (tunggu sebentar) |
| Dashboard berubah tapi angka beda dari laporan | Ambang slider tidak 3,0 | Atur slider **Ambang anomali** ke 3,0 (nilai awal) |

## E. Sebelum mengumpulkan laporan (wajib)

1. Buka link dashboard dari HP atau jendela penyamaran (incognito) untuk memastikan benar-benar bisa dibuka publik.
2. Isi checklist `docs/PENGUJIAN_DASHBOARD.md`. Hasil TC-05 di laporan (Tabel 22 dan 23) harus sesuai dengan yang kamu lihat sendiri.
3. Ambil **tangkapan layar asli** dashboard dan ganti Gambar 5 di laporan (klik gambar > Ubah Gambar). Gambar di laporan saat ini disusun dari data yang sama sebagai pengganti sementara.
4. Di Word: klik kanan Daftar Isi > **Update Field > Update entire table**, lakukan juga pada Daftar Tabel dan Daftar Gambar, supaya nomor halaman sesuai.

# Dashboard Peringatan Dini Inflasi Kabupaten Bojonegoro

Proyek mata kuliah *Dasar Perencanaan Proyek Sains Data* (UPN "Veteran" Jawa Timur) oleh Siva Ifin Azzahra (NPM 24083010121).

Dashboard interaktif (Streamlit) untuk memantau inflasi bulanan Kabupaten Bojonegoro (inflasi umum + 11 kelompok pengeluaran, Jan 2024 - Sep 2026):
validasi kualitas data, tren, deteksi anomali berbasis MAD, proyeksi 1-3 bulan, status Aman/Waspada/Siaga, dan andil kelompok.
Metodenya sama dengan Bab II dan III laporan. Dashboard ini hanya memakai data inflasi (tidak memuat harga pangan).

## Struktur
| Berkas | Fungsi |
|---|---|
| `app.py` | Tampilan dashboard (Streamlit + Plotly) |
| `pipeline.py` | Validasi data, tren, skor anomali MAD, model peramalan, aturan status |
| `data/data_inflasi.xlsx` | Data inflasi BPS Kab. Bojonegoro (396 baris) |
| `data/hasil_model.csv` | MAE validasi rolling-origin dan proyeksi Okt-Des 2026 (Tabel 19 dan 20 laporan) |
| `tests_pipeline.py` | Pengujian TC-01 s.d. TC-04 |
| `hitung_ulang.py` | (Opsional) menghitung ulang validasi dan proyeksi dari data mentah (butuh `statsmodels`) |
| `docs/` | Tutorial deploy dan checklist pengujian |

## Menjalankan
```bash
pip install -r requirements.txt
streamlit run app.py
```
Tutorial deploy ke link publik: lihat `docs/TUTORIAL_DEPLOY_STREAMLIT.md`.

## Catatan
Prototipe analitik, bukan publikasi resmi BPS. Deret hanya 33 bulan sehingga pola musiman belum dapat dipelajari.

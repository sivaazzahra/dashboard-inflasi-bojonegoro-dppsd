"""Menghitung ulang validasi rolling-origin dan proyeksi dari data mentah.
Jalankan:  pip install -r requirements-hitung-ulang.txt  &&  python hitung_ulang.py
Hasil ditulis ke data/hasil_model_baru.csv (tidak menimpa data/hasil_model.csv).
Catatan: angka SES/ARIMA/RF/GB dapat berbeda tipis di digit terakhir karena versi pustaka
dan benih acak; angka resmi laporan tersimpan di data/hasil_model.csv."""
import pandas as pd
import pipeline as p

df = p.muat_data("data/data_inflasi.xlsx")
hasil = p.jalankan_semua(df)
baris = []
for k, ev in hasil["mae"].items():
    pr = hasil["proyeksi"][k]
    baris.append({"Seri": k, **{m: round(ev[m]["MAE"], 3) for m in p.MODELS},
                  "Okt": round(pr.iloc[0], 2), "Nov": round(pr.iloc[1], 2), "Des": round(pr.iloc[2], 2)})
pd.DataFrame(baris).to_csv("data/hasil_model_baru.csv", index=False)
print(hasil["ringkas"].round(3).to_string())

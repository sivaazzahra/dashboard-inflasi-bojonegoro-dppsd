"""Pengujian TC-01 s.d. TC-04 (tanpa Streamlit). Jalankan: python tests_pipeline.py"""
import pandas as pd
import pipeline as p

df = p.muat_data("data/data_inflasi.xlsx"); s = p.deret(df); hm = pd.read_csv("data/hasil_model.csv")
v = p.validasi_data(df)
assert v["seri"] == 12 and v["pengamatan"] == 396 and v["kosong"] == 0 and v["duplikat"] == 0
print("TC-01 validasi data: LULUS (12 seri, 396 pengamatan)")
a30, a35 = p.anomali_semua(s, 3.0), p.anomali_semua(s, 3.5)
def tertandai(a): 
    u = a[(a.kelompok == "Umum") & a.tanggal.isin(pd.to_datetime(["2025-02-01", "2025-03-01"]))]
    return int(u.anomali.sum())
assert tertandai(a30) == 2 and tertandai(a35) == 0 and a30.anomali.sum() == 35
print("TC-02 deteksi anomali: LULUS pada ambang 3,0 (2 dari 2; 35 penanda); 0 dari 2 pada ambang 3,5")
ok = ((hm[p.MODELS].min(axis=1)) < hm["Naive"]).sum()
assert ok == 12; print(f"TC-03 peramalan: LULUS ({ok} dari 12 seri MAE terpilih < Naive)")
idx = pd.date_range("2026-10-01", periods=3, freq="MS")
st_ = [p.tentukan_status(s[r.Seri], pd.Series([r.Okt, r.Nov, r.Des], index=idx))[0] for _, r in hm.iterrows()]
assert len(st_) == 12 and set(st_) <= {"Aman", "Waspada", "Siaga"}
print("TC-04 klasifikasi status: LULUS", pd.Series(st_).value_counts().to_dict())

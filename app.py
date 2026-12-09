"""
Dashboard Pemantauan dan Peringatan Dini Inflasi Kabupaten Bojonegoro
Proyek Dasar Perencanaan Proyek Sains Data - Siva Ifin Azzahra (NPM 24083010121)

Metode sama dengan laporan: validasi data -> tren (median bergulir 5 bulan) -> skor z berbasis MAD
-> peramalan 1-3 bulan (model terbaik per kelompok dari validasi rolling-origin) -> status Aman/Waspada/Siaga.
Data: inflasi bulanan BPS Kabupaten Bojonegoro (m-to-m, y-on-y, y-to-d, andil), Jan 2024 - Sep 2026.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import pipeline as p

st.set_page_config(page_title="Peringatan Dini Inflasi Bojonegoro", page_icon="📈", layout="wide")

WARNA = {"Aman": "#15803D", "Waspada": "#D97706", "Siaga": "#C0392B"}
NAVY, TEAL = "#0E2841", "#0F766E"
MODEL_PANJANG = {"Naive": "Naive", "MA(3)": "Moving Average 3 bulan", "SES": "Simple Exponential Smoothing",
                 "ARIMA": "ARIMA (orde menurut AIC)", "RF": "Random Forest", "GB": "Gradient Boosting"}


@st.cache_data
def muat():
    df = p.muat_data("data_inflasi.xlsx")
    hm = pd.read_csv("hasil_model.csv")
    return df, hm


def indeks_proyeksi(y):
    return pd.date_range(y.index[-1] + pd.offsets.MonthBegin(1), periods=3, freq="MS")


@st.cache_data
def hitung(ambang: float):
    df, hm = muat()
    series = p.deret(df)
    ringkas, proy = [], {}
    for _, r in hm.iterrows():
        k = r["Seri"]
        y = series[k]
        model = min(p.MODELS, key=lambda m: r[m])      # MAE terkecil (urutan daftar bila seri)
        pr = pd.Series([r["Okt"], r["Nov"], r["Des"]], index=indeks_proyeksi(y))
        status, za, zp = p.tentukan_status(y, pr, ambang)
        proy[k] = pr
        ringkas.append({"Seri": k, "Status": status, "Model": model, "MAE": r[model], "MAE Naive": r["Naive"],
                        "Penurunan MAE (%)": (r["Naive"] - r[model]) / r["Naive"] * 100,
                        "z bulan terakhir": za, "z proyeksi (maks)": zp})
    return series, pd.DataFrame(ringkas), proy


df, hm = muat()

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("Pengaturan")
    ambang = st.slider("Ambang anomali |z|", 2.5, 3.5, 3.0, 0.5,
                       help="Laporan memakai 3,0 setelah uji kepekaan (2,5 / 3,0 / 3,5).")
    st.caption("Ambang 3,0 menandai Februari dan Maret 2025 pada inflasi umum; ambang 3,5 tidak.")
    st.divider()
    st.caption("Sumber data: BPS Kabupaten Bojonegoro, inflasi bulanan Jan 2024 - Sep 2026.")
    st.caption("Prototipe analitik, bukan publikasi resmi BPS.")

series, ringkas, proy = hitung(ambang)
anom = p.anomali_semua(series, ambang)
akhir = df["tanggal"].max()

st.title("Pemantauan dan Peringatan Dini Inflasi Kabupaten Bojonegoro")
st.caption(f"Data inflasi m-to-m sampai {akhir.strftime('%B %Y')} - 12 seri (inflasi umum + 11 kelompok pengeluaran) - "
           "deteksi anomali berbasis MAD dan peramalan 1-3 bulan")

tab1, tab2, tab3, tab4 = st.tabs(["Ringkasan status", "Detail seri", "Kualitas data", "Metode dan evaluasi"])

# ------------------------------------------------------------------ tab 1
with tab1:
    hitung_status = ringkas["Status"].value_counts()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Aman", int(hitung_status.get("Aman", 0)))
    c2.metric("Waspada", int(hitung_status.get("Waspada", 0)))
    c3.metric("Siaga", int(hitung_status.get("Siaga", 0)))
    c4.metric("Bulan anomali (12 seri)", int(anom["anomali"].sum()))

    st.subheader("Status setiap seri")
    tampil = ringkas.copy()
    tampil["Anomali (bulan)"] = tampil["Seri"].map(anom.groupby("kelompok")["anomali"].sum())
    st.dataframe(
        tampil[["Seri", "Status", "Model", "MAE", "MAE Naive", "Penurunan MAE (%)", "Anomali (bulan)"]],
        hide_index=True, use_container_width=True,
        column_config={"MAE": st.column_config.NumberColumn(format="%.3f"),
                       "MAE Naive": st.column_config.NumberColumn(format="%.3f"),
                       "Penurunan MAE (%)": st.column_config.NumberColumn(format="%.1f")})

    st.subheader("Andil m-to-m terhadap inflasi umum")
    # Perbaikan: kompatibel dengan pandas versi baru (.unique() tidak lagi punya .sort_values())
    bulan_list = pd.to_datetime(df["tanggal"]).drop_duplicates().sort_values().tolist()
    pilih_bln = st.select_slider("Bulan", options=bulan_list, value=bulan_list[-1],
                                 format_func=lambda d: pd.Timestamp(d).strftime("%b %Y"))
    a = df[(df["tanggal"] == pilih_bln) & (df["kelompok"] != "Umum")].sort_values("andil_mtom")
    umum_bln = df[(df["tanggal"] == pilih_bln) & (df["kelompok"] == "Umum")]["mtom"].iloc[0]
    fig = go.Figure(go.Bar(x=a["andil_mtom"], y=a["kelompok"], orientation="h",
                           marker_color=[TEAL if v >= 0 else "#C0392B" for v in a["andil_mtom"]]))
    fig.update_layout(height=430, margin=dict(l=0, r=10, t=10, b=0), xaxis_title="Andil (poin persen)", yaxis_title=None)
    st.plotly_chart(fig, use_container_width=True)
    teratas = a.iloc[-1]
    st.info(f"Inflasi umum {pd.Timestamp(pilih_bln).strftime('%B %Y')}: **{umum_bln:.2f}%**. Andil terbesar: "
            f"**{teratas['kelompok']}** ({teratas['andil_mtom']:.2f} poin).")

# ------------------------------------------------------------------ tab 2
with tab2:
    seri = st.selectbox("Pilih seri", list(series.keys()))
    y = series[seri]
    t, z, skala = p.skor_anomali(y)
    an = y[z.abs() > ambang]
    pr = proy[seri]
    r = ringkas[ringkas["Seri"] == seri].iloc[0]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=y.index, y=y.values, name="Aktual (%)", mode="lines+markers", line=dict(color=NAVY, width=2.4)))
    fig.add_trace(go.Scatter(x=t.index, y=t.values, name="Tren (median bergulir 5 bulan)", line=dict(color="#7DB6E8", dash="dash")))
    fig.add_trace(go.Scatter(x=an.index, y=an.values, name=f"Anomali (|z| > {ambang})", mode="markers",
                             marker=dict(color="#C0392B", size=12, line=dict(color="white", width=1))))
    fig.add_trace(go.Scatter(x=[y.index[-1]] + list(pr.index), y=[y.values[-1]] + list(pr.values),
                             name=f"Proyeksi ({r['Model']})", mode="lines+markers", line=dict(color=TEAL, width=2.6)))
    fig.add_hline(y=0, line_dash="dot", line_color="#94A3B8")
    fig.update_layout(height=430, margin=dict(l=0, r=10, t=10, b=0), yaxis_title="Inflasi m-to-m (%)",
                      legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)

    warna = WARNA[r["Status"]]
    st.markdown(f"**Status:** <span style='color:{warna};font-weight:700'>{r['Status']}</span> &nbsp;|&nbsp; "
                f"**Model terpilih:** {MODEL_PANJANG[r['Model']]} &nbsp;|&nbsp; **MAE:** {r['MAE']:.3f} "
                f"(Naive {r['MAE Naive']:.3f}, turun {r['Penurunan MAE (%)']:.1f}%)", unsafe_allow_html=True)
    k1, k2 = st.columns(2)
    with k1:
        st.markdown("**Proyeksi 3 bulan**")
        st.dataframe(pd.DataFrame({"Bulan": pr.index.strftime("%b %Y"), "Proyeksi (%)": pr.values.round(2)}),
                     hide_index=True, use_container_width=True)
    with k2:
        st.markdown("**Bulan anomali**")
        if len(an):
            st.dataframe(pd.DataFrame({"Bulan": an.index.strftime("%b %Y"), "Inflasi (%)": an.values,
                                       "Skor z": z[an.index].round(2).values}), hide_index=True, use_container_width=True)
        else:
            st.write("Tidak ada bulan anomali pada ambang ini.")
    with st.expander("MAE seluruh model pada validasi rolling-origin"):
        row = hm[hm["Seri"] == seri].iloc[0]
        st.dataframe(pd.DataFrame({"Model": [MODEL_PANJANG[m] for m in p.MODELS], "MAE": [row[m] for m in p.MODELS]}),
                     hide_index=True, use_container_width=True)
    st.caption("Tren terpusat memakai bulan sesudahnya, sehingga penanda pada bulan terbaru bersifat sementara. "
               "Proyeksi SES dan MA(3) bernilai datar karena sifat modelnya.")

# ------------------------------------------------------------------ tab 3
with tab3:
    v = p.validasi_data(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pengamatan", v["pengamatan"])
    c2.metric("Nilai kosong", v["kosong"])
    c3.metric("Baris duplikat", v["duplikat"])
    c4.metric("Selisih maks. jumlah andil", f"{v['selisih_andil']:.2f} poin")
    st.markdown(f"Terdapat **{v['bulan_nol_rangkaian']} bulan-kelompok** dalam rangkaian nol (>= 2 bulan berturut-turut); "
                f"rangkaian terpanjang **{v['rangkaian_terpanjang']} bulan**. Nilai nol dipertahankan karena bukan sel kosong; "
                "maknanya (harga yang diatur atau data tidak diperbarui) perlu dikonfirmasi kepada pengelola data.")
    st.dataframe(v["detail_nol"], hide_index=True, use_container_width=True)
    st.subheader("Statistik deskriptif inflasi m-to-m (%)")
    desk = pd.DataFrame({k: {"Rata-rata": s.mean(), "Simp. baku": s.std(), "Min": s.min(), "Maks": s.max(),
                             "Jumlah nol": int((s == 0).sum())} for k, s in series.items()}).T.round(2)
    st.dataframe(desk, use_container_width=True)
    fig = go.Figure()
    for k, s in series.items():
        fig.add_trace(go.Box(x=s.values, name=k if len(k) < 34 else k[:32] + "...", boxpoints="outliers",
                             marker_color=TEAL if k == "Umum" else "#4B6A9B", showlegend=False))
    fig.update_layout(height=520, margin=dict(l=0, r=10, t=10, b=0), xaxis_title="Inflasi m-to-m (%)")
    st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------------ tab 4
with tab4:
    st.subheader("Metode")
    st.markdown("""
1. **Validasi data**: kelengkapan, duplikasi, konsistensi jumlah andil, dan pola nilai nol berturut-turut.
2. **Tren**: median bergulir terpusat 5 bulan (minimal 3 bulan di ujung deret); residu = aktual - tren.
3. **Anomali**: skor z = (residu - median residu) / skala, skala = MAD / 0,6745 (Leys dkk., 2013). Bila MAD = 0 dipakai
   IQR / 1,349, dan bila IQR juga 0 dipakai 1,2533 x rata-rata simpangan mutlak. Bulan ditandai bila |z| melebihi ambang.
4. **Peramalan 1-3 bulan**: Naive, Moving Average 3 bulan, SES, ARIMA (orde menurut AIC), Random Forest, dan Gradient Boosting
   (tiga lag). Model terbaik tiap seri dipilih dari MAE validasi *rolling-origin* (latih awal 24 bulan, horizon 1-3 bulan).
5. **Status**: *Siaga* bila bulan terakhir anomali atau proyeksi menyimpang melampaui ambang dari median seri;
   *Waspada* bila ada anomali dalam tiga bulan terakhir atau skor bulan terakhir maupun proyeksi melampaui 2,0; selain itu *Aman*.
""")
    st.subheader("Uji kepekaan ambang anomali")
    baris = []
    for th in (2.5, 3.0, 3.5):
        aa = p.anomali_semua(series, th)
        um = aa[(aa["kelompok"] == "Umum") & (aa["tanggal"].isin(pd.to_datetime(["2025-02-01", "2025-03-01"])))]
        baris.append({"Ambang |z|": th, "Jumlah penanda (12 seri)": int(aa["anomali"].sum()),
                      "Feb dan Mar 2025 (umum) tertandai": "Ya" if um["anomali"].all() else "Tidak"})
    st.dataframe(pd.DataFrame(baris), hide_index=True, use_container_width=True)
    st.subheader("Penurunan MAE model terpilih terhadap Naive")
    rr = ringkas[["Seri", "Model", "MAE Naive", "MAE", "Penurunan MAE (%)"]].copy()
    st.dataframe(rr, hide_index=True, use_container_width=True,
                 column_config={"MAE Naive": st.column_config.NumberColumn(format="%.3f"),
                                "MAE": st.column_config.NumberColumn(format="%.3f"),
                                "Penurunan MAE (%)": st.column_config.NumberColumn(format="%.1f")})
    st.caption(f"Rata-rata penurunan {rr['Penurunan MAE (%)'].mean():.1f}%, median {rr['Penurunan MAE (%)'].median():.1f}%. "
               "Model dipilih dan dilaporkan pada data validasi yang sama sehingga angka cenderung optimistis.")
    st.warning("Keterbatasan: deret hanya 33 bulan (pola musiman belum dapat dipelajari), tanpa variabel eksogen, "
               "banyak nilai nol pada kelompok tertentu, dan prototipe belum diuji oleh pengguna instansi.")

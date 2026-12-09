"""
Modul analisis inflasi Kabupaten Bojonegoro.
Metode mengikuti Bab II (subbab 2.3) dan Bab III laporan:
  1. Praproses  -> 12 deret bulanan (inflasi umum + 11 kelompok)
  2. Tren       -> median bergulir terpusat 5 bulan (minimal 3 bulan di ujung deret)
  3. Anomali    -> skor z berbasis MAD (Leys dkk., 2013), cadangan IQR, lalu rata-rata simpangan mutlak
  4. Peramalan  -> Naive, MA(3), SES, ARIMA (AIC), Random Forest, Gradient Boosting
                   dipilih dengan validasi rolling-origin (latih awal 24 bulan, horizon 1-3 bulan)
  5. Status     -> Aman / Waspada / Siaga
"""
import re
import warnings
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor

warnings.filterwarnings("ignore")

BULAN = {"Januari": 1, "Februari": 2, "Maret": 3, "April": 4, "Mei": 5, "Juni": 6, "Juli": 7,
         "Agustus": 8, "September": 9, "Oktober": 10, "November": 11, "Desember": 12}

AMBANG_ANOMALI = 3.0      # |z| > 3,0 (hasil uji kepekaan, Tabel 17 laporan)
AMBANG_WASPADA = 2.0
HORIZON = 3
LATIH_AWAL = 24
N_LAG = 3
SEED = 42
MODELS = ["Naive", "MA(3)", "SES", "ARIMA", "RF", "GB"]
NAMA_MODEL = {"RF": "Random Forest", "GB": "Gradient Boosting"}


# ---------------------------------------------------------------- 1. Praproses
def bersihkan_nama(s: str) -> str:
    s = re.sub(r"\s+", " ", str(s).replace("\n", " ")).strip()
    return "Umum" if s.lower().startswith("umum") else s


def muat_data(sumber) -> pd.DataFrame:
    df = pd.read_excel(sumber)
    df.columns = [c.strip() for c in df.columns]
    df = df.rename(columns={"KELOMPOK PENGELUARAN": "kelompok", "Inflasi m-to-m": "mtom",
                            "Inflasi y-on-y": "yony", "Inflasi y-to-d": "ytod",
                            "andil m-to-m": "andil_mtom", "andil y-on-y": "andil_yony"})
    df["kelompok"] = df["kelompok"].map(bersihkan_nama)
    df["tanggal"] = pd.to_datetime(dict(year=df["TAHUN"], month=df["BULAN"].map(BULAN), day=1))
    return df.sort_values(["kelompok", "tanggal"]).reset_index(drop=True)


def validasi_data(df: pd.DataFrame) -> dict:
    """Pemeriksaan kualitas data (Tabel 15 laporan)."""
    umum = df[df.kelompok == "Umum"].set_index("tanggal")["mtom"]
    jumlah_andil = df[df.kelompok != "Umum"].groupby("tanggal")["andil_mtom"].sum()
    selisih = (jumlah_andil - df[df.kelompok == "Umum"].set_index("tanggal")["andil_mtom"]).abs().max()
    detail = []
    for k, g in df.groupby("kelompok", sort=False):
        x = g.sort_values("tanggal")["mtom"].values == 0
        n0, maks, run, dalam = int(x.sum()), 0, 0, 0
        runs = []
        for v in list(x) + [False]:
            if v:
                run += 1
            else:
                if run:
                    runs.append(run)
                run = 0
        maks = max(runs) if runs else 0
        dalam = sum(r for r in runs if r >= 2)
        detail.append({"Seri": k, "Jumlah bulan nol": n0, "Rangkaian terpanjang": maks, "Bulan dalam rangkaian >= 2": dalam})
    detail = pd.DataFrame(detail)
    return {"pengamatan": len(df), "seri": df.kelompok.nunique(), "bulan": umum.shape[0],
            "kosong": int(df[["mtom", "andil_mtom"]].isna().sum().sum()),
            "duplikat": int(df.duplicated(["kelompok", "tanggal"]).sum()),
            "selisih_andil": float(selisih), "detail_nol": detail,
            "bulan_nol_rangkaian": int(detail["Bulan dalam rangkaian >= 2"].sum()),
            "rangkaian_terpanjang": int(detail["Rangkaian terpanjang"].max())}


def deret(df: pd.DataFrame) -> dict:
    out = {}
    for k, g in df.groupby("kelompok", sort=False):
        out[k] = g.sort_values("tanggal").set_index("tanggal")["mtom"].astype(float)
    return out


# ---------------------------------------------------------------- 2-3. Tren dan anomali
def tren(y: pd.Series, jendela: int = 5) -> pd.Series:
    return y.rolling(jendela, center=True, min_periods=3).median()


def skala_robust(r: np.ndarray) -> float:
    med = np.median(r)
    mad = np.median(np.abs(r - med))
    if mad > 0:
        return mad / 0.6745
    iqr = np.subtract(*np.percentile(r, [75, 25]))
    if iqr > 0:
        return iqr / 1.349
    return 1.2533 * np.mean(np.abs(r - med))


def skor_anomali(y: pd.Series):
    t = tren(y)
    r = (y - t).values
    s = skala_robust(r)
    z = (r - np.median(r)) / s if s > 0 else np.zeros_like(r)
    return t, pd.Series(z, index=y.index), s


def anomali_semua(series: dict, ambang: float = AMBANG_ANOMALI) -> pd.DataFrame:
    rows = []
    for k, y in series.items():
        t, z, _ = skor_anomali(y)
        for tgl in y.index:
            rows.append({"kelompok": k, "tanggal": tgl, "mtom": y[tgl], "tren": t[tgl], "z": z[tgl],
                         "anomali": abs(z[tgl]) > ambang})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 4. Peramalan
def f_naive(tr, h):
    return np.repeat(tr[-1], h)


def f_ma3(tr, h):
    return np.repeat(tr[-3:].mean(), h)


def _ses_alpha(tr):
    def sse(a):
        l, e = tr[0], 0.0
        for v in tr[1:]:
            e += (v - l) ** 2
            l = a * v + (1 - a) * l
        return e
    return minimize_scalar(sse, bounds=(0.0001, 0.9999), method="bounded").x


def f_ses(tr, h):
    a = _ses_alpha(tr)
    l = tr[0]
    for v in tr[1:]:
        l = a * v + (1 - a) * l
    return np.repeat(l, h)


def f_arima(tr, h):
    """ARIMA dengan orde (p,d,q) terbaik menurut AIC, p,q <= 2, d <= 1."""
    from statsmodels.tsa.arima.model import ARIMA
    terbaik, aic = None, np.inf
    for p in range(3):
        for d in range(2):
            for q in range(3):
                try:
                    m = ARIMA(tr, order=(p, d, q), trend="n" if d == 1 else "c").fit()
                    if m.aic < aic:
                        terbaik, aic = m, m.aic
                except Exception:
                    continue
    if terbaik is None:
        return f_naive(tr, h)
    return np.asarray(terbaik.forecast(h))


def _ml(model_cls, tr, h, **kw):
    X = np.array([tr[i:i + N_LAG] for i in range(len(tr) - N_LAG)])
    t = np.array(tr[N_LAG:])
    m = model_cls(random_state=SEED, **kw).fit(X, t)
    hist, out = list(tr), []
    for _ in range(h):
        p = float(m.predict(np.array(hist[-N_LAG:]).reshape(1, -1))[0])
        out.append(p)
        hist.append(p)
    return np.array(out)


def f_rf(tr, h):
    return _ml(RandomForestRegressor, tr, h, n_estimators=200)


def f_gb(tr, h):
    return _ml(GradientBoostingRegressor, tr, h, n_estimators=100)


FUNGSI = {"Naive": f_naive, "MA(3)": f_ma3, "SES": f_ses, "ARIMA": f_arima, "RF": f_rf, "GB": f_gb}


def rolling_origin(y: pd.Series, models=MODELS) -> dict:
    """MAE dan MAPE rolling-origin berjendela melebar (Hyndman & Athanasopoulos, 2021)."""
    v = y.values.astype(float)
    n = len(v)
    galat = {m: [] for m in models}
    aktual_semua = []
    for awal in range(LATIH_AWAL, n):
        h = min(HORIZON, n - awal)
        tr, te = v[:awal], v[awal:awal + h]
        aktual_semua.extend(te)
        for m in models:
            try:
                p = FUNGSI[m](tr, h)
            except Exception:
                p = f_naive(tr, h)
            galat[m].extend(list(te - p))
    a = np.array(aktual_semua)
    hasil = {}
    for m in models:
        e = np.array(galat[m])
        nz = a != 0
        hasil[m] = {"MAE": float(np.mean(np.abs(e))),
                    "MAPE": float(np.mean(np.abs(e[nz] / a[nz])) * 100) if nz.any() else np.nan}
    return hasil


def proyeksi(y: pd.Series, model: str, h: int = HORIZON) -> pd.Series:
    p = FUNGSI[model](y.values.astype(float), h)
    idx = pd.date_range(y.index[-1] + pd.offsets.MonthBegin(1), periods=h, freq="MS")
    return pd.Series(p, index=idx)


# ---------------------------------------------------------------- 5. Status
def tentukan_status(y: pd.Series, proy: pd.Series, ambang: float = AMBANG_ANOMALI) -> tuple:
    t, z, s = skor_anomali(y)
    med_seri = float(np.median(y.values))
    z_proy = (proy.values - med_seri) / s if s > 0 else np.zeros(len(proy))
    z_akhir = float(z.iloc[-1])
    z_proy_maks = float(np.max(np.abs(z_proy)))
    if abs(z_akhir) > ambang or z_proy_maks > ambang:
        return "Siaga", z_akhir, z_proy_maks
    if (np.abs(z.iloc[-3:]) > ambang).any() or abs(z_akhir) > AMBANG_WASPADA or z_proy_maks > AMBANG_WASPADA:
        return "Waspada", z_akhir, z_proy_maks
    return "Aman", z_akhir, z_proy_maks


def jalankan_semua(df: pd.DataFrame, models=MODELS) -> dict:
    series = deret(df)
    hasil_mae, ringkas, proyeksi_d = {}, [], {}
    for k, y in series.items():
        ev = rolling_origin(y, models)
        hasil_mae[k] = ev
        terbaik = min(models, key=lambda m: ev[m]["MAE"])
        pr = proyeksi(y, terbaik)
        proyeksi_d[k] = pr
        status, za, zp = tentukan_status(y, pr)
        ringkas.append({"Seri": k, "Model": terbaik, "MAE terpilih": ev[terbaik]["MAE"],
                        "MAE Naive": ev["Naive"]["MAE"], "Status": status,
                        "z bulan terakhir": za, "z proyeksi maks": zp})
    return {"series": series, "mae": hasil_mae, "ringkas": pd.DataFrame(ringkas), "proyeksi": proyeksi_d}

"""HRN lightning peaks and NCK frequency/amplitude descriptive analysis."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
PRODUCTS = ["MTG_max_flash", "MTG_max_group", "WWLLN_max"]


def weighted_corr(x, y, months, weights):
    """Paired Pearson r, using resample frequencies and refitting all means."""
    ok = np.isfinite(x) & np.isfinite(y)
    x, y, weights = x[ok], y[ok], weights[:, ok]
    groups = pd.get_dummies(months[ok], dtype=float).to_numpy()
    n = weights @ groups
    sx, sy = weights @ (x[:, None] * groups), weights @ (y[:, None] * groups)
    def centered_product(a, b, sa, sb):
        correction = np.divide(sa * sb, n, out=np.zeros_like(n), where=n > 0)
        return weights @ (a * b) - correction.sum(axis=1)
    xx = centered_product(x, x, sx, sx)
    yy = centered_product(y, y, sy, sy)
    xy = centered_product(x, y, sx, sy)
    return xy / np.sqrt(xx * yy)


def paired_weights(n, block=7, seed=7301, draws=5000):
    """Row 0 is original data. Subsequent rows are nonwrapping moving-block replicates."""
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n - block + 1, size=(draws, (n+block-1)//block))
    ix = (starts[:, :, None] + np.arange(block)).reshape(draws, -1)[:, :n]
    w = np.zeros((draws+1, n))
    w[0] = 1
    np.add.at(w, (np.arange(1, draws+1)[:, None], ix), 1)
    return w


def interval(values):
    low, high = np.quantile(values[1:], [.025, .975])
    return dict(r=values[0], low=low, high=high)


def hrn():
    d = pd.read_csv(DATA / "hrn.csv", parse_dates=["date"])
    assert d.date.diff()[1:].eq(pd.Timedelta(days=1)).all()
    w = paired_weights(len(d))
    month = d.date.dt.month.to_numpy()
    x = d.SR_max.to_numpy()
    results = {}
    for product in PRODUCTS:
        y = d[product].to_numpy()
        raw = weighted_corr(x, y, np.zeros(len(d)), w)
        centered = weighted_corr(x, y, month, w)
        lag = (pd.to_datetime(d.SR_max_ts) - pd.to_datetime(d[product + "_ts"])).dt.total_seconds() / 60
        assert np.array_equal(lag.notna(), np.isfinite(x) & np.isfinite(y))
        assert lag.dropna().mod(12).eq(0).all()
        n = int(lag.count())
        results[product] = dict(
            pairs=n, missing=len(d)-n, raw=interval(raw), month_centered=interval(centered),
            same_bin=int(lag.eq(0).sum()), within_60_min=int(lag.abs().le(60).sum()),
            median_abs_minutes=lag.abs().median(), median_signed_minutes=lag.median(),
            q25_signed_minutes=lag.quantile(.25), q75_signed_minutes=lag.quantile(.75),
            centered_spearman=d.SR_max.sub(d.SR_max.where(d[product].notna()).groupby(month).transform("mean"))
                .corr(d[product].sub(d[product].where(d.SR_max.notna()).groupby(month).transform("mean")), method="spearman"))
    return results


def nck():
    d = pd.read_csv(DATA / "nck.csv", parse_dates=["timestamp"]).set_index("timestamp")
    r = []
    for i in range(1, 4):
        f, a = d["f" + str(i)], d["a" + str(i)]
        assert f.notna().equals(a.notna())
        def center(s):
            return s - s.groupby(s.index.date).transform("mean")
        r.append(dict(mode=i, pairs=int(f.count()), missing=int(f.isna().sum()),
                      median_hz=f.median(), min_hz=f.min(), max_hz=f.max(), amplitude_median=a.median(),
                      amplitude_min=a.min(), amplitude_max=a.max(),
                      peak_frequency_times=list(f.index[f == f.max()].astype(str)),
                      peak_amplitude_times=list(a.index[a == a.max()].astype(str)),
                      hz_at_max_amplitude=f[a == a.max()].tolist(), r=f.corr(a),
                      day_centered_r=center(f).corr(center(a))))
    return r


def dpfv():
    d = pd.read_csv(DATA / "nck-dpfv.csv", parse_dates=["date"]).set_index("date")
    table = []
    for mode in ["1", "2"]:
        observed = d["jan"+mode].notna()
        assert observed.equals(d["jul"+mode].notna())
        uncertain = d["flag"+mode].eq(1)
        rows = pd.DataFrame(dict(expected=1, available=observed.astype(int),
                                 uncertain_present=(uncertain & observed).astype(int),
                                 missing=(~observed).astype(int)))
        for freq in ("%Y", "%Y-%m"):
            grouped = rows.groupby(d.index.strftime(freq)).sum()
            grouped["availability_pct"] = (100 * grouped.available / grouped.expected).round(3)
            grouped["mode"] = mode
            table.append(grouped)
    pd.concat(table).to_csv(DATA / "nck-dpfv-availability.csv", index_label="period")
    return dict(both_missing=int(d[["jan1","jan2"]].isna().all(axis=1).sum()),
                either_missing=int(d[["jan1","jan2"]].isna().any(axis=1).sum()))


if __name__ == "__main__":
    results = dict(hrn=hrn(), nck=nck(), dpfv=dpfv(),
                   uncertainty="HRN descriptive 95% paired moving-block percentiles, 7 days, 5000 draws, seed 7301. Month means refitted. No significance tests.",
                   lag_minutes="HRN peak time minus lightning peak time, UT")
    (DATA / "physics-study.json").write_text(json.dumps(results, allow_nan=False, indent=2) + "\n")

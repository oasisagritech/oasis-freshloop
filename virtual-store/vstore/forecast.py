"""Monthly price forecasts with honest scoring.

Models (all on log prices, so errors read as percentages):
- naive:            last observed value
- seasonal_naive:   value 12 months before the target month (the baseline)
- snaive_infl:      seasonal naive scaled by the last 12 months of food CPI
- holt_winters:     additive Holt-Winters on log price, damped trend,
                    smoothing constants chosen by in-sample one-step error
- ridge:            direct multi-horizon ridge regression on recent lags,
                    same-month-last-year, food inflation and target-month
                    dummies (one model per horizon) -- the "ML" entrant
- ensemble:         mean of snaive_infl, holt_winters and ridge (in logs)

Scoring is rolling-origin: at every origin the models see only data up to
that month. Prediction intervals come from the empirical quantiles of each
model's own past errors at that horizon (errors from earlier origins only),
so their coverage can itself be checked out of sample.
"""
import math

import numpy as np

from .data import mstr

MODELS = ["naive", "seasonal_naive", "snaive_infl", "holt_winters", "ridge", "ensemble"]


def fill_gaps(series, k0, k1):
    """Return dense log array for k0..k1 (log-linear bridge over gaps) and a mask
    of observed months."""
    ks = list(range(k0, k1 + 1))
    obs = np.array([k in series for k in ks])
    y = np.full(len(ks), np.nan)
    for i, k in enumerate(ks):
        if k in series:
            y[i] = math.log(series[k])
    idx = np.where(obs)[0]
    y = np.interp(np.arange(len(ks)), idx, y[idx])
    return ks, y, obs


# ---------- individual models: f(y[:t+1], cpi_log[:t+1], months, H) -> log forecasts 1..H

def f_naive(y, c, mo, H):
    return np.repeat(y[-1], H)


def f_snaive(y, c, mo, H):
    return np.array([y[len(y) - 1 + h - 12 * math.ceil(h / 12)] for h in range(1, H + 1)])


def f_snaive_infl(y, c, mo, H):
    infl = c[-1] - c[-13]                       # last 12 months of food CPI, log
    return np.array([y[len(y) - 1 + h - 12 * math.ceil(h / 12)] + infl * math.ceil(h / 12)
                     for h in range(1, H + 1)])


def _hw_run(y, alpha, beta, gamma, phi, m=12):
    n = len(y)
    level = y[:m].mean()
    trend = (y[m:2 * m].mean() - y[:m].mean()) / m
    season = list(y[:m] - level)
    sse = 0.0
    for t in range(m, n):
        s = season[t - m]
        pred = level + phi * trend + s
        e = y[t] - pred
        sse += e * e
        new_level = alpha * (y[t] - s) + (1 - alpha) * (level + phi * trend)
        trend = beta * (new_level - level) + (1 - beta) * phi * trend
        season.append(gamma * (y[t] - new_level) + (1 - gamma) * s)
        level = new_level
    return sse, level, trend, season


def f_holt_winters(y, c, mo, H, grid=None):
    grid = grid or [(a, b, g) for a in (0.2, 0.4, 0.6, 0.8) for b in (0.01, 0.05)
                    for g in (0.05, 0.15, 0.3)]
    phi = 0.9
    best = None
    for a, b, g in grid:
        sse, L, T, S = _hw_run(y, a, b, g, phi)
        if best is None or sse < best[0]:
            best = (sse, L, T, S)
    _, L, T, S = best
    n = len(y)
    out = []
    for h in range(1, H + 1):
        damp = sum(phi ** i for i in range(1, h + 1))
        out.append(L + damp * T + S[n - 12 + (h - 1) % 12])
    return np.array(out)


def _ridge_features(y, c, mo, t, h):
    """Features known at origin t for target t+h."""
    m_target = (mo[t] + h) % 12
    dummies = [1.0 if m_target == j else 0.0 for j in range(1, 12)]
    same_month = y[t + h - 12 * math.ceil(h / 12)]
    return [y[t] - y[t - 1], y[t] - y[t - 3], y[t] - y[t - 12],
            same_month - y[t], c[t] - c[t - 12]] + dummies


def f_ridge(y, c, mo, H, lam=3.0, min_rows=36):
    n = len(y)
    out = []
    for h in range(1, H + 1):
        X, Y = [], []
        for t in range(13, n - h):
            X.append(_ridge_features(y, c, mo, t, h))
            Y.append(y[t + h] - y[t])
        if len(X) < min_rows:
            out.append(f_snaive_infl(y, c, mo, H)[h - 1])
            continue
        X, Y = np.array(X), np.array(Y)
        mu, sd = X.mean(0), X.std(0) + 1e-9
        Z = (X - mu) / sd
        ym = Y.mean()
        beta = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (Y - ym))
        z = (np.array(_ridge_features(y, c, mo, n - 1, h)) - mu) / sd
        out.append(y[-1] + ym + z @ beta)
    return np.array(out)


FUNCS = {"naive": f_naive, "seasonal_naive": f_snaive, "snaive_infl": f_snaive_infl,
         "holt_winters": f_holt_winters, "ridge": f_ridge}


def forecast_all(y, c, mo, H):
    out = {m: FUNCS[m](y, c, mo, H) for m in FUNCS}
    out["ensemble"] = (out["snaive_infl"] + out["holt_winters"] + out["ridge"]) / 3
    return out


# ---------- rolling-origin evaluation

def rolling_eval(series, cpi_food, first_origin, last_origin, H=12, min_train=60):
    """Rolling-origin backtest.

    series: {month_key: price}; cpi_food: {month_key: index}.
    Returns a list of dicts: origin, model, h, target, forecast, actual, err (log).
    Targets that were not observed (gaps) are skipped.
    """
    k0 = min(series)
    k1 = max(series)
    ks, y, obs = fill_gaps(series, k0, k1)
    c = np.array([math.log(cpi_food[k]) for k in ks])
    mo = np.array([k % 12 + 1 for k in ks])
    rows = []
    for origin in range(first_origin, last_origin + 1):
        t = ks.index(origin)
        if t + 1 < min_train:
            continue
        fc = forecast_all(y[:t + 1], c[:t + 1], mo[:t + 1], H)
        for h in range(1, H + 1):
            if t + h >= len(ks) or not obs[t + h]:
                continue
            for m in MODELS:
                rows.append({"origin": origin, "model": m, "h": h, "target": ks[t + h],
                             "forecast": float(fc[m][h - 1]), "actual": float(y[t + h]),
                             "err": float(y[t + h] - fc[m][h - 1])})
    return rows


def interval_from_errors(errs, level):
    """Empirical (lo, hi) quantiles of log errors for a central interval."""
    if len(errs) < 24:
        return None
    a = (1 - level) / 2
    return float(np.quantile(errs, a)), float(np.quantile(errs, 1 - a))


def score(rows, horizons=(1, 3, 6, 12), level=0.8, history=None):
    """Per model and horizon: MAPE %, median APE %, MAE relative to seasonal
    naive, and out-of-sample coverage of the empirical `level` interval.

    history: optional larger set of rows (e.g. all origins) from which interval
    widths are taken; only errors whose target month is known at the origin
    being scored are used."""
    history = history if history is not None else rows
    hist_by = {}
    for r in history:
        hist_by.setdefault((r["model"], r["h"]), []).append(r)
    out = {}
    by = {}
    for r in rows:
        by.setdefault((r["model"], r["h"]), []).append(r)
    for (m, h), rs in by.items():
        if h not in horizons:
            continue
        ape = [abs(math.exp(r["actual"]) - math.exp(r["forecast"])) / math.exp(r["actual"])
               for r in rs]
        mae_log = sum(abs(r["err"]) for r in rs) / len(rs)
        base = by[("seasonal_naive", h)]
        base_mae = sum(abs(r["err"]) for r in base) / len(base)
        # Coverage: for each origin, interval from errors at strictly earlier origins
        # whose target month is already known at this origin.
        hits = n = 0
        rs_sorted = sorted(rs, key=lambda r: r["origin"])
        hist = hist_by.get((m, h), [])
        for r in rs_sorted:
            past = [p["err"] for p in hist if p["target"] <= r["origin"]]
            iv = interval_from_errors(past, level)
            if iv is None:
                continue
            n += 1
            hits += iv[0] <= r["err"] <= iv[1]
        out[(m, h)] = {"n": len(rs), "mape": 100 * sum(ape) / len(ape),
                       "mdape": 100 * float(np.median(ape)),
                       "relmae_vs_snaive": mae_log / base_mae,
                       "coverage": (100 * hits / n) if n else None, "coverage_n": n}
    return out


def forecast_with_intervals(series, cpi_food, origin, H, rows, model, levels=(0.8, 0.95)):
    """Point forecast plus empirical intervals for months origin+1..origin+H,
    using only errors from `rows` whose target month is <= origin."""
    k0 = min(series)
    ks, y, obs = fill_gaps({k: v for k, v in series.items() if k <= origin}, k0, origin)
    c = np.array([math.log(cpi_food[k]) for k in ks])
    mo = np.array([k % 12 + 1 for k in ks])
    fc = forecast_all(y, c, mo, H)[model]
    out = []
    for h in range(1, H + 1):
        errs = [r["err"] for r in rows if r["model"] == model and r["h"] == h
                and r["target"] <= origin]
        row = {"month": mstr(origin + h), "k": origin + h, "point": math.exp(fc[h - 1])}
        for lv in levels:
            iv = interval_from_errors(errs, lv)
            if iv:
                row[f"lo{int(lv * 100)}"] = math.exp(fc[h - 1] + iv[0])
                row[f"hi{int(lv * 100)}"] = math.exp(fc[h - 1] + iv[1])
        out.append(row)
    return out

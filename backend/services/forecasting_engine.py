"""Weather-driven probabilistic time-series forecasting & multi-model backtest engine.

Models compared on the same strict causal train/calibration/holdout split (zero data leakage):
1. Baseline: 7-day same-hour rolling mean + Split Conformal
2. Ridge-Fourier: Regularized linear weather + harmonic model + Split Conformal
3. GBR-CQR: GradientBoostingRegressor quantile models (P10/P50/P90) + Monotone Rearrangement
            + Conformalized Quantile Regression (CQR) finite-sample calibration.

Evaluates MAPE, RMSE, Pinball Loss, CRPS, Winkler Score, PICP (Coverage), and PINAW (Sharpness).
"""
from __future__ import annotations

import math
import time
from typing import Any

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from backend.services import park_db


def _pinball(y: np.ndarray, q_hat: np.ndarray, tau: float) -> float:
    diff = y - q_hat
    return float(np.mean(np.maximum(tau * diff, (tau - 1.0) * diff)))


def _winkler_score(y: np.ndarray, lo: np.ndarray, hi: np.ndarray, alpha: float = 0.2) -> float:
    width = hi - lo
    below = np.maximum(0.0, lo - y) * (2.0 / alpha)
    above = np.maximum(0.0, y - hi) * (2.0 / alpha)
    return float(np.mean(width + below + above))


def _crps_approx(y: np.ndarray, p10: np.ndarray, p50: np.ndarray, p90: np.ndarray) -> float:
    """Approximated CRPS via weighted quantile pinball integral across P10, P50, P90."""
    return round(2.0 * (0.25 * _pinball(y, p10, 0.1) + 0.50 * _pinball(y, p50, 0.5) + 0.25 * _pinball(y, p90, 0.9)), 2)


def _build_features(rows: list[dict[str, Any]], target: str) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Build strictly causal lag + meteorological + calendar features."""
    names = [
        "hour_sin", "hour_cos", "is_weekend", "ghi_w_m2", "ambient_temp_c",
        "cooling_deg", "wind_cubic", "cloud_cover", "lag_24", "lag_48", "lag_168",
    ]
    n = len(rows)
    vals = [float(r[target]) for r in rows]
    X, y = [], []
    for i in range(168, n):
        r = rows[i]
        h = int(r["hour"])
        temp = float(r["ambient_temp_c"])
        ws = float(r["wind_speed_ms"])
        X.append([
            math.sin(2.0 * math.pi * h / 24.0),
            math.cos(2.0 * math.pi * h / 24.0),
            float(r["is_weekend"]),
            float(r["ghi_w_m2"]),
            temp,
            max(0.0, temp - 22.0) ** 1.5,
            (min(11.5, max(0.0, ws - 3.0)) ** 2.5),
            float(r["cloud_cover"]),
            vals[i - 24],
            vals[i - 48],
            vals[i - 168],
        ])
        y.append(vals[i])
    return np.asarray(X, dtype=float), np.asarray(y, dtype=float), names


def run_probabilistic_forecast(
    day: str | None = None,
    target: str = "load_kw",
    alpha: float = 0.2,
) -> dict[str, Any]:
    """Run causal multi-model probabilistic forecast (P10/P50/P90) for a holdout day."""
    t0 = time.perf_counter()
    if target not in ("load_kw", "pv_kw", "wind_kw"):
        raise ValueError("预测目标仅支持 load_kw / pv_kw / wind_kw")

    days = park_db.list_days()
    target_day = day or days[-1]
    if target_day not in days:
        raise ValueError(f"数据库中不存在日期 {target_day}")

    # Load up to 45 days ending on target_day for fast (<120ms) CPU training + CQR calibration
    rows = park_db.fetch_joined_hourly(end_day=target_day, limit_days=45)
    if len(rows) < 24 * 12:
        raise ValueError("历史样本不足 12 天，无法执行训练/校准/留出三段分割")

    X_all, y_all, feat_names = _build_features(rows, target)
    holdout_rows = rows[-24:]
    # Split indices: last 24h = holdout test, preceding 7*24h = conformal calibration, earlier = training
    n_test = 24
    n_cal = min(7 * 24, max(48, len(y_all) // 4))
    n_train = len(y_all) - n_test - n_cal

    X_train, y_train = X_all[:n_train], y_all[:n_train]
    X_cal, y_cal = X_all[n_train : n_train + n_cal], y_all[n_train : n_train + n_cal]
    X_test, y_test = X_all[-n_test:], y_all[-n_test:]

    # --- Model 1: Baseline 7d Same-Hour Mean + Split Conformal ---
    hist_for_base = rows[:-24][-168:]
    base_p50, base_res = [], []
    for r in holdout_rows:
        h = int(r["hour"])
        peers = [float(p[target]) for p in hist_for_base if int(p["hour"]) == h]
        mu = sum(peers) / max(1, len(peers))
        base_p50.append(mu)
        for pv in peers:
            base_res.append(abs(pv - mu))
    base_p50_arr = np.asarray(base_p50, dtype=float)
    q_base = float(np.quantile(base_res, min(0.99, (1.0 - alpha) * (1.0 + 1.0 / max(1, len(base_res))))))
    base_p10 = np.maximum(0.0, base_p50_arr - q_base)
    base_p90 = base_p50_arr + q_base

    # --- Model 2: Ridge-Fourier Weather Linear + Split Conformal ---
    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_train)
    X_cal_s = scaler.transform(X_cal)
    X_te_s = scaler.transform(X_test)
    ridge = Ridge(alpha=2.0)
    ridge.fit(X_tr_s, y_train)
    ridge_cal_pred = np.maximum(0.0, ridge.predict(X_cal_s))
    ridge_res = np.abs(y_cal - ridge_cal_pred)
    q_ridge = float(np.quantile(ridge_res, min(0.99, (1.0 - alpha) * (1.0 + 1.0 / len(ridge_res)))))
    ridge_p50 = np.maximum(0.0, ridge.predict(X_te_s))
    ridge_p10 = np.maximum(0.0, ridge_p50 - q_ridge)
    ridge_p90 = ridge_p50 + q_ridge

    # --- Model 3: GBR Quantile Regression + Monotone Rearrangement + CQR ---
    gbr_kwargs = dict(n_estimators=55, max_depth=3, learning_rate=0.08, random_state=42)
    m_lo = GradientBoostingRegressor(loss="quantile", alpha=alpha / 2.0, **gbr_kwargs).fit(X_train, y_train)
    m_mid = GradientBoostingRegressor(loss="quantile", alpha=0.5, **gbr_kwargs).fit(X_train, y_train)
    m_hi = GradientBoostingRegressor(loss="quantile", alpha=1.0 - alpha / 2.0, **gbr_kwargs).fit(X_train, y_train)

    # CQR conformity scores on calibration split: E_i = max(lo_i - y_i, y_i - hi_i)
    cal_lo = m_lo.predict(X_cal)
    cal_hi = m_hi.predict(X_cal)
    cal_scores = np.maximum(cal_lo - y_cal, y_cal - cal_hi)
    q_cqr = float(np.quantile(cal_scores, min(0.99, (1.0 - alpha) * (1.0 + 1.0 / len(cal_scores)))))

    raw_lo = m_lo.predict(X_test) - q_cqr
    raw_mid = m_mid.predict(X_test)
    raw_hi = m_hi.predict(X_test) + q_cqr

    # Monotone rearrangement across quantile axis + physical non-negativity (+ zero nighttime PV)
    stacked = np.sort(np.vstack([raw_lo, raw_mid, raw_hi]), axis=0)
    cqr_p10 = np.maximum(0.0, stacked[0])
    cqr_p50 = np.maximum(0.0, stacked[1])
    cqr_p90 = np.maximum(0.0, stacked[2])
    if target == "pv_kw":
        for i, r in enumerate(holdout_rows):
            if float(r["ghi_w_m2"]) <= 1.0:
                cqr_p10[i] = cqr_p50[i] = cqr_p90[i] = 0.0
                ridge_p10[i] = ridge_p50[i] = ridge_p90[i] = 0.0

    def evaluate(name: str, p10: np.ndarray, p50: np.ndarray, p90: np.ndarray) -> dict[str, Any]:
        y_range = max(1.0, float(np.max(y_test) - np.min(y_test)))
        rmse = float(np.sqrt(np.mean((y_test - p50) ** 2)))
        nonzero = y_test > 25.0
        mape = float(np.mean(np.abs(y_test[nonzero] - p50[nonzero]) / y_test[nonzero]) * 100.0) if np.any(nonzero) else 0.0
        picp = float(np.mean((y_test >= p10) & (y_test <= p90)) * 100.0)
        pinaw = float(np.mean(p90 - p10) / y_range * 100.0)
        return {
            "model": name,
            "mape_pct": round(mape, 2),
            "rmse_kw": round(rmse, 1),
            "pinball_p50": round(_pinball(y_test, p50, 0.5), 2),
            "crps_kw": _crps_approx(y_test, p10, p50, p90),
            "winkler_kw": round(_winkler_score(y_test, p10, p90, alpha), 1),
            "coverage_picp_pct": round(picp, 1),
            "sharpness_pinaw_pct": round(pinaw, 1),
            "avg_width_kw": round(float(np.mean(p90 - p10)), 1),
        }

    leaderboard = [
        evaluate("GBR-CQR (气象分位数+共形校准)", cqr_p10, cqr_p50, cqr_p90),
        evaluate("Ridge-Fourier (气象谐波线性)", ridge_p10, ridge_p50, ridge_p90),
        evaluate("Baseline (近7日同小时均值)", base_p10, base_p50_arr, base_p90),
    ]

    # Feature importance from median GBR model
    label_map = {
        "hour_sin": "昼夜周期 sin", "hour_cos": "昼夜周期 cos", "is_weekend": "工作日/周末",
        "ghi_w_m2": "水平总辐照度 GHI", "ambient_temp_c": "环境温度 °C", "cooling_deg": "制冷度日 CDD",
        "wind_cubic": "风速物理立方项", "cloud_cover": "云量遮蔽系数",
        "lag_24": "前1日同时刻滞后", "lag_48": "前2日同时刻滞后", "lag_168": "上周同时刻滞后",
    }
    fi = sorted(
        [{"feature": label_map[n], "importance_pct": round(float(imp) * 100.0, 1)} for n, imp in zip(feat_names, m_mid.feature_importances_)],
        key=lambda x: x["importance_pct"],
        reverse=True,
    )[:7]

    series = []
    for i, r in enumerate(holdout_rows):
        series.append({
            "hour": r["timestamp"][11:16],
            "actual_kw": round(float(y_test[i]), 1),
            "cqr_p10_kw": round(float(cqr_p10[i]), 1),
            "cqr_p50_kw": round(float(cqr_p50[i]), 1),
            "cqr_p90_kw": round(float(cqr_p90[i]), 1),
            "ridge_p50_kw": round(float(ridge_p50[i]), 1),
            "baseline_p50_kw": round(float(base_p50_arr[i]), 1),
            "ghi_w_m2": r["ghi_w_m2"],
            "ambient_temp_c": r["ambient_temp_c"],
            "wind_speed_ms": r["wind_speed_ms"],
        })

    return {
        "day": target_day,
        "target": target,
        "target_label": {"load_kw": "园区总负荷", "pv_kw": "屋顶光伏出力", "wind_kw": "分散式风电出力"}[target],
        "weather_summary": park_db.fetch_day_weather_summary(target_day),
        "split": {"train_hours": n_train, "calibration_hours": n_cal, "holdout_hours": n_test},
        "target_coverage_pct": round((1.0 - alpha) * 100.0, 0),
        "cqr_shift_kw": round(q_cqr, 2),
        "leaderboard": leaderboard,
        "feature_importance": fi,
        "series": series,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "method_note": "严格时间因果三段分割（训练/共形校准/留出测试零泄漏）；推理期强制分位数单调重排与夜间零光伏物理约束。",
    }

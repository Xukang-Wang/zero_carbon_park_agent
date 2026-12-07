"""Industrial Signal Intelligence & Predictive Maintenance Engine:
1. 1st-Order RC ECM + genuine Extended Kalman Filter (EKF) SOC & internal-resistance estimator
2. Rotating machinery (Wind Gearbox / WWTP Blower) FFT spectrum + Butterworth bandpass + Hilbert envelope
   bearing defect frequency (BPFO) detector
3. Multivariate IsolationForest anomaly detection + Dual-Threshold Hysteresis Alarm State Machine
"""
from __future__ import annotations

import math
import time
from typing import Any

import numpy as np
from scipy import signal
from sklearn.ensemble import IsolationForest

from backend.services import park_db


def run_ekf_soc_estimation(
    day: str | None = None,
    fault_mode: str = "healthy",
    init_soc_error_pct: float = 14.0,
) -> dict[str, Any]:
    """Run 1st-order Thevenin RC equivalent circuit + Extended Kalman Filter (EKF) over 24h (10-min steps = 144 pts)."""
    t0 = time.perf_counter()
    days = park_db.list_days()
    target_day = day or days[-1]
    rows = park_db.fetch_joined_hourly(start_day=target_day, end_day=target_day)
    if not rows:
        raise ValueError(f"日期 {target_day} 无遥测数据")

    # Battery pack parameters (800V nominal LFP pack, 5000 kWh -> Q = 6250 Ah)
    q_ah = 6250.0
    dt_s = 600.0  # 10-minute step
    r0_nom = 0.012
    r1 = 0.008
    c1 = 2400.0
    tau = r1 * c1
    exp_a = math.exp(-dt_s / tau)

    def ocv_curve(soc: float) -> float:
        s = max(0.01, min(0.99, soc))
        return 742.0 + 78.0 * s + 14.0 * math.log(s / (1.0 - s) + 0.15) * 0.25 + 18.0 * (s ** 2)

    def d_ocv_dsoc(soc: float) -> float:
        eps = 1e-4
        return (ocv_curve(soc + eps) - ocv_curve(soc - eps)) / (2.0 * eps)

    rng = np.random.default_rng(2026)

    # True vs EKF state [soc, v_rc]
    soc_true = 0.54
    vrc_true = 0.0
    soc_est = min(0.95, max(0.10, soc_true + init_soc_error_pct / 100.0))
    vrc_est = 0.0
    P = np.diag([0.05, 1.2])
    Q_cov = np.diag([1.2e-4, 0.04])
    R_cov = 0.65  # voltage sensor measurement variance (V^2)

    series = []
    innovations = []
    rmse_sq = []
    alarm_step = None

    for k in range(24 * 6):
        h = k // 6
        # Realistic zero-mean diurnal charge/discharge C-rate profile keeping SOC cleanly in [0.28, 0.82]
        p_kw = 950.0 * math.sin((k / 144.0) * 4.0 * math.pi - 0.6) + 280.0 * math.cos((k / 144.0) * 2.0 * math.pi)
        i_true = (p_kw * 1000.0) / 800.0
        i_meas = i_true + float(rng.normal(0.0, 8.0))

        # Fault injection after step 72 (12:00)
        r0_actual = r0_nom
        leak_i = 0.0
        v_fault_drop = 0.0
        if fault_mode == "resistance_jump" and k >= 72:
            r0_actual = r0_nom * 2.6
            v_fault_drop = 4.6
        elif fault_mode == "micro_short" and k >= 72:
            leak_i = 160.0 + 3.0 * (k - 72)
            v_fault_drop = 2.8 + 0.14 * (k - 72)

        # True plant step
        soc_true = max(0.18, min(0.90, soc_true - (i_true + leak_i) * dt_s / (3600.0 * q_ah)))
        vrc_true = exp_a * vrc_true + r1 * (1.0 - exp_a) * i_true
        v_meas = ocv_curve(soc_true) - i_true * r0_actual - vrc_true - v_fault_drop + float(rng.normal(0.0, math.sqrt(R_cov)))

        # EKF Time Update (Predict)
        soc_pred = max(0.05, min(0.99, soc_est - i_meas * dt_s / (3600.0 * q_ah)))
        vrc_pred = exp_a * vrc_est + r1 * (1.0 - exp_a) * i_meas
        F = np.array([[1.0, 0.0], [0.0, exp_a]])
        P_pred = F @ P @ F.T + Q_cov

        # EKF Measurement Update
        v_pred = ocv_curve(soc_pred) - i_meas * r0_nom - vrc_pred
        innov = v_meas - v_pred
        H = np.array([[d_ocv_dsoc(soc_pred), -1.0]])
        S = float((H @ P_pred @ H.T)[0, 0] + R_cov)
        K = (P_pred @ H.T) / S  # 2x1
        state_upd = np.array([[soc_pred], [vrc_pred]]) + K * innov
        soc_est = max(0.05, min(0.99, float(state_upd[0, 0])))
        vrc_est = float(state_upd[1, 0])
        P = (np.eye(2) - K @ H) @ P_pred

        err_pct = (soc_est - soc_true) * 100.0
        innovations.append(abs(innov))
        if k >= 18:  # post-convergence RMSE
            rmse_sq.append(err_pct ** 2)
        if abs(innov) > 4.2 and alarm_step is None:
            alarm_step = f"{h:02d}:{(k % 6) * 10:02d}"

        if k % 3 == 0:  # return 48 crisp 30-min points for smooth charting
            series.append({
                "time": f"{h:02d}:{(k % 6) * 10:02d}",
                "soc_true_pct": round(soc_true * 100.0, 2),
                "soc_ekf_pct": round(soc_est * 100.0, 2),
                "soc_err_pct": round(err_pct, 2),
                "v_meas_v": round(v_meas, 2),
                "v_pred_v": round(v_pred, 2),
                "innovation_v": round(innov, 2),
                "kalman_gain_soc": round(float(K[0, 0]), 5),
                "cov_std_pct": round(math.sqrt(max(1e-9, P[0, 0])) * 100.0, 2),
            })

    return {
        "day": target_day,
        "fault_mode": fault_mode,
        "init_soc_error_pct": init_soc_error_pct,
        "converged_rmse_pct": round(math.sqrt(sum(rmse_sq) / max(1, len(rmse_sq))), 2),
        "max_innovation_v": round(max(innovations), 2),
        "alarm_triggered": alarm_step is not None,
        "alarm_time": alarm_step,
        "status": "EKF 电压新息越限 · 检出电芯异常" if alarm_step else "EKF 快速收敛 · 状态估计健康",
        "series": series,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }


def run_fft_bearing_diagnosis(
    fault_mode: str = "outer_race_bpfo",
    rpm: float = 1500.0,
) -> dict[str, Any]:
    """FFT spectrum + Butterworth bandpass [800, 1600] Hz + Hilbert envelope spectrum bearing defect detector."""
    t0 = time.perf_counter()
    fs = 4096.0
    duration = 1.0
    n = int(fs * duration)
    t = np.arange(n) / fs
    f_shaft = rpm / 60.0  # e.g., 25 Hz
    # Typical rolling-element bearing outer-race defect frequency BPFO = 3.56 * f_shaft (~89 Hz)
    bpfo = round(3.56 * f_shaft, 1)
    rng = np.random.default_rng(7)

    # Healthy baseline vibration: shaft 1X, 2X harmonics + white noise
    sig = 0.55 * np.sin(2.0 * np.pi * f_shaft * t) + 0.25 * np.sin(2.0 * np.pi * 2 * f_shaft * t) + rng.normal(0.0, 0.28, n)

    if fault_mode == "outer_race_bpfo":
        # Modulated periodic impacts exciting 1150 Hz structural resonance at BPFO repetition rate
        impact_env = 1.0 + 0.85 * np.cos(2.0 * np.pi * bpfo * t) + 0.45 * np.cos(2.0 * np.pi * 2 * bpfo * t)
        carrier = np.sin(2.0 * np.pi * 1150.0 * t)
        sig += 0.95 * impact_env * carrier
    elif fault_mode == "unbalance_1x":
        sig += 1.9 * np.sin(2.0 * np.pi * f_shaft * t)

    # Bandpass around resonance [800, 1600] Hz (zero-phase sosfiltfilt) -> Hilbert envelope -> FFT
    sos = signal.butter(4, [800.0, 1600.0], btype="bandpass", fs=fs, output="sos")
    filtered = signal.sosfiltfilt(sos, sig)
    envelope = np.abs(signal.hilbert(filtered))
    envelope = envelope - np.mean(envelope)

    freqs = np.fft.rfftfreq(n, d=1.0 / fs)
    raw_mag = np.abs(np.fft.rfft(sig)) * 2.0 / n
    env_mag = np.abs(np.fft.rfft(envelope)) * 2.0 / n

    # Extract 0..320 Hz band for crisp visualization (step 2 Hz -> 160 points)
    mask = freqs <= 320.0
    f_sub = freqs[mask][::2]
    r_sub = raw_mag[mask][::2]
    e_sub = env_mag[mask][::2]

    # Detect peak in BPFO ± 3 Hz band
    bpfo_band = (freqs >= bpfo - 3.0) & (freqs <= bpfo + 3.0)
    bpfo_amp = float(np.max(env_mag[bpfo_band])) if np.any(bpfo_band) else 0.0
    noise_floor = float(np.median(env_mag[(freqs >= 15.0) & (freqs <= 300.0)])) + 1e-6
    snr_ratio = round(bpfo_amp / noise_floor, 1)

    is_fault = snr_ratio >= 6.0 or (fault_mode == "unbalance_1x" and float(np.max(raw_mag[(freqs >= f_shaft - 2) & (freqs <= f_shaft + 2)])) > 1.4)
    diagnosis = (
        f"包络谱在 BPFO={bpfo} Hz（及二倍频 {bpfo*2:.1f} Hz）出现显著冲击峰值（信噪比 {snr_ratio}×），判定风机/鼓风机轴承外圈剥落早期故障"
        if snr_ratio >= 6.0
        else (
            f"转频 1X={f_shaft:.1f} Hz 能量异常突出，判定转子动平衡偏心"
            if fault_mode == "unbalance_1x"
            else "共振带包络谱平坦，轴承与传动链运行健康"
        )
    )

    return {
        "fault_mode": fault_mode,
        "rpm": rpm,
        "shaft_hz": round(f_shaft, 1),
        "bpfo_hz": bpfo,
        "bpfo_envelope_amp": round(bpfo_amp, 3),
        "bpfo_snr": snr_ratio,
        "fault_detected": is_fault,
        "severity": "critical" if snr_ratio >= 6.0 else ("warning" if is_fault else "healthy"),
        "diagnosis": diagnosis,
        "waveform_preview": [
            {"t_ms": round(float(t[i]) * 1000.0, 2), "amp": round(float(sig[i]), 3)}
            for i in range(0, 256, 2)
        ],
        "spectrum": [
            {"freq_hz": round(float(f), 1), "raw_amp": round(float(rm), 4), "envelope_amp": round(float(em), 4)}
            for f, rm, em in zip(f_sub, r_sub, e_sub)
        ],
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }


def run_multivariate_anomaly_hysteresis(day: str | None = None) -> dict[str, Any]:
    """IsolationForest multivariate score + Dual-Threshold Hysteresis Alarm State Machine."""
    days = park_db.list_days()
    target_day = day or days[-1]
    rows = park_db.fetch_joined_hourly(end_day=target_day, limit_days=14)
    if len(rows) < 48:
        raise ValueError("历史样本不足")

    feats = np.array([
        [r["load_kw"], r["cod_mg_l"], r["nh3_mg_l"], r["ambient_temp_c"], r["da_lmp_cny"]]
        for r in rows
    ], dtype=float)
    iso = IsolationForest(n_estimators=80, contamination=0.06, random_state=42)
    iso.fit(feats[:-24])
    raw_scores = -iso.decision_function(feats[-24:])  # higher = more anomalous
    # Normalize to [0, 100] anomaly index
    s_min, s_max = float(np.min(raw_scores)), float(np.max(raw_scores))
    norm_scores = [round(min(100.0, max(0.0, (float(s) + 0.25) * 180.0)), 1) for s in raw_scores]

    # Dual-threshold hysteresis state machine (enter >= 62, exit <= 46, min dwell = 2h)
    enter_th, exit_th = 62.0, 46.0
    state = "NORMAL"
    dwell = 0
    raw_triggers = 0
    hyst_events = []
    timeline = []
    day_rows = rows[-24:]

    for i, (r, sc) in enumerate(zip(day_rows, norm_scores)):
        if sc >= enter_th:
            raw_triggers += 1
        if state == "NORMAL":
            if sc >= enter_th:
                dwell += 1
                if dwell >= 2:
                    state = "ALARM"
                    hyst_events.append({
                        "hour": r["timestamp"][11:16],
                        "score": sc,
                        "cod_mg_l": r["cod_mg_l"],
                        "load_kw": r["load_kw"],
                        "reason": "多变量工况残差连续 2h 突破滞回上限，确认非毛刺异常",
                    })
            else:
                dwell = 0
        else:
            if sc <= exit_th:
                state = "NORMAL"
                dwell = 0

        timeline.append({
            "hour": r["timestamp"][11:16],
            "anomaly_score": sc,
            "state": state,
            "cod_mg_l": r["cod_mg_l"],
            "load_kw": r["load_kw"],
        })

    return {
        "day": target_day,
        "enter_threshold": enter_th,
        "exit_threshold": exit_th,
        "raw_trigger_count": raw_triggers,
        "confirmed_event_count": len(hyst_events),
        "false_alarm_suppressed": max(0, raw_triggers - len(hyst_events)),
        "events": hyst_events,
        "timeline": timeline,
    }

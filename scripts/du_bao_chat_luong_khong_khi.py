"""Mo hinh du bao chat luong khong khi da mo hinh (Pure Python, offline)."""

from __future__ import annotations

import json
import math
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

CAC_BIEN_MUC_TIEU = ("pm2_5", "pm10", "aqi")
CAC_HORIZON = (1, 6, 12, 24)
LUOI_MA_WINDOW = (3, 6, 12, 24)
LUOI_SES_ALPHA = (0.1, 0.2, 0.3, 0.5, 0.7, 0.9)
LUOI_RIDGE_LAMBDA = (0.1, 1.0, 10.0, 50.0)
LUOI_RIDGE_WEATHER = (False, True)


def phan_tich_gio_utc(chuoi_utc: str) -> int:
    """Tra ve gio trong ngay (0..23) tu chuoi ISO-8601 UTC."""
    return datetime.fromisoformat(chuoi_utc.replace("Z", "+00:00")).astimezone(timezone.utc).hour


def giai_he_tuyen_tinh_gauss(a_mat: list[list[float]], b_vec: list[float]) -> list[float]:
    """Giai he phuong trinh tuyen tinh A*x = b bang khu Gauss co chon tru chinh."""
    n = len(b_vec)
    aug = [row[:] + [b_vec[i]] for i, row in enumerate(a_mat)]

    for col in range(n):
        pivot_row = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[pivot_row] = aug[pivot_row], aug[col]
        pivot_val = aug[col][col]
        if abs(pivot_val) < 1e-12:
            pivot_val = 1e-12 if pivot_val >= 0 else -1e-12
            aug[col][col] = pivot_val

        for j in range(col, n + 1):
            aug[col][j] /= pivot_val

        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            if factor == 0.0:
                continue
            for j in range(col, n + 1):
                aug[r][j] -= factor * aug[col][j]

    return [aug[i][n] for i in range(n)]


def tao_dac_trung_ridge(
    ban_ghi: list[dict[str, Any]],
    target: str,
    origin_idx: int,
    horizon: int,
    use_weather: bool,
) -> list[float]:
    """Xay dung vector dac trung hoan toan nhan qua tai thoi diem goc origin_idx."""
    y_now = float(ban_ghi[origin_idx][target])
    lag_1 = float(ban_ghi[max(0, origin_idx - 1)][target])
    lag_2 = float(ban_ghi[max(0, origin_idx - 2)][target])
    lag_5 = float(ban_ghi[max(0, origin_idx - 5)][target])
    lag_11 = float(ban_ghi[max(0, origin_idx - 11)][target])
    lag_23 = float(ban_ghi[max(0, origin_idx - 23)][target])

    start_6 = max(0, origin_idx - 5)
    mean_6 = statistics.mean(float(ban_ghi[i][target]) for i in range(start_6, origin_idx + 1))
    start_24 = max(0, origin_idx - 23)
    mean_24 = statistics.mean(float(ban_ghi[i][target]) for i in range(start_24, origin_idx + 1))

    origin_hour = phan_tich_gio_utc(ban_ghi[origin_idx]["thoi_gian_utc"])
    target_hour = (origin_hour + horizon) % 24
    angle = 2.0 * math.pi * target_hour / 24.0

    feats = [
        1.0,
        y_now,
        lag_1,
        lag_2,
        lag_5,
        lag_11,
        lag_23,
        mean_6,
        mean_24,
        math.sin(angle),
        math.cos(angle),
    ]

    if use_weather:
        rec = ban_ghi[origin_idx]
        temp = float(rec["nhiet_do_c"]) if rec.get("nhiet_do_c") is not None else 27.0
        hum = float(rec["do_am_phan_tram"]) if rec.get("do_am_phan_tram") is not None else 80.0
        wind = float(rec["toc_do_gio_kmh"]) if rec.get("toc_do_gio_kmh") is not None else 5.0
        feats.extend([temp / 40.0, hum / 100.0, wind / 30.0])

    return feats


def huan_luyen_ridge(
    ban_ghi: list[dict[str, Any]],
    target: str,
    train_end_idx: int,
    horizon: int,
    reg_lambda: float,
    use_weather: bool,
) -> list[float]:
    """Huan luyen Ridge Regression chi dung du lieu <= train_end_idx."""
    min_origin = 23
    max_origin = train_end_idx - horizon
    if max_origin < min_origin:
        return [0.0] * (14 if use_weather else 11)

    rows_x: list[list[float]] = []
    rows_y: list[float] = []
    for t in range(min_origin, max_origin + 1):
        rows_x.append(tao_dac_trung_ridge(ban_ghi, target, t, horizon, use_weather))
        rows_y.append(float(ban_ghi[t + horizon][target]))

    d = len(rows_x[0])
    xtx = [[0.0] * d for _ in range(d)]
    xty = [0.0] * d

    for x, y in zip(rows_x, rows_y):
        for i in range(d):
            xty[i] += x[i] * y
            xi = x[i]
            for j in range(d):
                xtx[i][j] += xi * x[j]

    # Khong phat he so chan (intercept index 0)
    for i in range(1, d):
        xtx[i][i] += reg_lambda

    return giai_he_tuyen_tinh_gauss(xtx, xty)


def du_bao_persistence(ban_ghi: list[dict[str, Any]], target: str, origin_idx: int, horizon: int) -> float:
    """Du bao Persistence: y_{t+h|t} = y_t."""
    _ = horizon
    return max(0.0, float(ban_ghi[origin_idx][target]))


def du_bao_seasonal_naive(ban_ghi: list[dict[str, Any]], target: str, origin_idx: int, horizon: int) -> float:
    """Du bao Seasonal Naive 24h: lay gia tri cung gio chu ky 24h truoc."""
    so_chu_ky = (horizon + 23) // 24
    ref_idx = max(0, origin_idx + horizon - 24 * so_chu_ky)
    return max(0.0, float(ban_ghi[ref_idx][target]))


def du_bao_moving_average(
    ban_ghi: list[dict[str, Any]], target: str, origin_idx: int, horizon: int, window: int
) -> float:
    """Du bao Moving Average tren cua so W gio ket thuc tai origin_idx."""
    _ = horizon
    start = max(0, origin_idx - window + 1)
    vals = [float(ban_ghi[i][target]) for i in range(start, origin_idx + 1)]
    return max(0.0, statistics.mean(vals))


def du_bao_ses(
    ban_ghi: list[dict[str, Any]], target: str, origin_idx: int, horizon: int, alpha: float
) -> float:
    """Du bao Simple Exponential Smoothing cap nhat dung toi origin_idx."""
    _ = horizon
    level = float(ban_ghi[0][target])
    for i in range(1, origin_idx + 1):
        level = alpha * float(ban_ghi[i][target]) + (1.0 - alpha) * level
    return max(0.0, level)


def du_bao_ridge_ar(
    ban_ghi: list[dict[str, Any]],
    target: str,
    origin_idx: int,
    horizon: int,
    reg_lambda: float,
    use_weather: bool,
) -> float:
    """Huan luyen mo rong (expanding window <= origin_idx) va du bao tai origin_idx."""
    weights = huan_luyen_ridge(ban_ghi, target, origin_idx, horizon, reg_lambda, use_weather)
    x_pred = tao_dac_trung_ridge(ban_ghi, target, origin_idx, horizon, use_weather)
    y_hat = sum(w * x for w, x in zip(weights, x_pred))
    return max(0.0, y_hat)


def du_bao_theo_ten(
    ban_ghi: list[dict[str, Any]],
    target: str,
    origin_idx: int,
    horizon: int,
    model_id: str,
    params: dict[str, Any] | None = None,
) -> float:
    """Ham dieu phoi thong nhat cho 5 ho mo hinh."""
    p = params or {}
    if model_id == "persistence":
        return du_bao_persistence(ban_ghi, target, origin_idx, horizon)
    if model_id == "seasonal_naive_24h":
        return du_bao_seasonal_naive(ban_ghi, target, origin_idx, horizon)
    if model_id == "moving_average":
        return du_bao_moving_average(ban_ghi, target, origin_idx, horizon, int(p.get("window", 6)))
    if model_id == "ses":
        return du_bao_ses(ban_ghi, target, origin_idx, horizon, float(p.get("alpha", 0.3)))
    if model_id == "ridge_ar":
        return du_bao_ridge_ar(
            ban_ghi,
            target,
            origin_idx,
            horizon,
            float(p.get("lambda", 1.0)),
            bool(p.get("use_weather", False)),
        )
    raise ValueError(f"Mo hinh khong hop le: {model_id}")


def tinh_chi_so(y_true: list[float], y_pred: list[float], y_pers: list[float] | None = None) -> dict[str, float]:
    """Tinh MAE, RMSE, Bias va Skill (%) so voi Persistence."""
    n = len(y_true)
    if n == 0:
        return {"n": 0, "mae": 0.0, "rmse": 0.0, "bias": 0.0, "skill_vs_persistence_pct": 0.0}
    errors = [yt - yp for yt, yp in zip(y_true, y_pred)]
    mae = sum(abs(e) for e in errors) / n
    rmse = math.sqrt(sum(e * e for e in errors) / n)
    bias = sum(errors) / n

    skill = 0.0
    if y_pers is not None and len(y_pers) == n:
        pers_mae = sum(abs(yt - yps) for yt, yps in zip(y_true, y_pers)) / n
        if pers_mae > 1e-12:
            skill = (1.0 - mae / pers_mae) * 100.0

    return {
        "n": n,
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "bias": round(bias, 4),
        "skill_vs_persistence_pct": round(skill, 2),
    }


def tinh_phan_vi(gia_tri: list[float], q: float) -> float:
    """Tinh phan vi tuyen tinh (linear interpolation) tren danh sach so."""
    if not gia_tri:
        return 0.0
    sap_xep = sorted(gia_tri)
    if len(sap_xep) == 1:
        return sap_xep[0]
    pos = q * (len(sap_xep) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sap_xep[lo]
    frac = pos - lo
    return sap_xep[lo] * (1.0 - frac) + sap_xep[hi] * frac


def tao_du_bao_24h_tai_cutoff(
    ban_ghi: list[dict[str, Any]],
    cau_hinh_tot_nhat: dict[str, dict[str, Any]],
    residual_quantiles: dict[str, dict[int, dict[str, float]]],
) -> dict[str, Any]:
    """Sinh du bao 24h tu diem cat cuoi cung cua chuoi lien tuc (khong dung du lieu tuong lai)."""
    cutoff_idx = len(ban_ghi) - 1
    cutoff_utc = ban_ghi[cutoff_idx]["thoi_gian_utc"]
    cutoff_dt = datetime.fromisoformat(cutoff_utc.replace("Z", "+00:00")).astimezone(timezone.utc)

    du_bao_theo_bien: dict[str, Any] = {}
    for target in CAC_BIEN_MUC_TIEU:
        best_cfg = cau_hinh_tot_nhat[target]
        model_id = best_cfg["model_id"]
        params = best_cfg["params"]

        points: list[dict[str, Any]] = []
        for h in range(1, 25):
            # Noi suy quantile gan nhat tu {1, 6, 12, 24} de phan anh do rong bat dinh theo horizon
            q_ref_h = min(CAC_HORIZON, key=lambda ch: abs(ch - h))
            q_info = residual_quantiles[target][q_ref_h]
            y_hat = du_bao_theo_ten(ban_ghi, target, cutoff_idx, h, model_id, params)
            lower_90 = max(0.0, y_hat + q_info["q05"])
            upper_90 = max(lower_90, y_hat + q_info["q95"])
            target_dt = cutoff_dt + timedelta(hours=h)
            points.append(
                {
                    "horizon_hours": h,
                    "target_utc": target_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "predicted": round(y_hat, 3),
                    "lower_90": round(lower_90, 3),
                    "upper_90": round(upper_90, 3),
                }
            )

        du_bao_theo_bien[target] = {
            "selected_model_id": model_id,
            "selected_model_name": best_cfg["model_name"],
            "selected_params": params,
            "current_value_at_cutoff": round(float(ban_ghi[cutoff_idx][target]), 3),
            "forecast_points": points,
        }

    return {
        "source": "open_meteo",
        "location": "Ho Chi Minh City",
        "cutoff_utc": cutoff_utc,
        "cutoff_idx": cutoff_idx,
        "horizon_hours": 24,
        "uncertainty_method": "empirical_validation_residual_quantiles_90pct",
        "targets": du_bao_theo_bien,
    }


def doc_chuoi_da_chuan_bi(duong_dan: Path) -> list[dict[str, Any]]:
    """Doc tep prepared_series.json."""
    return json.loads(duong_dan.read_text(encoding="utf-8"))["records"]

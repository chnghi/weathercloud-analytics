"""Phân tích dữ liệu thời tiết, chất lượng không khí, tương quan và so sánh nguồn API (chạy offline)."""

import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def _phan_vi(ds_sap_xep: list[float], p: float) -> float:
    """Tính phân vị tuyến tính (0 <= p <= 1) trên danh sách đã sắp xếp."""
    if not ds_sap_xep:
        raise ValueError("Danh sách rỗng")
    if len(ds_sap_xep) == 1:
        return ds_sap_xep[0]
    pos = (len(ds_sap_xep) - 1) * p
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return ds_sap_xep[lo]
    return ds_sap_xep[lo] + (ds_sap_xep[hi] - ds_sap_xep[lo]) * (pos - lo)


def tinh_thong_ke_mo_ta(gia_tri: list[float], tong_ban_ghi: int) -> dict[str, Any]:
    """Tính thống kê mô tả chuẩn (count, missing, min, max, mean, median, std, Q1, Q3, IQR, P95)."""
    sach = sorted(float(v) for v in gia_tri if v is not None)
    n = len(sach)
    missing = max(0, tong_ban_ghi - n)
    if n == 0:
        return {
            "count": 0,
            "missing": missing,
            "min": None,
            "max": None,
            "mean": None,
            "median": None,
            "std": None,
            "q1": None,
            "q3": None,
            "iqr": None,
            "p95": None,
        }
    q1 = _phan_vi(sach, 0.25)
    q3 = _phan_vi(sach, 0.75)
    return {
        "count": n,
        "missing": missing,
        "min": round(sach[0], 4),
        "max": round(sach[-1], 4),
        "mean": round(statistics.mean(sach), 4),
        "median": round(statistics.median(sach), 4),
        "std": round(statistics.stdev(sach), 4) if n >= 2 else 0.0,
        "q1": round(q1, 4),
        "q3": round(q3, 4),
        "iqr": round(q3 - q1, 4),
        "p95": round(_phan_vi(sach, 0.95), 4),
    }


def _xep_hang(gia_tri: list[float]) -> list[float]:
    """Gán thứ hạng trung bình khi có đồng hạng (tie-aware) phục vụ Spearman."""
    indexed = sorted(enumerate(gia_tri), key=lambda x: x[1])
    ranks = [0.0] * len(gia_tri)
    i = 0
    while i < len(indexed):
        j = i
        while j + 1 < len(indexed) and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_rank
        i = j + 1
    return ranks


def tinh_tuong_quan(xs: list[float], ys: list[float]) -> dict[str, Any]:
    """Tính Pearson và Spearman cho các cặp giá trị hợp lệ (không nội suy)."""
    n = len(xs)
    if n < 3 or len(ys) != n:
        return {"n": n, "pearson": None, "spearman": None, "ghi_chu": "Cỡ mẫu quá nhỏ (<3)"}

    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    dx = [x - mean_x for x in xs]
    dy = [y - mean_y for y in ys]
    var_x = sum(a * a for a in dx)
    var_y = sum(b * b for b in dy)
    if var_x == 0 or var_y == 0:
        return {"n": n, "pearson": None, "spearman": None, "ghi_chu": "Phương sai bằng 0"}

    pearson = sum(a * b for a, b in zip(dx, dy)) / math.sqrt(var_x * var_y)

    rx = _xep_hang(xs)
    ry = _xep_hang(ys)
    mr_x = sum(rx) / n
    mr_y = sum(ry) / n
    drx = [a - mr_x for a in rx]
    dry = [b - mr_y for b in ry]
    vrx = sum(a * a for a in drx)
    vry = sum(b * b for b in dry)
    spearman = (sum(a * b for a, b in zip(drx, dry)) / math.sqrt(vrx * vry)) if (vrx > 0 and vry > 0) else None

    return {
        "n": n,
        "pearson": round(pearson, 4),
        "spearman": round(spearman, 4) if spearman is not None else None,
        "ghi_chu": "Không suy diễn nhân quả; chuỗi thời gian có tự tương quan",
    }


def _moc_gio_utc(iso_utc: str) -> str:
    """Chuẩn hóa mốc thời gian về YYYY-MM-DDTHH:00:00Z để ghép cặp công bằng theo giờ."""
    return iso_utc[:13] + ":00:00Z"


def _gio_vn(iso_utc: str) -> int:
    """Chuyển chuỗi UTC sang giờ địa phương UTC+7 (0..23)."""
    dt = datetime.fromisoformat(iso_utc.replace("Z", "+00:00"))
    return (dt + timedelta(hours=7)).hour


def so_sanh_cap_nguon(
    ds_a: list[dict[str, Any]],
    ds_b: list[dict[str, Any]],
    truong: str,
) -> dict[str, Any]:
    """Đối chiếu hai nguồn cùng loại dữ liệu và cùng đơn vị theo giờ UTC (MAE, RMSE, Mean Diff, Pearson)."""
    map_a = {_moc_gio_utc(bg["thoi_gian_utc"]): bg.get(truong) for bg in ds_a if bg.get("thoi_gian_utc")}
    map_b = {_moc_gio_utc(bg["thoi_gian_utc"]): bg.get(truong) for bg in ds_b if bg.get("thoi_gian_utc")}
    giao = sorted(set(map_a) & set(map_b))

    xa: list[float] = []
    yb: list[float] = []
    for k in giao:
        va, vb = map_a[k], map_b[k]
        if va is not None and vb is not None:
            xa.append(float(va))
            yb.append(float(vb))

    n = len(xa)
    if n == 0:
        return {"truong": truong, "n": 0, "mae": None, "rmse": None, "mean_diff": None, "pearson": None}

    diffs = [a - b for a, b in zip(xa, yb)]
    mae = sum(abs(d) for d in diffs) / n
    rmse = math.sqrt(sum(d * d for d in diffs) / n)
    mean_diff = sum(diffs) / n
    corr = tinh_tuong_quan(xa, yb)
    return {
        "truong": truong,
        "n": n,
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "mean_diff": round(mean_diff, 4),
        "pearson": corr["pearson"],
        "spearman": corr["spearman"],
    }


def phan_tich_toan_dien(du_lieu: dict[str, Any]) -> dict[str, Any]:
    """Chạy phân tích thời tiết, chất lượng không khí (tách thang AQI), tương quan, bất thường và so sánh API."""
    ds_tt = du_lieu.get("thoi_tiet", [])
    ds_kk = du_lieu.get("chat_luong_khong_khi", [])

    # 1. Thống kê thời tiết theo nguồn
    tt_theo_nguon: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for bg in ds_tt:
        tt_theo_nguon[bg["nguon"]].append(bg)

    tk_thoi_tiet: dict[str, Any] = {}
    for nguon, ds in sorted(tt_theo_nguon.items()):
        tk_thoi_tiet[nguon] = {
            t: tinh_thong_ke_mo_ta([bg.get(t) for bg in ds if bg.get(t) is not None], len(ds))
            for t in ("nhiet_do_c", "do_am_phan_tram", "luong_mua_mm", "toc_do_gio_kmh")
        }

    # 2. Thống kê không khí theo nguồn & tách biệt thang AQI
    kk_theo_nguon: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for bg in ds_kk:
        kk_theo_nguon[bg["nguon"]].append(bg)

    tk_khong_khi: dict[str, Any] = {}
    for nguon, ds in sorted(kk_theo_nguon.items()):
        thang = sorted({bg.get("tieu_chuan_aqi", "") for bg in ds if bg.get("tieu_chuan_aqi")})
        tk_khong_khi[nguon] = {
            "tieu_chuan_aqi": thang,
            "aqi": tinh_thong_ke_mo_ta([bg.get("aqi") for bg in ds if bg.get("aqi") is not None], len(ds)),
            "pm2_5": tinh_thong_ke_mo_ta([bg.get("pm2_5") for bg in ds if bg.get("pm2_5") is not None], len(ds)),
            "pm10": tinh_thong_ke_mo_ta([bg.get("pm10") for bg in ds if bg.get("pm10") is not None], len(ds)),
            "ty_le_vuot_nguong_canh_bao_aqi": round(
                sum(
                    1
                    for bg in ds
                    if bg.get("aqi") is not None
                    and (
                        (bg.get("tieu_chuan_aqi") == "openweather_1_5" and bg["aqi"] >= 4)
                        or (bg.get("tieu_chuan_aqi") == "european_aqi" and bg["aqi"] >= 80)
                    )
                )
                / max(1, len(ds))
                * 100,
                2,
            ),
        }

    # 3. Tương quan thời tiết (Open-Meteo) và không khí (Open-Meteo, cặp theo giờ UTC)
    om_tt_map = {_moc_gio_utc(bg["thoi_gian_utc"]): bg for bg in tt_theo_nguon.get("open_meteo", [])}
    om_kk_map = {_moc_gio_utc(bg["thoi_gian_utc"]): bg for bg in kk_theo_nguon.get("open_meteo", [])}
    giao_om = sorted(set(om_tt_map) & set(om_kk_map))

    tuong_quan: dict[str, Any] = {}
    for bien_tt, ten in [
        ("nhiet_do_c", "nhiet_do_c_vs_pm2_5"),
        ("do_am_phan_tram", "do_am_phan_tram_vs_pm2_5"),
        ("toc_do_gio_kmh", "toc_do_gio_kmh_vs_pm2_5"),
        ("luong_mua_mm", "luong_mua_mm_vs_pm2_5"),
    ]:
        xs, ys = [], []
        for k in giao_om:
            vx, vy = om_tt_map[k].get(bien_tt), om_kk_map[k].get("pm2_5")
            if vx is not None and vy is not None:
                xs.append(float(vx))
                ys.append(float(vy))
        tuong_quan[ten] = tinh_tuong_quan(xs, ys)

    pm25_list, pm10_list = [], []
    for k in sorted(om_kk_map):
        v25, v10 = om_kk_map[k].get("pm2_5"), om_kk_map[k].get("pm10")
        if v25 is not None and v10 is not None:
            pm25_list.append(float(v25))
            pm10_list.append(float(v10))
    tuong_quan["pm2_5_vs_pm10"] = tinh_tuong_quan(pm25_list, pm10_list)

    # 4. So sánh cặp nguồn (cùng đơn vị)
    so_sanh_nguon = {
        "thoi_tiet_open_meteo_vs_visual_crossing": [
            so_sanh_cap_nguon(tt_theo_nguon.get("open_meteo", []), tt_theo_nguon.get("visual_crossing", []), t)
            for t in ("nhiet_do_c", "do_am_phan_tram", "toc_do_gio_kmh", "luong_mua_mm")
        ],
        "khong_khi_open_meteo_vs_openweather": [
            so_sanh_cap_nguon(kk_theo_nguon.get("open_meteo", []), kk_theo_nguon.get("openweather", []), t)
            for t in ("pm2_5", "pm10")
        ],
    }

    # 5. Phân tích bất thường (IQR trên PM2.5 Open-Meteo & OpenWeather)
    bat_thuong: dict[str, Any] = {}
    for nguon, ds in sorted(kk_theo_nguon.items()):
        vals = sorted(float(bg["pm2_5"]) for bg in ds if bg.get("pm2_5") is not None)
        if len(vals) >= 4:
            q1, q3 = _phan_vi(vals, 0.25), _phan_vi(vals, 0.75)
            iqr = q3 - q1
            upper = q3 + 1.5 * iqr
            outliers = [v for v in vals if v > upper]
            bat_thuong[nguon] = {
                "iqr_upper_fence": round(upper, 2),
                "so_ngoai_lai_cao": len(outliers),
                "max_pm2_5": max(vals),
            }

    # 6. Trung bình theo giờ địa phương UTC+7 (Open-Meteo)
    theo_gio_vn: dict[int, dict[str, list[float]]] = defaultdict(lambda: {"temp": [], "pm25": []})
    for bg in tt_theo_nguon.get("open_meteo", []):
        if bg.get("nhiet_do_c") is not None:
            theo_gio_vn[_gio_vn(bg["thoi_gian_utc"])]["temp"].append(float(bg["nhiet_do_c"]))
    for bg in kk_theo_nguon.get("open_meteo", []):
        if bg.get("pm2_5") is not None:
            theo_gio_vn[_gio_vn(bg["thoi_gian_utc"])]["pm25"].append(float(bg["pm2_5"]))
    chu_ky_ngay_vn = [
        {
            "gio_vn": h,
            "n_temp": len(theo_gio_vn[h]["temp"]),
            "mean_temp_c": round(statistics.mean(theo_gio_vn[h]["temp"]), 2) if theo_gio_vn[h]["temp"] else None,
            "n_pm25": len(theo_gio_vn[h]["pm25"]),
            "mean_pm25": round(statistics.mean(theo_gio_vn[h]["pm25"]), 2) if theo_gio_vn[h]["pm25"] else None,
        }
        for h in range(24)
    ]

    return {
        "thong_ke_thoi_tiet": tk_thoi_tiet,
        "thong_ke_khong_khi": tk_khong_khi,
        "tuong_quan": tuong_quan,
        "so_sanh_nguon": so_sanh_nguon,
        "bat_thuong_pm2_5": bat_thuong,
        "chu_ky_ngay_vn": chu_ky_ngay_vn,
    }


def xuat_ket_qua(duong_dan_snapshot: Path, thu_muc_ket_qua: Path) -> dict[str, Any]:
    """Chạy phân tích và lưu JSON/CSV vào docs/analytics/results/."""
    du_lieu = json.loads(duong_dan_snapshot.read_text(encoding="utf-8"))
    kq = phan_tich_toan_dien(du_lieu)
    thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)

    (thu_muc_ket_qua / "analytics_summary.json").write_text(
        json.dumps(kq, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (thu_muc_ket_qua / "correlation_results.json").write_text(
        json.dumps(kq["tuong_quan"], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (thu_muc_ket_qua / "api_comparison_results.json").write_text(
        json.dumps(kq["so_sanh_nguon"], ensure_ascii=False, indent=2), encoding="utf-8"
    )

    with (thu_muc_ket_qua / "diurnal_cycle_vn.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["gio_vn", "n_temp", "mean_temp_c", "n_pm25", "mean_pm25"])
        w.writeheader()
        w.writerows(kq["chu_ky_ngay_vn"])
    return kq


def main() -> int:
    parser = argparse.ArgumentParser(description="Phân tích dữ liệu chuyên sâu WeatherCloud Analytics.")
    parser.add_argument("--snapshot", type=Path, default=Path("dashboard/data/latest.json"))
    parser.add_argument("--results-dir", type=Path, default=Path("docs/analytics/results"))
    args = parser.parse_args()
    kq = xuat_ket_qua(args.snapshot, args.results_dir)
    print(json.dumps({"correlations": len(kq["tuong_quan"]), "sources_weather": list(kq["thong_ke_thoi_tiet"].keys())}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

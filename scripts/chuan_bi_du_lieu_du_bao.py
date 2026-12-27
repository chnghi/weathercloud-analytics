"""Chuan bi va kiem ke du lieu du bao chat luong khong khi (Phien 8E - offline)."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SNAPSHOT_MAC_DINH = Path("dashboard/data/latest.json")
THU_MUC_KET_QUA_MAC_DINH = Path("docs/forecasting/results")

CAC_BIEN_MUC_TIEU = ("pm2_5", "pm10", "aqi")
CAC_HORIZON = (1, 6, 12, 24)
TRAIN_KHOI_TAO_GIO = 360  # 15 ngay
VALIDATION_GIO = 120      # 5 ngay
TEST_GIO = 240            # 10 ngay
BUOC_VAL_GIO = 1
BUOC_TEST_GIO = 6


def tinh_sha256_file(duong_dan: Path) -> str:
    """Tinh SHA-256 hex digest cua mot tep."""
    h = hashlib.sha256()
    with duong_dan.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def phan_tich_thoi_gian_utc(chuoi: str) -> datetime:
    """Chuyen chuoi ISO-8601 UTC thanh datetime aware."""
    return datetime.fromisoformat(chuoi.replace("Z", "+00:00")).astimezone(timezone.utc)


def tim_cac_doan_lien_tuc(ban_ghi: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Phat hien cac doan lien tuc theo buoc 1 gio va cac khoang trong (gaps)."""
    if not ban_ghi:
        return []
    sap_xep = sorted(ban_ghi, key=lambda r: r["thoi_gian_utc"])
    doan: list[dict[str, Any]] = []
    bat_dau = 0
    for i in range(1, len(sap_xep)):
        t_truoc = phan_tich_thoi_gian_utc(sap_xep[i - 1]["thoi_gian_utc"])
        t_sau = phan_tich_thoi_gian_utc(sap_xep[i]["thoi_gian_utc"])
        if (t_sau - t_truoc) != timedelta(hours=1):
            doan.append(
                {
                    "start_idx": bat_dau,
                    "end_idx_exclusive": i,
                    "length_hours": i - bat_dau,
                    "start_utc": sap_xep[bat_dau]["thoi_gian_utc"],
                    "end_utc": sap_xep[i - 1]["thoi_gian_utc"],
                    "gap_after_hours": round((t_sau - t_truoc).total_seconds() / 3600.0, 2),
                }
            )
            bat_dau = i
    doan.append(
        {
            "start_idx": bat_dau,
            "end_idx_exclusive": len(sap_xep),
            "length_hours": len(sap_xep) - bat_dau,
            "start_utc": sap_xep[bat_dau]["thoi_gian_utc"],
            "end_utc": sap_xep[-1]["thoi_gian_utc"],
            "gap_after_hours": 0.0,
        }
    )
    return doan


def thong_ke_mo_ta(gia_tri: list[float]) -> dict[str, float]:
    """Tinh thong ke mo ta cho mot chuoi so thuc."""
    sap_xep = sorted(gia_tri)
    n = len(sap_xep)
    if n == 0:
        return {"count": 0, "mean": 0.0, "std": 0.0, "min": 0.0, "p50": 0.0, "p95": 0.0, "max": 0.0}
    p95_idx = min(n - 1, math.floor(0.95 * (n - 1)))
    return {
        "count": n,
        "mean": round(statistics.mean(sap_xep), 4),
        "std": round(statistics.pstdev(sap_xep), 4),
        "min": round(sap_xep[0], 4),
        "p50": round(statistics.median(sap_xep), 4),
        "p95": round(sap_xep[p95_idx], 4),
        "max": round(sap_xep[-1], 4),
    }


def tao_danh_sach_cua_so() -> dict[str, Any]:
    """Tao manifest cac cua so validation va held-out test khong chong lan."""
    max_h = max(CAC_HORIZON)
    val_origins = list(range(TRAIN_KHOI_TAO_GIO - 1, TRAIN_KHOI_TAO_GIO + VALIDATION_GIO - max_h, BUOC_VAL_GIO))
    test_start = TRAIN_KHOI_TAO_GIO + VALIDATION_GIO
    test_origins = list(range(test_start - 1, test_start + TEST_GIO - max_h, BUOC_TEST_GIO))

    return {
        "total_contiguous_hours": TRAIN_KHOI_TAO_GIO + VALIDATION_GIO + TEST_GIO,
        "train_initial": {
            "start_idx": 0,
            "end_idx_exclusive": TRAIN_KHOI_TAO_GIO,
            "hours": TRAIN_KHOI_TAO_GIO,
        },
        "validation": {
            "start_idx": TRAIN_KHOI_TAO_GIO,
            "end_idx_exclusive": TRAIN_KHOI_TAO_GIO + VALIDATION_GIO,
            "hours": VALIDATION_GIO,
            "origin_step_hours": BUOC_VAL_GIO,
            "origin_indices": val_origins,
            "num_origins": len(val_origins),
        },
        "test": {
            "start_idx": test_start,
            "end_idx_exclusive": test_start + TEST_GIO,
            "hours": TEST_GIO,
            "origin_step_hours": BUOC_TEST_GIO,
            "origin_indices": test_origins,
            "num_origins": len(test_origins),
        },
        "horizons": list(CAC_HORIZON),
    }


def chuan_bi_du_lieu(snapshot_path: Path, thu_muc_ket_qua: Path) -> dict[str, Any]:
    """Doc snapshot, kiem ke khoang trong, chuan hoa chuoi 720h va xuat JSON."""
    if not snapshot_path.exists():
        raise FileNotFoundError(f"Khong tim thay snapshot: {snapshot_path}")

    snapshot_sha256 = tinh_sha256_file(snapshot_path)
    du_lieu = json.loads(snapshot_path.read_text(encoding="utf-8"))
    aq_raw = du_lieu.get("chat_luong_khong_khi", [])
    w_raw = du_lieu.get("thoi_tiet", [])

    aq_by_source: dict[str, list[dict[str, Any]]] = {}
    for rec in aq_raw:
        aq_by_source.setdefault(rec.get("nguon", "unknown"), []).append(rec)

    w_om_map = {
        rec["thoi_gian_utc"]: rec
        for rec in w_raw
        if rec.get("nguon") == "open_meteo" and rec.get("thoi_gian_utc")
    }

    om_aq = sorted(aq_by_source.get("open_meteo", []), key=lambda r: r["thoi_gian_utc"])
    ow_aq = sorted(aq_by_source.get("openweather", []), key=lambda r: r["thoi_gian_utc"])

    om_segments = tim_cac_doan_lien_tuc(om_aq)
    ow_segments = tim_cac_doan_lien_tuc(ow_aq)

    doan_chinh = max(om_segments, key=lambda s: s["length_hours"])
    chuoi_720 = om_aq[doan_chinh["start_idx"] : doan_chinh["end_idx_exclusive"]]

    if len(chuoi_720) != TRAIN_KHOI_TAO_GIO + VALIDATION_GIO + TEST_GIO:
        raise ValueError(f"Ky vong 720 gio lien tuc, nhan duoc {len(chuoi_720)}")

    ban_ghi_chuan: list[dict[str, Any]] = []
    missing_weather_count = 0
    for idx, rec in enumerate(chuoi_720):
        ts = rec["thoi_gian_utc"]
        w_rec = w_om_map.get(ts)
        if w_rec is None:
            missing_weather_count += 1
        ban_ghi_chuan.append(
            {
                "idx": idx,
                "thoi_gian_utc": ts,
                "pm2_5": float(rec["pm2_5"]),
                "pm10": float(rec["pm10"]),
                "aqi": float(rec["aqi"]),
                "tieu_chuan_aqi": rec.get("tieu_chuan_aqi", "european_aqi"),
                "nhiet_do_c": float(w_rec["nhiet_do_c"]) if w_rec and w_rec.get("nhiet_do_c") is not None else None,
                "do_am_phan_tram": float(w_rec["do_am_phan_tram"]) if w_rec and w_rec.get("do_am_phan_tram") is not None else None,
                "toc_do_gio_kmh": float(w_rec["toc_do_gio_kmh"]) if w_rec and w_rec.get("toc_do_gio_kmh") is not None else None,
            }
        )

    cua_so = tao_danh_sach_cua_so()
    cua_so["train_initial"]["start_utc"] = ban_ghi_chuan[0]["thoi_gian_utc"]
    cua_so["train_initial"]["end_utc"] = ban_ghi_chuan[cua_so["train_initial"]["end_idx_exclusive"] - 1]["thoi_gian_utc"]
    cua_so["validation"]["start_utc"] = ban_ghi_chuan[cua_so["validation"]["start_idx"]]["thoi_gian_utc"]
    cua_so["validation"]["end_utc"] = ban_ghi_chuan[cua_so["validation"]["end_idx_exclusive"] - 1]["thoi_gian_utc"]
    cua_so["test"]["start_utc"] = ban_ghi_chuan[cua_so["test"]["start_idx"]]["thoi_gian_utc"]
    cua_so["test"]["end_utc"] = ban_ghi_chuan[cua_so["test"]["end_idx_exclusive"] - 1]["thoi_gian_utc"]

    tom_tat = {
        "source_snapshot_path": str(snapshot_path).replace("\\", "/"),
        "source_snapshot_sha256": snapshot_sha256,
        "snapshot_cap_nhat_luc_utc": du_lieu.get("cap_nhat_luc_utc"),
        "selected_source": "open_meteo",
        "reason_for_selection": (
            "open_meteo cung cap chuoi 720 gio lien tuc (30 ngay, 0 gio thieu) "
            "voi thang do European AQI (0-500) va khop 720/720 moc thoi tiet cung nguon; "
            "openweather co khoang trong 48 gio trong giai doan lich su."
        ),
        "caveat": (
            "Du lieu lich su tu Open-Meteo Air Quality API la du lieu mo hinh/tai phan tich "
            "(khong phai quan trac tram mat dat doc lap), phu hop cho retrospective backtest."
        ),
        "raw_counts": {
            "open_meteo_air_quality": len(om_aq),
            "openweather_air_quality": len(ow_aq),
            "open_meteo_weather": len(w_om_map),
        },
        "open_meteo_segments": om_segments,
        "openweather_segments": ow_segments,
        "contiguous_series": {
            "length_hours": len(ban_ghi_chuan),
            "start_utc": ban_ghi_chuan[0]["thoi_gian_utc"],
            "end_utc": ban_ghi_chuan[-1]["thoi_gian_utc"],
            "missing_weather_join_count": missing_weather_count,
            "target_stats": {
                col: thong_ke_mo_ta([r[col] for r in ban_ghi_chuan]) for col in CAC_BIEN_MUC_TIEU
            },
        },
    }

    thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
    with (thu_muc_ket_qua / "prepared_series.json").open("w", encoding="utf-8", newline="\n") as f:
        f.write(
            json.dumps(
                {
                    "source_snapshot_sha256": snapshot_sha256,
                    "source": "open_meteo",
                    "records": ban_ghi_chuan,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n"
        )
    with (thu_muc_ket_qua / "dataset_summary.json").open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(tom_tat, indent=2, ensure_ascii=False) + "\n")
    with (thu_muc_ket_qua / "window_manifest.json").open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(cua_so, indent=2, ensure_ascii=False) + "\n")
    return tom_tat


def main() -> None:
    parser = argparse.ArgumentParser(description="Chuan bi du lieu du bao chat luong khong khi (offline).")
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT_MAC_DINH)
    parser.add_argument("--output-dir", type=Path, default=THU_MUC_KET_QUA_MAC_DINH)
    args = parser.parse_args()
    tom_tat = chuan_bi_du_lieu(args.snapshot, args.output_dir)
    print(
        json.dumps(
            {
                "status": "OK",
                "contiguous_hours": tom_tat["contiguous_series"]["length_hours"],
                "start_utc": tom_tat["contiguous_series"]["start_utc"],
                "end_utc": tom_tat["contiguous_series"]["end_utc"],
                "missing_weather_join_count": tom_tat["contiguous_series"]["missing_weather_join_count"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()

"""Kiem thu don vi cho chuan bi du lieu, 5 mo hinh du bao va bieu do SVG (Phien 8E)."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.chuan_bi_du_lieu_du_bao import chuan_bi_du_lieu, thong_ke_mo_ta, tim_cac_doan_lien_tuc
from scripts.du_bao_chat_luong_khong_khi import (
    du_bao_theo_ten,
    giai_he_tuyen_tinh_gauss,
    tao_dac_trung_ridge,
    tao_du_bao_24h_tai_cutoff,
    tinh_chi_so,
    tinh_phan_vi,
)
from scripts.tao_bieu_do_du_bao import tao_tat_ca_bieu_do


def _tao_chuoi_gia(n: int = 80) -> list[dict]:
    from datetime import datetime, timedelta, timezone

    t0 = datetime(2026, 11, 9, 0, 0, tzinfo=timezone.utc)
    rows = []
    for i in range(n):
        ts = (t0 + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        val = 20.0 + (i % 24) * 0.5
        rows.append(
            {
                "idx": i,
                "thoi_gian_utc": ts,
                "pm2_5": val,
                "pm10": val + 2.0,
                "aqi": val + 15.0,
                "nhiet_do_c": 27.0 + (i % 12) * 0.2,
                "do_am_phan_tram": 80.0 - (i % 10),
                "toc_do_gio_kmh": 5.0 + (i % 5),
            }
        )
    return rows


def test_giai_he_tuyen_tinh_gauss_va_dac_trung() -> None:
    x = giai_he_tuyen_tinh_gauss([[2.0, 1.0], [1.0, 3.0]], [5.0, 5.0])
    assert abs(x[0] - 2.0) < 1e-9
    assert abs(x[1] - 1.0) < 1e-9

    chuoi = _tao_chuoi_gia(40)
    f_no_w = tao_dac_trung_ridge(chuoi, "pm2_5", 30, 6, use_weather=False)
    f_w = tao_dac_trung_ridge(chuoi, "pm2_5", 30, 6, use_weather=True)
    assert len(f_no_w) == 11
    assert len(f_w) == 14


def test_nam_mo_hinh_va_chi_so() -> None:
    chuoi = _tao_chuoi_gia(60)
    for m_id, params in [
        ("persistence", {}),
        ("seasonal_naive_24h", {}),
        ("moving_average", {"window": 6}),
        ("ses", {"alpha": 0.3}),
        ("ridge_ar", {"lambda": 1.0, "use_weather": True}),
    ]:
        pred = du_bao_theo_ten(chuoi, "pm2_5", 50, 6, m_id, params)
        assert pred >= 0.0

    m = tinh_chi_so([10.0, 20.0], [12.0, 18.0], [14.0, 16.0])
    assert m["mae"] == 2.0
    assert m["bias"] == 0.0
    assert m["skill_vs_persistence_pct"] == 50.0
    assert tinh_phan_vi([1.0, 2.0, 3.0, 4.0], 0.5) == 2.5


def test_du_bao_24h_tai_cutoff_va_thong_ke() -> None:
    chuoi = _tao_chuoi_gia(60)
    best = {
        t: {"model_id": "persistence", "model_name": "Persistence", "params": {}}
        for t in ("pm2_5", "pm10", "aqi")
    }
    quants = {
        t: {h: {"q05": -2.0, "q95": 3.0} for h in (1, 6, 12, 24)}
        for t in ("pm2_5", "pm10", "aqi")
    }
    fc = tao_du_bao_24h_tai_cutoff(chuoi, best, quants)
    assert fc["horizon_hours"] == 24
    assert len(fc["targets"]["pm2_5"]["forecast_points"]) == 24
    for pt in fc["targets"]["pm2_5"]["forecast_points"]:
        assert pt["lower_90"] <= pt["predicted"] <= pt["upper_90"]

    st = thong_ke_mo_ta([10.0, 20.0, 30.0])
    assert st["count"] == 3 and st["p50"] == 20.0
    segs = tim_cac_doan_lien_tuc(chuoi[:10])
    assert len(segs) == 1 and segs[0]["length_hours"] == 10


def test_chuan_bi_du_lieu_va_svg_san_co(tmp_path: Path) -> None:
    """Kiem thu chuan bi chuoi 720h bang synthetic snapshot deterministic (khong dung latest.json cuc bo)."""
    from datetime import datetime, timedelta, timezone

    # Synthetic snapshot chi phuc vu unit test doc lap tren CI (khong phai du lieu nghien cuu thuc nghiem).
    t0 = datetime(2026, 11, 9, 0, 0, tzinfo=timezone.utc)
    aq_records = []
    weather_records = []
    for i in range(720):
        ts = (t0 + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        aq_records.append(
            {
                "id_ban_ghi": f"open_meteo_khong_khi_{i}",
                "nguon": "open_meteo",
                "loai_du_lieu": "chat_luong_khong_khi",
                "dia_diem": "Ho Chi Minh City",
                "thoi_gian_utc": ts,
                "aqi": 40.0 + (i % 24),
                "tieu_chuan_aqi": "european_aqi",
                "thang_aqi": "0-500",
                "pm2_5": 20.0 + (i % 24) * 0.5,
                "pm10": 22.0 + (i % 24) * 0.5,
                "che_do_thu_thap": "lich_su",
            }
        )
        weather_records.append(
            {
                "id_ban_ghi": f"open_meteo_thoi_tiet_{i}",
                "nguon": "open_meteo",
                "loai_du_lieu": "thoi_tiet",
                "dia_diem": "Ho Chi Minh City",
                "thoi_gian_utc": ts,
                "nhiet_do_c": 27.0 + (i % 12) * 0.3,
                "do_am_phan_tram": 80.0 - (i % 10),
                "luong_mua_mm": 0.0,
                "toc_do_gio_kmh": 4.0 + (i % 5),
                "che_do_thu_thap": "lich_su",
            }
        )

    syn_snap = tmp_path / "synthetic_snapshot.json"
    syn_snap.write_text(
        json.dumps(
            {
                "cap_nhat_luc_utc": "2026-12-27T11:28:23Z",
                "dia_diem": "Ho Chi Minh City",
                "thoi_tiet": weather_records,
                "chat_luong_khong_khi": aq_records,
            }
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "prep"
    summary = chuan_bi_du_lieu(syn_snap, out_dir)
    assert summary["selected_source"] == "open_meteo"
    assert summary["contiguous_series"]["length_hours"] == 720
    assert summary["contiguous_series"]["missing_weather_join_count"] == 0
    assert summary["contiguous_series"]["start_utc"] == "2026-11-09T00:00:00Z"
    assert summary["contiguous_series"]["end_utc"] == "2026-12-08T23:00:00Z"
    assert (out_dir / "prepared_series.json").exists()
    assert (out_dir / "dataset_summary.json").exists()
    assert (out_dir / "window_manifest.json").exists()

    charts = tao_tat_ca_bieu_do(Path("docs/forecasting/results"), tmp_path / "charts")
    assert len(charts) == 4
    for c in charts:
        txt = c.read_text(encoding="utf-8")
        assert "<svg" in txt and "</svg>" in txt

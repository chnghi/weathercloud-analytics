"""Kiểm thử đơn vị cho phân tích dữ liệu nâng cao, tương quan, chất lượng nguồn và SHA-256 manifest."""

import json
import sys
from pathlib import Path

import pytest

from scripts import danh_gia_chat_luong_du_lieu as dg
from scripts import phan_tich_du_lieu as pt


def test_thong_ke_mo_ta_va_du_lieu_rong_va_null() -> None:
    rong = pt.tinh_thong_ke_mo_ta([], tong_ban_ghi=5)
    assert rong["count"] == 0
    assert rong["missing"] == 5
    assert rong["mean"] is None

    kq = pt.tinh_thong_ke_mo_ta([10.0, None, 20.0, 30.0, 40.0], tong_ban_ghi=5)
    assert kq["count"] == 4
    assert kq["missing"] == 1
    assert kq["min"] == 10.0
    assert kq["max"] == 40.0
    assert kq["median"] == 25.0
    assert kq["iqr"] == pytest.approx(15.0)


def test_tuong_quan_pearson_spearman_va_phuong_sai_bang_0() -> None:
    # Biến không có phương sai
    zero_var = pt.tinh_tuong_quan([5.0, 5.0, 5.0, 5.0], [1.0, 2.0, 3.0, 4.0])
    assert zero_var["pearson"] is None
    assert "Phương sai bằng 0" in zero_var["ghi_chu"]

    # Mẫu quá ít
    small = pt.tinh_tuong_quan([1.0, 2.0], [2.0, 4.0])
    assert small["pearson"] is None

    # Tuyến tính hoàn hảo
    perfect = pt.tinh_tuong_quan([1.0, 2.0, 3.0, 4.0], [10.0, 20.0, 30.0, 40.0])
    assert perfect["n"] == 4
    assert perfect["pearson"] == 1.0
    assert perfect["spearman"] == 1.0


def test_so_sanh_nguon_api_va_tach_biet_thang_aqi_va_utc7() -> None:
    ds_a = [
        {"nguon": "open_meteo", "thoi_gian_utc": "2026-12-27T10:00:00Z", "pm2_5": 20.0, "aqi": 50.0, "tieu_chuan_aqi": "european_aqi"},
        {"nguon": "open_meteo", "thoi_gian_utc": "2026-12-27T11:00:00Z", "pm2_5": 30.0, "aqi": 80.0, "tieu_chuan_aqi": "european_aqi"},
    ]
    ds_b = [
        {"nguon": "openweather", "thoi_gian_utc": "2026-12-27T10:15:00Z", "pm2_5": 15.0, "aqi": 2.0, "tieu_chuan_aqi": "openweather_1_5"},
        {"nguon": "openweather", "thoi_gian_utc": "2026-12-27T11:20:00Z", "pm2_5": 25.0, "aqi": 4.0, "tieu_chuan_aqi": "openweather_1_5"},
    ]
    cmp = pt.so_sanh_cap_nguon(ds_a, ds_b, "pm2_5")
    assert cmp["n"] == 2
    assert cmp["mae"] == 5.0
    assert cmp["mean_diff"] == 5.0

    assert pt._gio_vn("2026-12-27T10:00:00Z") == 17

    tong_hop = pt.phan_tich_toan_dien({"thoi_tiet": [], "chat_luong_khong_khi": ds_a + ds_b})
    assert tong_hop["thong_ke_khong_khi"]["open_meteo"]["tieu_chuan_aqi"] == ["european_aqi"]
    assert tong_hop["thong_ke_khong_khi"]["openweather"]["tieu_chuan_aqi"] == ["openweather_1_5"]
    assert tong_hop["thong_ke_khong_khi"]["open_meteo"]["ty_le_vuot_nguong_canh_bao_aqi"] == 50.0
    assert tong_hop["thong_ke_khong_khi"]["openweather"]["ty_le_vuot_nguong_canh_bao_aqi"] == 50.0


def test_danh_gia_chat_luong_trung_lap_va_sha256_manifest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    snap = tmp_path / "snap.json"
    snap.write_text(
        json.dumps(
            {
                "metadata": {"generated_at": "2026-12-27T11:28:23Z", "source_bucket": "synthetic-test"},
                "thong_ke_quarantine": {},
                "thoi_tiet": [
                    {"id_ban_ghi": "id1", "nguon": "open_meteo", "loai_du_lieu": "thoi_tiet", "thoi_gian_utc": "2026-12-27T10:00:00Z", "nhiet_do_c": 30.0},
                    {"id_ban_ghi": "id1", "nguon": "open_meteo", "loai_du_lieu": "thoi_tiet", "thoi_gian_utc": "2026-12-27T10:00:00Z", "nhiet_do_c": 30.0},
                ],
                "chat_luong_khong_khi": [],
            }
        ),
        encoding="utf-8",
    )
    res_dir = tmp_path / "results"
    man_path = tmp_path / "manifest.json"
    kq = dg.tao_manifest_va_xuat_ket_qua(snap, res_dir, man_path)
    assert kq["tong_ban_ghi"] == 2
    assert kq["so_id_duy_nhat"] == 1
    assert kq["so_ban_ghi_trung_lap"] == 1

    manifest = json.loads(man_path.read_text(encoding="utf-8"))
    assert len(manifest["files_sha256"][snap.as_posix()]) == 64
    assert dg.tinh_sha256_tep(snap) == manifest["files_sha256"][snap.as_posix()]

    # Test CLI main
    monkeypatch.setattr(sys, "argv", ["danh_gia_chat_luong_du_lieu.py", "--snapshot", str(snap), "--results-dir", str(res_dir), "--manifest", str(man_path)])
    assert dg.main() == 0

    # Test phan_tich_du_lieu CLI main & tao_bieu_do_phan_tich
    from scripts import tao_bieu_do_phan_tich as tbd

    monkeypatch.setattr(sys, "argv", ["phan_tich_du_lieu.py", "--snapshot", str(snap), "--results-dir", str(res_dir)])
    assert pt.main() == 0
    assert (res_dir / "analytics_summary.json").exists()
    assert (res_dir / "diurnal_cycle_vn.csv").exists()

    # Kiểm tra sinh biểu đồ trên thư mục kết quả thực tế (offline)
    charts = tbd.tao_tat_ca_bieu_do(Path("docs/analytics/results"), tmp_path / "charts")
    assert len(charts) >= 5
    assert all(c.exists() and "<svg" in c.read_text(encoding="utf-8") for c in charts)

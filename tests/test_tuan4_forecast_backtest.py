"""Kiem thu Rolling-Origin Backtest va tinh nhat quan cua ket qua (Phien 8E)."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from scripts.danh_gia_mo_hinh_du_bao import danh_gia_toan_bo


def test_window_manifest_khong_chong_lan() -> None:
    manifest = json.loads(Path("docs/forecasting/results/window_manifest.json").read_text(encoding="utf-8"))
    val_max_target = max(manifest["validation"]["origin_indices"]) + max(manifest["horizons"])
    test_min_target = min(manifest["test"]["origin_indices"]) + min(manifest["horizons"])
    assert val_max_target < manifest["test"]["start_idx"]
    assert test_min_target >= manifest["test"]["start_idx"]
    assert manifest["validation"]["num_origins"] == 97
    assert manifest["test"]["num_origins"] == 37


def test_ket_qua_backtest_thuc_te_va_sha256() -> None:
    results_dir = Path("docs/forecasting/results")
    comp = json.loads((results_dir / "model_comparison.json").read_text(encoding="utf-8"))
    assert comp["leakage_audit_passed"] is True
    assert comp["leakage_max_abs_diff"] == 0.0

    with (results_dir / "backtest_metrics.csv").open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 15  # 3 targets * 5 models

    with (results_dir / "non_overlapping_backtest_metrics.csv").open("r", encoding="utf-8") as f:
        non_ov_rows = list(csv.DictReader(f))
    assert len(non_ov_rows) == 15
    assert all(int(r["test_n"]) == 40 for r in non_ov_rows)

    with (results_dir / "prediction_interval_metrics.csv").open("r", encoding="utf-8") as f:
        pi_rows = list(csv.DictReader(f))
    assert len(pi_rows) == 60  # 3 targets * 5 models * 4 horizons
    assert all(r["calibration_source"] == "validation_residuals_only" for r in pi_rows)

    # Kiem tra SHA256SUMS.txt khop hoan toan va tat ca artifact dung LF (\n), khong CRLF
    sums_lines = (results_dir / "SHA256SUMS.txt").read_text(encoding="utf-8").strip().splitlines()
    assert len(sums_lines) >= 13
    for line in sums_lines:
        expected_hash, fname = line.split("  ", 1)
        raw_bytes = (results_dir / fname).read_bytes()
        assert b"\r\n" not in raw_bytes, f"Artifact {fname} chua CRLF"
        raw_bytes.decode("utf-8")
        actual_hash = hashlib.sha256(raw_bytes).hexdigest()
        assert actual_hash == expected_hash


def test_ghi_csv_luon_dung_lf_va_tinh_tat_dinh(tmp_path: Path) -> None:
    """Chung minh _ghi_csv ghi UTF-8 LF nhat quan va lap lai cho cung SHA-256."""
    from scripts.danh_gia_mo_hinh_du_bao import _ghi_csv

    rows = [{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]
    p1 = tmp_path / "one.csv"
    p2 = tmp_path / "two.csv"
    _ghi_csv(p1, rows)
    _ghi_csv(p2, rows)
    b1, b2 = p1.read_bytes(), p2.read_bytes()
    assert b"\r\n" not in b1
    assert b1 == b2
    assert hashlib.sha256(b1).hexdigest() == hashlib.sha256(b2).hexdigest()


def test_danh_gia_toan_bo_end_to_end_tren_chuoi_nho(tmp_path: Path) -> None:
    from datetime import datetime, timedelta, timezone

    t0 = datetime(2026, 11, 9, 0, 0, tzinfo=timezone.utc)
    records = []
    for i in range(96):
        ts = (t0 + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        records.append(
            {
                "idx": i,
                "thoi_gian_utc": ts,
                "pm2_5": 18.0 + (i % 24) * 0.4,
                "pm10": 21.0 + (i % 24) * 0.4,
                "aqi": 35.0 + (i % 24) * 0.5,
                "nhiet_do_c": 27.0,
                "do_am_phan_tram": 80.0,
                "toc_do_gio_kmh": 5.0,
            }
        )
    prep_path = tmp_path / "prepared_series.json"
    prep_path.write_text(json.dumps({"records": records}), encoding="utf-8")

    manifest_path = tmp_path / "window_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "validation": {"origin_indices": [35, 41, 47]},
                "test": {"start_idx": 72, "origin_indices": [71]},
                "horizons": [1, 6, 12, 24],
            }
        ),
        encoding="utf-8",
    )

    proto_path = tmp_path / "protocol.json"
    proto_path.write_text(
        json.dumps(
            {
                "protocol_version": "test",
                "source": "open_meteo",
                "models": [
                    {"id": "persistence", "name": "Persistence", "hyperparameter_grid": []},
                    {"id": "ridge_ar", "name": "Ridge AR", "hyperparameter_grid": [{"lambda": 1.0, "use_weather": False}]},
                ],
                "leakage_invariance_audit": {"required_max_abs_diff": 1e-12},
            }
        ),
        encoding="utf-8",
    )

    res = danh_gia_toan_bo(prep_path, manifest_path, proto_path, tmp_path / "out")
    assert res["leakage_audit_passed"] is True
    assert (tmp_path / "out" / "forecast_24h.json").exists()
    assert (tmp_path / "out" / "SHA256SUMS.txt").exists()

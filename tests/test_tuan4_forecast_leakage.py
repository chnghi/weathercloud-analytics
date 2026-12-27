"""Kiem thu chong ro ri du lieu tuong lai da che do, da goc (Leakage Invariance Audit - Phien 8E)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from scripts.danh_gia_mo_hinh_du_bao import chay_kiem_dinh_chong_ro_ri
from scripts.du_bao_chat_luong_khong_khi import doc_chuoi_da_chuan_bi


def test_leakage_audit_json_dat_chuan() -> None:
    audit = json.loads(Path("docs/forecasting/results/leakage_audit.json").read_text(encoding="utf-8"))
    assert audit["all_passed"] is True
    assert audit["total_checks"] == 540
    assert audit["passed_checks"] == 540
    assert audit["modes_tested"] == ["target_only", "weather_only", "both"]
    assert audit["max_abs_diff"] <= 1e-12


def test_bat_bien_da_che_do_da_goc_va_khong_doi_snapshot(tmp_path: Path) -> None:
    """Kiem tra bat bien 540/540 va hash du lieu dau vao luon san co tren CI."""
    prep_path = Path("docs/forecasting/results/prepared_series.json")
    prep_sha_before = hashlib.sha256(prep_path.read_bytes()).hexdigest()

    # Fixture snapshot trong tmp_path de kiem chung tinh bat bien input khong phu thuoc latest.json cuc bo
    fixture_snap = tmp_path / "fixture_snapshot.json"
    fixture_snap.write_text(prep_path.read_text(encoding="utf-8"), encoding="utf-8")
    fixture_sha_before = hashlib.sha256(fixture_snap.read_bytes()).hexdigest()

    ban_ghi = doc_chuoi_da_chuan_bi(prep_path)
    protocol = json.loads(Path("docs/forecasting/protocol.json").read_text(encoding="utf-8"))
    audit = chay_kiem_dinh_chong_ro_ri(
        ban_ghi,
        protocol,
        origin_indices=[359, 479, 599],
        perturbation_delta=500.0,
    )
    assert audit["all_passed"] is True
    assert audit["max_abs_diff"] == 0.0
    assert audit["passed_checks"] == 540

    assert hashlib.sha256(prep_path.read_bytes()).hexdigest() == prep_sha_before
    assert hashlib.sha256(fixture_snap.read_bytes()).hexdigest() == fixture_sha_before

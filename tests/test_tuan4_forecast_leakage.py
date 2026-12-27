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


def test_bat_bien_da_che_do_da_goc_va_khong_doi_snapshot() -> None:
    snap_path = Path("dashboard/data/latest.json")
    snap_sha_before = hashlib.sha256(snap_path.read_bytes()).hexdigest()

    ban_ghi = doc_chuoi_da_chuan_bi(Path("docs/forecasting/results/prepared_series.json"))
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

    snap_sha_after = hashlib.sha256(snap_path.read_bytes()).hexdigest()
    assert snap_sha_before == snap_sha_after

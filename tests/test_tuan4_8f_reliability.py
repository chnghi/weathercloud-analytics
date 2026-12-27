"""Kiem thu don vi (mocked/offline) cho cac ham do tin cay Phien 8F."""

from __future__ import annotations

import json

from scripts.kiem_thu_tin_cay_8f import (
    kiem_tra_idempotency_ban_ghi,
    tao_su_kien_test_eventbridge,
    xac_minh_phuc_hoi_sha256,
)


def test_tao_su_kien_test_eventbridge() -> None:
    ev = tao_su_kien_test_eventbridge("corr-8f-001")
    assert ev["Source"] == "weathercloud.test.8f"
    detail = json.loads(ev["Detail"])
    assert detail["correlation_id"] == "corr-8f-001"


def test_idempotency_dung_logic_production() -> None:
    payload = {
        "hourly": {
            "time": ["2026-12-08T23:00"],
            "european_aqi": [48.0],
            "pm2_5": [28.9],
            "pm10": [30.4],
            "carbon_monoxide": [900.0],
            "nitrogen_dioxide": [25.0],
            "sulphur_dioxide": [20.0],
            "ozone": [30.0],
        }
    }
    res = kiem_tra_idempotency_ban_ghi(payload, payload)
    assert res["lan_1_valid_count"] == 1
    assert res["replay_combined_valid_count"] == 1
    assert res["replay_distinct_id_count"] == 1
    assert res["no_duplicate_records"] is True


def test_xac_minh_phuc_hoi_sha256() -> None:
    v1 = b'{"id_ban_ghi":"test_v1","pm2_5":28.9}\n'
    res = xac_minh_phuc_hoi_sha256(v1, v1)
    assert res["matched"] is True
    assert res["v1_sha256"] == res["recovered_sha256"]

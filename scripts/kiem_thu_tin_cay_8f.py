"""Kiem thu do tin cay AWS co lap (Phien 8F-B - chi chay khi duoc sinh vien phe duyet)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from src.transformation.chuan_hoa import chuan_hoa_open_meteo_khong_khi
from src.validation.kiem_tra_chat_luong import kiem_tra_lo_du_lieu


def tao_su_kien_test_eventbridge(correlation_id: str) -> dict[str, Any]:
    """Tao test event co correlation ID rieng cho custom event bus weathercloud-test-8f-bus."""
    return {
        "Source": "weathercloud.test.8f",
        "DetailType": "WeatherCloud8FDeliveryDLQTest",
        "Detail": json.dumps(
            {
                "correlation_id": correlation_id,
                "purpose": "8F-B isolated EventBridge Delivery DLQ fault test",
            }
        ),
    }


def kiem_tra_idempotency_ban_ghi(
    payload_lan_1: dict[str, Any],
    payload_lan_2: dict[str, Any],
    dia_diem: str = "Ho Chi Minh City",
    vi_do: float = 10.8231,
    kinh_do: float = 106.6297,
) -> dict[str, Any]:
    """Dung chinh logic chuan hoa + kiem tra chat luong production de xac minh idempotency."""
    rec1 = chuan_hoa_open_meteo_khong_khi(payload_lan_1, dia_diem, vi_do, kinh_do, che_do="lich_su")
    rec2 = chuan_hoa_open_meteo_khong_khi(payload_lan_2, dia_diem, vi_do, kinh_do, che_do="lich_su")

    # Gom va khu trung lap theo id_ban_ghi dung logic production
    kq_1 = kiem_tra_lo_du_lieu(rec1)
    kq_2 = kiem_tra_lo_du_lieu(rec1 + rec2)
    hop_le_1, quar_1 = kq_1["hop_le"], kq_1["quarantine"]
    hop_le_2, quar_2 = kq_2["hop_le"], kq_2["quarantine"]

    ids_1 = [r["id_ban_ghi"] for r in hop_le_1]
    ids_2 = [r["id_ban_ghi"] for r in hop_le_2]

    return {
        "lan_1_valid_count": len(hop_le_1),
        "lan_1_quarantine_count": len(quar_1),
        "replay_combined_valid_count": len(hop_le_2),
        "replay_distinct_id_count": len(set(ids_2)),
        "no_duplicate_records": len(ids_2) == len(set(ids_2)) and len(ids_1) == len(ids_2),
        "quarantine_count_after_replay": len(quar_2),
    }


def xac_minh_phuc_hoi_sha256(noi_dung_goc: bytes, noi_dung_phuc_hoi: bytes) -> dict[str, Any]:
    """Doi chieu SHA-256 giua phien ban V1 va du lieu da phuc hoi tu S3 Versioning."""
    h1 = hashlib.sha256(noi_dung_goc).hexdigest()
    h2 = hashlib.sha256(noi_dung_phuc_hoi).hexdigest()
    return {
        "v1_sha256": h1,
        "recovered_sha256": h2,
        "matched": h1 == h2,
    }

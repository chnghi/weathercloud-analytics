"""Kiem thu an toan cho script kiem ke va ke hoach don dep AWS (dry-run)."""

from __future__ import annotations

import pytest

from scripts.kiem_ke_va_don_dep_aws import kiem_tra_pham_vi_an_toan, lap_ke_hoach_don_dep


def test_tu_choi_sai_account_region_prefix_va_ngoai_allowlist() -> None:
    with pytest.raises(ValueError, match="sai AWS Account"):
        kiem_tra_pham_vi_an_toan("111122223333", "us-east-1", "weathercloud-dlq", "sqs_queue")

    with pytest.raises(ValueError, match="sai AWS Region"):
        kiem_tra_pham_vi_an_toan("975049902909", "ap-southeast-1", "weathercloud-dlq", "sqs_queue")

    with pytest.raises(ValueError, match="ngoai allowlist"):
        kiem_tra_pham_vi_an_toan("975049902909", "us-east-1", "weathercloud-role", "iam_role")

    with pytest.raises(ValueError, match="khong thuoc prefix"):
        kiem_tra_pham_vi_an_toan("975049902909", "us-east-1", "other-project-bucket", "s3_bucket")


def test_lap_ke_hoach_don_dep_mac_dinh_dry_run() -> None:
    resources = [
        {"name": "weathercloud-analytics-hcm-20261210", "type": "s3_bucket", "managed_by": "manual"},
        {"name": "weathercloud-test-8f-dlq", "type": "sqs_queue", "managed_by": "session_8f"},
        {"name": "weathercloud/api-keys", "type": "secrets_manager", "managed_by": "manual"},
    ]
    plan = lap_ke_hoach_don_dep("975049902909", "us-east-1", resources, dry_run=True)
    assert plan["dry_run"] is True
    assert plan["total_checked"] == 3
    assert plan["temp_8f_count"] == 1
    assert plan["keep_count"] == 2
    assert all(item["executed"] is False for item in plan["items"])
    assert "CLEANUP NOT EXECUTED" in plan["defense_cleanup_status"]

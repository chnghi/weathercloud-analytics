"""Kiểm thử cấu hình và script triển khai Amazon S3 Lifecycle 90 ngày Tuần 4."""

import json
from pathlib import Path

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import ANY, Stubber

from scripts import cau_hinh_s3_lifecycle as lc


def test_w4_lc_01_json_lifecycle_hop_le_va_du_2_rules():
    """W4-LC-01 & 02: Tệp JSON Lifecycle hợp lệ và có đủ 2 Rules."""
    rules = lc.doc_cau_hinh_muc_tieu(Path("infrastructure/s3/lifecycle-tuan4.json"))
    assert len(rules) == 2
    assert {r["ID"] for r in rules} == {
        "weathercloud-raw-transition-90d",
        "weathercloud-processed-transition-90d",
    }


def test_w4_lc_02_cau_truc_prefix_transition_size_va_khong_expiration():
    """W4-LC-03..09: Kiểm tra Prefix, 90 ngày, STANDARD_IA, > 128 KiB, không Expiration, không chạm prefix khác."""
    rules = lc.doc_cau_hinh_muc_tieu(Path("infrastructure/s3/lifecycle-tuan4.json"))
    theo_id = {r["ID"]: r for r in rules}

    assert theo_id["weathercloud-raw-transition-90d"]["Filter"]["And"]["Prefix"] == "raw/"
    assert theo_id["weathercloud-processed-transition-90d"]["Filter"]["And"]["Prefix"] == "processed/"

    for r in rules:
        assert r["Status"] == "Enabled"
        assert r["Filter"]["And"]["ObjectSizeGreaterThan"] == 131072
        assert r["Transitions"] == [{"Days": 90, "StorageClass": "STANDARD_IA"}]
        assert "Expiration" not in r
        assert "NoncurrentVersionExpiration" not in r
        prefix = r["Filter"]["And"]["Prefix"]
        assert prefix not in ("curated/", "quarantine/", "code/", "scripts/", "athena-results/")


def test_w4_lc_03_chua_co_lifecycle_va_dry_run(tmp_path):
    """W4-LC-10 & 14: Xử lý NoSuchLifecycleConfiguration và chế độ dry-run không gọi put."""
    s3 = boto3.client("s3", region_name="us-east-1")
    stub = Stubber(s3)
    stub.add_client_error(
        "get_bucket_lifecycle_configuration",
        service_error_code="NoSuchLifecycleConfiguration",
        service_message="The lifecycle configuration does not exist",
        http_status_code=404,
    )
    stub.activate()

    tep_backup = tmp_path / "truoc.json"
    kq = lc.trien_khai_lifecycle(
        s3,
        "weathercloud-analytics-hcm-20261210",
        dry_run=True,
        tep_luu_truoc=tep_backup,
    )
    assert kq["trang_thai"] == "dry_run"
    assert kq["can_cap_nhat"] is True
    assert kq["so_rule_hien_tai"] == 0
    assert kq["so_rule_du_kien"] == 2
    assert json.loads(tep_backup.read_text(encoding="utf-8")) == {"Rules": []}
    stub.assert_no_pending_responses()


def test_w4_lc_04_bao_toan_rule_khac_va_trien_khai_thanh_cong():
    """W4-LC-11: Bảo toàn Lifecycle Rule ngoài phạm vi và xác minh sau triển khai."""
    rule_khac = {
        "ID": "rule-ngoai-pham-vi",
        "Filter": {"Prefix": "logs/"},
        "Status": "Enabled",
        "Expiration": {"Days": 365},
    }
    rules_muc_tieu = lc.doc_cau_hinh_muc_tieu()
    rules_sau = [rule_khac, *rules_muc_tieu]

    s3 = boto3.client("s3", region_name="us-east-1")
    stub = Stubber(s3)
    stub.add_response("get_bucket_lifecycle_configuration", {"Rules": [rule_khac]}, {"Bucket": "b"})
    stub.add_response(
        "put_bucket_lifecycle_configuration",
        {},
        {"Bucket": "b", "LifecycleConfiguration": {"Rules": rules_sau}},
    )
    stub.add_response("get_bucket_lifecycle_configuration", {"Rules": rules_sau}, {"Bucket": "b"})
    stub.activate()

    kq = lc.trien_khai_lifecycle(s3, "b", dry_run=False)
    assert kq["trang_thai"] == "da_cap_nhat"
    assert kq["so_rule_xac_minh"] == 3
    assert any(r["ID"] == "rule-ngoai-pham-vi" for r in kq["rules"])
    stub.assert_no_pending_responses()


def test_w4_lc_05_phat_hien_xung_dot_rule():
    """W4-LC-12: Phát hiện xung đột ID hoặc trùng Prefix và dừng an toàn."""
    rules_muc_tieu = lc.doc_cau_hinh_muc_tieu()
    rule_trung_id_khac_cau_hinh = {
        "ID": "weathercloud-raw-transition-90d",
        "Filter": {"Prefix": "raw/"},
        "Status": "Disabled",
    }
    with pytest.raises(ValueError, match="Xung đột cấu hình"):
        lc.kiem_tra_xung_dot_va_gop([rule_trung_id_khac_cau_hinh], rules_muc_tieu)

    rule_trung_prefix = {
        "ID": "other-raw-rule",
        "Filter": {"Prefix": "raw/"},
        "Status": "Enabled",
    }
    with pytest.raises(ValueError, match="Xung đột phạm vi Prefix"):
        lc.kiem_tra_xung_dot_va_gop([rule_trung_prefix], rules_muc_tieu)


def test_w4_lc_06_idempotent_khong_ghi_de_khi_da_giong_het():
    """W4-LC-13: Chạy lại khi đã có đúng 2 Rules không gọi put_bucket_lifecycle_configuration."""
    rules_muc_tieu = lc.doc_cau_hinh_muc_tieu()
    s3 = boto3.client("s3", region_name="us-east-1")
    stub = Stubber(s3)
    stub.add_response("get_bucket_lifecycle_configuration", {"Rules": rules_muc_tieu}, {"Bucket": "b"})
    stub.activate()

    kq = lc.trien_khai_lifecycle(s3, "b", dry_run=False)
    assert kq["trang_thai"] == "khong_thay_doi_idempotent"
    assert kq["so_rule_xac_minh"] == 2
    stub.assert_no_pending_responses()


def test_w4_lc_07_xu_ly_loi_aws_api():
    """W4-LC-14: Xử lý lỗi AccessDenied từ AWS API rõ ràng."""
    s3 = boto3.client("s3", region_name="us-east-1")
    stub = Stubber(s3)
    stub.add_client_error(
        "get_bucket_lifecycle_configuration",
        service_error_code="AccessDenied",
        service_message="Access Denied",
        http_status_code=403,
    )
    stub.activate()

    with pytest.raises(ClientError):
        lc.trien_khai_lifecycle(s3, "b", dry_run=False)
    stub.assert_no_pending_responses()

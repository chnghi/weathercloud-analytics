"""Kiểm thử tĩnh cấu trúc CloudFormation Tuần 2 và gói Lambda ZIP chuẩn Linux x86_64."""

from pathlib import Path
from unittest.mock import patch

from scripts.dong_goi_lambda import dong_goi_zip, kiem_tra_goi_zip


def test_dong_goi_lambda_zip_tuan2(tmp_path: Path):
    def _gia_lap_linux(thu_muc_dich: Path) -> None:
        for pkg in ("requests", "jsonschema", "dotenv"):
            (thu_muc_dich / pkg).mkdir(parents=True, exist_ok=True)
            (thu_muc_dich / pkg / "__init__.py").write_text("", encoding="utf-8")
        (thu_muc_dich / "rpds").mkdir(parents=True, exist_ok=True)
        (thu_muc_dich / "rpds" / "rpds.cpython-311-x86_64-linux-gnu.so").write_bytes(b"ELF")
        (thu_muc_dich / "bin").mkdir(parents=True, exist_ok=True)
        (thu_muc_dich / "bin" / "jsonschema.exe").write_bytes(b"MZ")

    with patch("scripts.dong_goi_lambda.cai_dat_thu_vien_linux", side_effect=_gia_lap_linux):
        tep_zip = dong_goi_zip(duong_dan_xuat=tmp_path / "lambda-tuan2.zip")

    kq = kiem_tra_goi_zip(tep_zip)
    assert kq["hop_le"] is True
    assert kq["tep_windows_khong_tuong_thich"] == []
    assert kq["co_rpds_linux_so"] is True


def test_cloudformation_tuan2_khong_chua_tuan3_va_iam():
    noi_dung = Path("infrastructure/cloudformation/weathercloud-tuan2.yaml").read_text(encoding="utf-8")

    # Không tạo IAM Role/User mới
    assert "AWS::IAM::Role" not in noi_dung
    assert "AWS::IAM::User" not in noi_dung
    assert "LabRoleArn" in noi_dung

    # Chỉ thuộc phạm vi Tuần 2 (không chứa Step Functions, EventBridge, SNS, SQS, CloudWatch)
    assert "AWS::StepFunctions::StateMachine" not in noi_dung
    assert "AWS::Events::Rule" not in noi_dung
    assert "AWS::SNS::Topic" not in noi_dung
    assert "AWS::SQS::Queue" not in noi_dung
    assert "AWS::CloudWatch::Dashboard" not in noi_dung

    assert "weathercloud-analytics-hcm-20261210" in noi_dung
    assert "Runtime: python3.11" in noi_dung
    assert "src.lambda_handlers.lambda_thu_thap.lambda_handler" in noi_dung
    assert "src.lambda_handlers.lambda_chuan_hoa.lambda_handler" in noi_dung

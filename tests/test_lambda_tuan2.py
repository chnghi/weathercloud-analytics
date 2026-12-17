"""Unit Test cho 2 hàm Lambda Tuần 2: Secrets Manager, idempotent khi chạy lại và bảo mật không lộ API Key."""

import io
import json
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from src.ingestion.base_adapter import LoiAPI
from src.lambda_handlers import lambda_chuan_hoa, lambda_thu_thap


class _KhoS3Mock:
    """S3 giả lập trong bộ nhớ phục vụ kiểm thử Lambda Tuần 2."""

    def __init__(self) -> None:
        self.kho: dict[str, bytes] = {}

    def put_object(self, Bucket: str, Key: str, Body: bytes, **kwargs) -> dict:
        self.kho[Key] = Body
        return {"ETag": "mock"}

    def get_object(self, Bucket: str, Key: str) -> dict:
        return {"Body": io.BytesIO(self.kho[Key])}


def test_lambda_thu_thap_doc_secrets_va_khong_lo_key_khi_loi(monkeypatch):
    monkeypatch.setenv("S3_BUCKET_NAME", "bucket-test")
    monkeypatch.setenv("AWS_SECRET_NAME", "weathercloud/api-keys")
    monkeypatch.setenv("OPENWEATHER_API_KEY", "")
    monkeypatch.setenv("VISUAL_CROSSING_API_KEY", "")

    s3_mock = _KhoS3Mock()
    sm_mock = MagicMock()
    sm_mock.get_secret_value.return_value = {
        "SecretString": json.dumps({
            "OPENWEATHER_API_KEY": "BI_MAT_OW_999",
            "VISUAL_CROSSING_API_KEY": "BI_MAT_VC_888",
        })
    }

    def _client(ten: str, **kwargs):
        return s3_mock if ten == "s3" else sm_mock

    with patch("boto3.client", side_effect=_client), \
         patch("src.lambda_handlers.lambda_thu_thap.open_meteo.lay_thoi_tiet_hien_tai", return_value={"current": {"time": "2026-12-17T03:00"}}), \
         patch("src.lambda_handlers.lambda_thu_thap.open_meteo.lay_khong_khi_hien_tai", return_value={"current": {"time": "2026-12-17T03:00"}}), \
         patch("src.lambda_handlers.lambda_thu_thap.openweather.lay_khong_khi_hien_tai", side_effect=LoiAPI("Lỗi xác thực API (HTTP 401).")), \
         patch("src.lambda_handlers.lambda_thu_thap.visual_crossing.lay_thoi_tiet_hien_tai", return_value={"currentConditions": {"datetimeEpoch": 1797476400}}):
        kq = lambda_thu_thap.lambda_handler({}, None)

    assert len(kq["cac_tep_raw"]) == 3
    assert len(kq["cac_loi"]) == 1
    chuoi_kq = json.dumps(kq, ensure_ascii=False)
    assert "BI_MAT_OW_999" not in chuoi_kq
    assert "BI_MAT_VC_888" not in chuoi_kq


def test_lambda_chuan_hoa_chay_lai_cung_dau_vao_khong_trung(monkeypatch):
    monkeypatch.setenv("S3_BUCKET_NAME", "bucket-test")
    s3_mock = _KhoS3Mock()
    moc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M")
    raw_key = "raw/nguon=open_meteo/nam=2026/thang=12/ngay=17/thoi_tiet_030000.json"
    s3_mock.put_object(
        Bucket="bucket-test",
        Key=raw_key,
        Body=json.dumps({
            "latitude": 10.82,
            "longitude": 106.63,
            "current": {
                "time": moc,
                "temperature_2m": 28.0,
                "relative_humidity_2m": 75,
                "precipitation": 0.0,
                "wind_speed_10m": 9.0,
            },
        }).encode("utf-8"),
    )

    event = {
        "s3_bucket": "bucket-test",
        "cac_tep_raw": [{"nguon": "open_meteo", "loai_du_lieu": "thoi_tiet", "s3_key": raw_key}],
    }
    with patch("src.lambda_handlers.lambda_chuan_hoa.boto3.client", return_value=s3_mock):
        kq1 = lambda_chuan_hoa.lambda_handler(event, None)
        kq2 = lambda_chuan_hoa.lambda_handler(event, None)

    assert kq1["thong_ke_dq"]["hop_le"] == 1
    assert kq2["thong_ke_dq"]["hop_le"] == 1
    proc_keys = [k for k in s3_mock.kho if k.startswith("processed/")]
    assert len(proc_keys) == 1
    lines = [l for l in s3_mock.kho[proc_keys[0]].decode("utf-8").splitlines() if l.strip()]
    assert len(lines) == 1

"""Kiểm thử tích hợp cục bộ/mock cho luồng End-to-End WeatherCloud Analytics (Phiên 6B)."""

import json
from datetime import datetime, timezone

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber

from src.alerts.canh_bao_sns import kiem_tra_nguong_aqi
from src.storage.luu_tru import (
    luu_jsonl_idempotent_cuc_bo,
    tao_duong_dan_processed,
    tao_duong_dan_raw,
)
from src.transformation.chuan_hoa import chuan_hoa_open_meteo_thoi_tiet, chuan_hoa_openweather_khong_khi
from src.validation.kiem_tra_chat_luong import kiem_tra_lo_du_lieu


def test_tuan4_e2e_01_raw_sang_processed_partition_va_schema(tmp_path):
    """Kiểm tra nhất quán raw -> chuẩn hóa -> DQ -> partition Hive-style và idempotency."""
    now_utc = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    moc_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    raw_path = tao_duong_dan_raw("open_meteo", "thoi_tiet", moc_iso)
    proc_path = tao_duong_dan_processed("thoi_tiet", "open_meteo", moc_iso, theo_gio=True)
    assert raw_path.startswith("raw/nguon=open_meteo/")
    assert proc_path.startswith("processed/thoi_tiet/nguon=open_meteo/") and proc_path.endswith(".jsonl")

    payload = {
        "current": {
            "time": moc_iso,
            "temperature_2m": 31.5,
            "relative_humidity_2m": 60.0,
            "rain": 0.0,
            "wind_speed_10m": 12.0,
        }
    }
    ds = chuan_hoa_open_meteo_thoi_tiet(payload, "Ho Chi Minh City", 10.8231, 106.6297, che_do="hien_tai")
    kq = kiem_tra_lo_du_lieu(ds)
    hop_le, q, trung = kq["hop_le"], kq["quarantine"], kq["trung_lap"]
    assert len(hop_le) == 1 and len(q) == 0 and len(trung) == 0
    assert hop_le[0]["don_vi_do"]["nhiet_do"] == "C"

    teps1 = luu_jsonl_idempotent_cuc_bo(hop_le, tmp_path)
    teps2 = luu_jsonl_idempotent_cuc_bo(hop_le, tmp_path)
    assert len(teps1) == 1 and teps1 == teps2
    lines = [json.loads(x) for x in teps2[0].read_text(encoding="utf-8").splitlines() if x.strip()]
    assert len(lines) == 1


def test_tuan4_e2e_02_tach_biet_thang_aqi_va_canh_bao():
    """Kiểm tra tách biệt thang AQI OpenWeather (1-5) và Open-Meteo European AQI (0-500)."""
    now_ts = int(datetime.now(timezone.utc).timestamp())
    ow_payload = {
        "list": [
            {
                "dt": now_ts,
                "main": {"aqi": 5},
                "components": {"pm2_5": 86.88, "pm10": 94.19, "co": 620.0, "no2": 6.4, "so2": 4.2, "o3": 110.4},
            }
        ]
    }
    ds_ow = chuan_hoa_openweather_khong_khi(ow_payload, "Ho Chi Minh City", 10.8231, 106.6297, che_do="hien_tai")
    assert ds_ow[0]["tieu_chuan_aqi"] == "openweather_1_5"
    assert ds_ow[0]["thang_aqi"] == "1-5"
    assert kiem_tra_nguong_aqi(ds_ow[0]) is not None
    assert kiem_tra_nguong_aqi({"tieu_chuan_aqi": "european_aqi", "aqi": 43.0}) is None


def test_tuan4_e2e_03_du_lieu_rong_thieu_truong_va_loi_aws_mock():
    """Kiểm tra xử lý dữ liệu rỗng/thiếu trường và lỗi AWS API qua botocore Stubber."""
    assert chuan_hoa_open_meteo_thoi_tiet({}, "Ho Chi Minh City", 10.8231, 106.6297, che_do="hien_tai") == []
    kq = kiem_tra_lo_du_lieu([{"nguon": "open_meteo"}])
    assert kq["hop_le"] == [] and len(kq["quarantine"]) == 1

    sfn = boto3.client("stepfunctions", region_name="us-east-1")
    stub = Stubber(sfn)
    stub.add_client_error("start_execution", service_error_code="AccessDeniedException")
    stub.activate()
    with pytest.raises(ClientError):
        sfn.start_execution(stateMachineArn="arn:aws:states:us-east-1:975049902909:stateMachine:weathercloud-pipeline", input="{}")
    stub.assert_no_pending_responses()

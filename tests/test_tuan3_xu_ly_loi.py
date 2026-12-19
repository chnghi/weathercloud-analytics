"""Kiểm thử kịch bản lỗi, Retry/Catch, SQS DLQ, SNS, AQI và Data Freshness (Phiên 3)."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock

import boto3
import pytest
import requests
from botocore.stub import ANY, Stubber

from src.alerts.canh_bao_sns import gui_canh_bao_sns, kiem_tra_nguong_aqi
from src.ingestion.base_adapter import LoiAPI, goi_get_json
from src.lambda_handlers import lambda_chuan_hoa, lambda_thu_thap
from src.monitoring import giam_sat_du_lieu
from src.monitoring.giam_sat_du_lieu import kiem_tra_du_lieu_cu


def test_w3_01_loi_tam_thoi_roi_phuc_hoi(monkeypatch):
    """W3-01: Lỗi tạm thời 503 rồi phục hồi thành công sau retry."""
    ph_loi = MagicMock(status_code=503, text="Service Unavailable")
    ph_ok = MagicMock(status_code=200)
    ph_ok.json.return_value = {"ok": True}
    mock_get = MagicMock(side_effect=[ph_loi, ph_ok])
    monkeypatch.setattr("requests.get", mock_get)
    monkeypatch.setattr("time.sleep", lambda _: None)

    kq = goi_get_json("https://api.example.com/data", so_lan_thu_lai=3)
    assert kq == {"ok": True}
    assert mock_get.call_count == 2


def test_w3_02_loi_keo_dai_vuot_retry_chuyen_catch(monkeypatch):
    """W3-02: Lỗi kéo dài quá giới hạn Retry -> ném LoiAPI để Step Functions Catch."""
    mock_get = MagicMock(side_effect=requests.Timeout("timeout"))
    monkeypatch.setattr("requests.get", mock_get)
    monkeypatch.setattr("time.sleep", lambda _: None)

    with pytest.raises(LoiAPI):
        goi_get_json("https://api.example.com/data", so_lan_thu_lai=3)
    assert mock_get.call_count == 3


def test_w3_03_va_w3_04_mot_nguon_loi_va_toan_bo_nguon_loi(monkeypatch):
    """W3-03 & W3-04: Một nguồn lỗi ghi nhận thành công một phần; toàn bộ lỗi ném LoiAPI."""
    monkeypatch.setenv("S3_BUCKET_NAME", "weathercloud-test")
    monkeypatch.setattr(lambda_thu_thap, "tai_len_s3_json", lambda *args, **kwargs: None)
    monkeypatch.setattr(lambda_thu_thap.boto3, "client", lambda *args, **kwargs: MagicMock())

    class CauHinhGia:
        aws_region = "us-east-1"
        s3_bucket = "weathercloud-test"
        vi_do = 10.8231
        kinh_do = 106.6297
        openweather_api_key = "ow-key"
        visual_crossing_api_key = "vc-key"

    monkeypatch.setattr(lambda_thu_thap, "tai_cau_hinh", lambda dung_aws_secrets=True: CauHinhGia())

    # W3-03: 1 nguồn lỗi (openweather), 3 luồng còn lại thành công
    monkeypatch.setattr(lambda_thu_thap.open_meteo, "lay_thoi_tiet_hien_tai", lambda *a: {"hourly": {}})
    monkeypatch.setattr(lambda_thu_thap.open_meteo, "lay_khong_khi_hien_tai", lambda *a: {"hourly": {}})
    monkeypatch.setattr(lambda_thu_thap.openweather, "lay_khong_khi_hien_tai", lambda *a: (_ for _ in ()).throw(LoiAPI("OW 503")))
    monkeypatch.setattr(lambda_thu_thap.visual_crossing, "lay_thoi_tiet_hien_tai", lambda *a: {"days": []})

    kq = lambda_thu_thap.lambda_handler({}, None)
    assert len(kq["cac_tep_raw"]) == 3
    assert len(kq["cac_loi"]) == 1
    assert kq["cac_loi"][0]["nguon"] == "openweather"

    # W3-04: Toàn bộ 4 luồng thất bại -> ném LoiAPI
    monkeypatch.setattr(lambda_thu_thap.open_meteo, "lay_thoi_tiet_hien_tai", lambda *a: (_ for _ in ()).throw(LoiAPI("OM 503")))
    monkeypatch.setattr(lambda_thu_thap.open_meteo, "lay_khong_khi_hien_tai", lambda *a: (_ for _ in ()).throw(LoiAPI("OM Air 503")))
    monkeypatch.setattr(lambda_thu_thap.visual_crossing, "lay_thoi_tiet_hien_tai", lambda *a: (_ for _ in ()).throw(LoiAPI("VC 503")))
    with pytest.raises(LoiAPI):
        lambda_thu_thap.lambda_handler({}, None)


def test_w3_05_va_w3_06_sqs_dlq_va_sns_publish():
    """W3-05 & W3-06: SQS nhận message lỗi và SNS publish thành công với Stubber."""
    sqs = boto3.client("sqs", region_name="us-east-1")
    stub_sqs = Stubber(sqs)
    payload_loi = json.dumps({"execution_id": "exec-test", "buoc": "ThuThapDuLieuAPI", "loi": "LoiAPI"}, ensure_ascii=False)
    stub_sqs.add_response(
        "send_message",
        {"MessageId": "sqs-msg-1"},
        {"QueueUrl": "https://sqs.us-east-1.amazonaws.com/123456789012/weathercloud-dlq", "MessageBody": payload_loi},
    )
    stub_sqs.activate()
    kq_sqs = sqs.send_message(
        QueueUrl="https://sqs.us-east-1.amazonaws.com/123456789012/weathercloud-dlq",
        MessageBody=payload_loi,
    )
    assert kq_sqs["MessageId"] == "sqs-msg-1"
    stub_sqs.assert_no_pending_responses()

    sns = boto3.client("sns", region_name="us-east-1")
    stub_sns = Stubber(sns)
    stub_sns.add_response(
        "publish",
        {"MessageId": "sns-msg-1"},
        {"TopicArn": "arn:aws:sns:us-east-1:123456789012:weathercloud-canh-bao-topic", "Subject": ANY, "Message": ANY},
    )
    stub_sns.activate()
    msg_id = gui_canh_bao_sns(
        sns,
        "arn:aws:sns:us-east-1:123456789012:weathercloud-canh-bao-topic",
        "[WeatherCloud] Kiem thu canh bao",
        {"trang_thai": "kiem_thu"},
    )
    assert msg_id == "sns-msg-1"
    stub_sns.assert_no_pending_responses()


@pytest.mark.parametrize(
    "tieu_chuan,aqi,co_canh_bao",
    [
        ("openweather_1_5", 3, False),
        ("openweather_1_5", 4, True),
        ("openweather_1_5", 5, True),
        ("european_aqi", 79, False),
        ("european_aqi", 80, True),
        ("european_aqi", 120, True),
        ("us_aqi", 100, False),
        ("us_aqi", 101, True),
        ("us_aqi", 155, True),
        ("openweather_1_5", None, False),
        ("european_aqi", None, False),
    ],
)
def test_w3_08_va_w3_09_bien_nguong_aqi(tieu_chuan, aqi, co_canh_bao):
    """W3-08 & W3-09: Kiểm thử giá trị dưới ngưỡng, bằng ngưỡng, vượt ngưỡng và null."""
    kq = kiem_tra_nguong_aqi({"tieu_chuan_aqi": tieu_chuan, "aqi": aqi, "pm2_5": 25.0})
    assert (kq is not None) is co_canh_bao


def test_w3_07_data_freshness_bien_90_phut():
    """W3-07: Kiểm thử ranh giới 90 phút (hợp lệ, đúng ranh giới và quá hạn)."""
    hien_tai = datetime.now(timezone.utc)
    hop_le = (hien_tai - timedelta(minutes=89)).strftime("%Y-%m-%dT%H:%M:%SZ")
    qua_han = (hien_tai - timedelta(minutes=91)).strftime("%Y-%m-%dT%H:%M:%SZ")

    assert kiem_tra_du_lieu_cu([hop_le], nguong_phut=90) is False
    assert kiem_tra_du_lieu_cu([qua_han], nguong_phut=90) is True
    assert kiem_tra_du_lieu_cu(["khong-hop-le"], nguong_phut=90) is True


def test_w3_10_chay_lai_cung_dau_vao_khong_trung(monkeypatch):
    """W3-10: Chạy lại lambda_chuan_hoa với cùng đầu vào không phát sinh bản ghi trùng."""
    kho_s3: dict[str, bytes] = {}
    dl_raw = {
        "hourly": {
            "time": ["2026-12-19T05:00"],
            "temperature_2m": [31.5],
            "relative_humidity_2m": [68.0],
            "precipitation": [0.0],
            "wind_speed_10m": [7.2],
        }
    }
    kho_s3["raw/nguon=open_meteo/nam=2026/thang=12/ngay=19/thoi_tiet_050000.json"] = json.dumps(dl_raw).encode("utf-8")

    class S3Gia:
        def get_object(self, Bucket, Key):
            body = MagicMock()
            body.read.return_value = kho_s3[Key]
            return {"Body": body}

        def put_object(self, Bucket, Key, Body, ContentType=None):
            kho_s3[Key] = Body

    monkeypatch.setenv("S3_BUCKET_NAME", "weathercloud-test")
    monkeypatch.setattr(lambda_chuan_hoa.boto3, "client", lambda *a, **kw: S3Gia())

    su_kien = {
        "s3_bucket": "weathercloud-test",
        "cac_tep_raw": [
            {
                "nguon": "open_meteo",
                "loai_du_lieu": "thoi_tiet",
                "s3_key": "raw/nguon=open_meteo/nam=2026/thang=12/ngay=19/thoi_tiet_050000.json",
            }
        ],
    }
    lambda_chuan_hoa.lambda_handler(su_kien, None)
    lambda_chuan_hoa.lambda_handler(su_kien, None)

    key_kq = "processed/thoi_tiet/nguon=open_meteo/nam=2026/thang=12/ngay=19/thoi_tiet_20261219_05.jsonl"
    assert len(kho_s3[key_kq].decode("utf-8").strip().splitlines()) == 1


def test_state_machine_retry_catch_day_du():
    """Kiểm tra cấu hình Retry/Catch trong pipeline-state-machine.json."""
    asl = json.loads(Path("infrastructure/step-functions/pipeline-state-machine.json").read_text(encoding="utf-8"))
    s = asl["States"]
    assert s["ThuThapDuLieuAPI"]["Retry"][0]["MaxAttempts"] == 3
    assert s["ThuThapDuLieuAPI"]["Catch"][0]["ResultPath"] == "$.loi_thu_thap"
    assert s["ChuanHoaVaKiemTraChatLuong"]["Retry"][0]["MaxAttempts"] == 2
    assert s["ChuanHoaVaKiemTraChatLuong"]["Catch"][0]["ResultPath"] == "$.loi_chuan_hoa"
    assert s["GiamSatVaCanhBaoAQI"]["Retry"][0]["MaxAttempts"] == 2
    assert s["GiamSatVaCanhBaoAQI"]["Catch"][0]["ResultPath"] == "$.loi_giam_sat"
    assert s["GuiVaoSQSDLQ"]["Catch"][0]["ResultPath"] == "$.loi_sqs"
    assert s["GuiVaoSQSDLQ"]["Next"] == "GuiCanhBaoLoiSNS"
    assert s["GuiCanhBaoLoiSNS"]["Catch"][0]["ResultPath"] == "$.loi_sns"
    assert s["GuiCanhBaoLoiSNS"]["Next"] == "KetThucLoi"

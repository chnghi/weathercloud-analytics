"""Kiểm thử Lambda giám sát, ngưỡng AQI, dữ liệu cũ, Step Functions và CloudFormation Tuần 3."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import boto3
from botocore.stub import ANY, Stubber

from src.alerts.canh_bao_sns import kiem_tra_nguong_aqi
from src.monitoring import giam_sat_du_lieu
from src.monitoring.giam_sat_du_lieu import kiem_tra_du_lieu_cu


def test_kiem_tra_nguong_aqi_theo_tung_thang_do():
    assert kiem_tra_nguong_aqi({"tieu_chuan_aqi": "openweather_1_5", "aqi": 4, "pm2_5": 35.0}) is not None
    assert kiem_tra_nguong_aqi({"tieu_chuan_aqi": "openweather_1_5", "aqi": 3, "pm2_5": 15.0}) is None
    assert kiem_tra_nguong_aqi({"tieu_chuan_aqi": "european_aqi", "aqi": 80, "pm2_5": 40.0}) is not None
    assert kiem_tra_nguong_aqi({"tieu_chuan_aqi": "european_aqi", "aqi": 79, "pm2_5": 20.0}) is None
    assert kiem_tra_nguong_aqi({"tieu_chuan_aqi": "us_aqi", "aqi": 101, "pm2_5": 36.0}) is not None
    assert kiem_tra_nguong_aqi({"tieu_chuan_aqi": "us_aqi", "aqi": 100, "pm2_5": 35.0}) is None
    assert kiem_tra_nguong_aqi({"tieu_chuan_aqi": "european_aqi", "aqi": None}) is None


def test_kiem_tra_du_lieu_cu_qua_90_phut():
    hien_tai = datetime.now(timezone.utc)
    moc_moi = (hien_tai - timedelta(minutes=15)).strftime("%Y-%m-%dT%H:%M:%SZ")
    moc_cu = (hien_tai - timedelta(minutes=120)).strftime("%Y-%m-%dT%H:%M:%SZ")

    assert kiem_tra_du_lieu_cu([], nguong_phut=90) is True
    assert kiem_tra_du_lieu_cu([moc_cu], nguong_phut=90) is True
    assert kiem_tra_du_lieu_cu([moc_moi], nguong_phut=90) is False


def test_lambda_giam_sat_thanh_cong_toan_phan(monkeypatch):
    moc_moi = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sns = boto3.client("sns", region_name="us-east-1")
    sqs = boto3.client("sqs", region_name="us-east-1")
    cw = boto3.client("cloudwatch", region_name="us-east-1")

    stub_cw = Stubber(cw)
    stub_cw.add_response("put_metric_data", {}, {"Namespace": "WeatherCloud/Pipeline", "MetricData": ANY})
    stub_cw.activate()

    monkeypatch.setenv("SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789012:topic")
    monkeypatch.setenv("SQS_DLQ_URL", "https://sqs.us-east-1.amazonaws.com/123456789012/dlq")
    monkeypatch.setattr(
        giam_sat_du_lieu.boto3,
        "client",
        lambda svc, region_name=None: {"sns": sns, "sqs": sqs, "cloudwatch": cw}[svc],
    )

    su_kien = {
        "ban_ghi_khong_khi": [
            {"nguon": "open_meteo", "tieu_chuan_aqi": "european_aqi", "aqi": 45.0, "thoi_gian_utc": moc_moi},
            {"nguon": "openweather", "tieu_chuan_aqi": "openweather_1_5", "aqi": 2.0, "thoi_gian_utc": moc_moi},
        ],
        "moc_theo_nguon": {
            "open_meteo": [moc_moi],
            "openweather": [moc_moi],
            "visual_crossing": [moc_moi],
        },
        "cac_loi_thu_thap": [],
    }
    kq = giam_sat_du_lieu.lambda_handler(su_kien, None)
    assert kq["trang_thai"] == "thanh_cong_toan_phan"
    assert kq["so_canh_bao"] == 0
    stub_cw.assert_no_pending_responses()


def test_lambda_giam_sat_loi_mot_phan_va_aqi_cao(monkeypatch):
    moc_moi = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sns = boto3.client("sns", region_name="us-east-1")
    sqs = boto3.client("sqs", region_name="us-east-1")
    cw = boto3.client("cloudwatch", region_name="us-east-1")

    stub_sns = Stubber(sns)
    stub_sns.add_response("publish", {"MessageId": "m1"}, {"TopicArn": ANY, "Subject": ANY, "Message": ANY})
    stub_sns.add_response("publish", {"MessageId": "m2"}, {"TopicArn": ANY, "Subject": ANY, "Message": ANY})
    stub_sns.activate()

    stub_sqs = Stubber(sqs)
    stub_sqs.add_response("send_message", {"MessageId": "q1"}, {"QueueUrl": ANY, "MessageBody": ANY})
    stub_sqs.activate()

    stub_cw = Stubber(cw)
    stub_cw.add_response("put_metric_data", {}, {"Namespace": "WeatherCloud/Pipeline", "MetricData": ANY})
    stub_cw.activate()

    monkeypatch.setenv("SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789012:topic")
    monkeypatch.setenv("SQS_DLQ_URL", "https://sqs.us-east-1.amazonaws.com/123456789012/dlq")
    monkeypatch.setattr(
        giam_sat_du_lieu.boto3,
        "client",
        lambda svc, region_name=None: {"sns": sns, "sqs": sqs, "cloudwatch": cw}[svc],
    )

    su_kien = {
        "ban_ghi_khong_khi": [
            {"nguon": "open_meteo", "tieu_chuan_aqi": "european_aqi", "aqi": 85.0, "pm2_5": 42.0, "thoi_gian_utc": moc_moi},
        ],
        "moc_theo_nguon": {
            "open_meteo": [moc_moi],
            "openweather": [moc_moi],
            "visual_crossing": [moc_moi],
        },
        "cac_loi_thu_thap": [{"nguon": "visual_crossing", "loai_du_lieu": "thoi_tiet", "loi": "Timeout"}],
    }
    kq = giam_sat_du_lieu.lambda_handler(su_kien, None)
    assert kq["trang_thai"] == "thanh_cong_mot_phan"
    assert "LOI_NGUON:visual_crossing" in kq["chi_tiet"]
    assert "AQI_CAO_open_meteo" in kq["chi_tiet"]
    stub_sns.assert_no_pending_responses()
    stub_sqs.assert_no_pending_responses()
    stub_cw.assert_no_pending_responses()


def test_step_functions_va_cloudformation_tuan3():
    asl = json.loads(Path("infrastructure/step-functions/pipeline-state-machine.json").read_text(encoding="utf-8"))
    states = asl["States"]
    assert asl["StartAt"] == "ThuThapDuLieuAPI"
    assert states["ThuThapDuLieuAPI"]["TimeoutSeconds"] == 130
    assert states["ChuanHoaVaKiemTraChatLuong"]["TimeoutSeconds"] == 70
    assert states["GiamSatVaCanhBaoAQI"]["TimeoutSeconds"] == 70
    assert states["KetThucThanhCong"]["Type"] == "Succeed"
    assert states["KetThucLoi"]["Type"] == "Fail"

    cfn = Path("infrastructure/cloudformation/weathercloud-tuan3.yaml").read_text(encoding="utf-8")
    for khong_duoc_co in ("AWS::IAM::Role", "AWS::S3::Bucket", "AWS::Glue::Job", "AWS::Events::Rule"):
        assert khong_duoc_co not in cfn

"""Kiểm thử CloudWatch Custom Metrics, Stale Data Detection và CloudWatch Alarms Tuần 3."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import boto3
import yaml
from botocore.stub import ANY, Stubber

from src.monitoring import giam_sat_du_lieu


class _CfnTag:
    def __init__(self, loader: yaml.SafeLoader, tag_suffix: str, node: yaml.Node) -> None:
        self.tag = tag_suffix
        self.value = loader.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else loader.construct_sequence(node)


def _doc_cfn_tuan3() -> dict[str, Any]:
    class CfnLoader(yaml.SafeLoader):
        pass

    CfnLoader.add_multi_constructor("!", lambda loader, suffix, node: _CfnTag(loader, suffix, node))
    noi_dung = Path("infrastructure/cloudformation/weathercloud-tuan3.yaml").read_text(encoding="utf-8")
    return yaml.load(noi_dung, Loader=CfnLoader)


def test_w3_cw_01_custom_metrics_day_du_khi_thanh_cong(monkeypatch):
    """W3-CW-01: Lambda giám sát gửi đầy đủ Custom Metrics lên Namespace WeatherCloud/Pipeline."""
    moc_moi = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sns = boto3.client("sns", region_name="us-east-1")
    sqs = boto3.client("sqs", region_name="us-east-1")
    cw = boto3.client("cloudwatch", region_name="us-east-1")

    metrics_da_gui: list[dict[str, Any]] = []
    orig_put = cw.put_metric_data

    def bat_put_metric_data(**kwargs):
        metrics_da_gui.extend(kwargs["MetricData"])
        return orig_put(**kwargs)

    stub_cw = Stubber(cw)
    stub_cw.add_response("put_metric_data", {}, {"Namespace": "WeatherCloud/Pipeline", "MetricData": ANY})
    stub_cw.activate()

    monkeypatch.setattr(cw, "put_metric_data", bat_put_metric_data)
    monkeypatch.setenv("SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789012:topic")
    monkeypatch.setenv("SQS_DLQ_URL", "https://sqs.us-east-1.amazonaws.com/123456789012/dlq")
    monkeypatch.setattr(
        giam_sat_du_lieu.boto3,
        "client",
        lambda svc, region_name=None: {"sns": sns, "sqs": sqs, "cloudwatch": cw}[svc],
    )

    su_kien = {
        "thong_ke_dq": {"tong": 4, "hop_le": 4, "quarantine": 0, "ty_le_hop_le": 100.0},
        "ban_ghi_khong_khi": [
            {"nguon": "open_meteo", "tieu_chuan_aqi": "european_aqi", "aqi": 40.0, "thoi_gian_utc": moc_moi},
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

    theo_ten = {m["MetricName"]: m for m in metrics_da_gui}
    assert theo_ten["ThanhCongToanPhan"]["Value"] == 1.0
    assert theo_ten["ThanhCongMotPhan"]["Value"] == 0.0
    assert theo_ten["SoNguonThanhCong"]["Value"] == 3.0
    assert theo_ten["SoNguonLoi"]["Value"] == 0.0
    assert theo_ten["SoBanGhiHopLe"]["Value"] == 4.0
    assert theo_ten["SoBanGhiQuarantine"]["Value"] == 0.0
    assert theo_ten["TyLeDuLieuHopLe"]["Value"] == 100.0
    assert theo_ten["TyLeDuLieuHopLe"]["Unit"] == "Percent"
    assert theo_ten["SoNguonDuLieuCu"]["Value"] == 0.0
    stub_cw.assert_no_pending_responses()


def test_w3_cw_02_stale_data_va_loi_mot_phan_gui_metric_va_sns(monkeypatch):
    """W3-CW-02: Phát hiện Stale Data > 90 phút và ghi nhận SoNguonDuLieuCu, DuLieuCuTheoNguon."""
    moc_moi = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    moc_cu = (datetime.now(timezone.utc) - timedelta(minutes=120)).strftime("%Y-%m-%dT%H:%M:%SZ")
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

    metrics_da_gui: list[dict[str, Any]] = []
    orig_put = cw.put_metric_data

    def bat_put_metric_data(**kwargs):
        metrics_da_gui.extend(kwargs["MetricData"])
        return orig_put(**kwargs)

    stub_cw = Stubber(cw)
    stub_cw.add_response("put_metric_data", {}, {"Namespace": "WeatherCloud/Pipeline", "MetricData": ANY})
    stub_cw.activate()

    monkeypatch.setattr(cw, "put_metric_data", bat_put_metric_data)
    monkeypatch.setenv("SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789012:topic")
    monkeypatch.setenv("SQS_DLQ_URL", "https://sqs.us-east-1.amazonaws.com/123456789012/dlq")
    monkeypatch.setattr(
        giam_sat_du_lieu.boto3,
        "client",
        lambda svc, region_name=None: {"sns": sns, "sqs": sqs, "cloudwatch": cw}[svc],
    )

    su_kien = {
        "thong_ke_dq": {"tong": 4, "hop_le": 3, "quarantine": 1, "ty_le_hop_le": 75.0},
        "ban_ghi_khong_khi": [
            {"nguon": "open_meteo", "tieu_chuan_aqi": "european_aqi", "aqi": 40.0, "thoi_gian_utc": moc_moi},
        ],
        "moc_theo_nguon": {
            "open_meteo": [moc_moi],
            "openweather": [moc_cu],
            "visual_crossing": [moc_moi],
        },
        "cac_loi_thu_thap": [{"nguon": "openweather", "loai_du_lieu": "khong_khi", "loi": "Timeout"}],
    }
    kq = giam_sat_du_lieu.lambda_handler(su_kien, None)
    assert kq["trang_thai"] == "thanh_cong_mot_phan"
    assert "DU_LIEU_CU_openweather" in kq["chi_tiet"]

    theo_ten = {m["MetricName"]: m for m in metrics_da_gui}
    assert theo_ten["SoNguonDuLieuCu"]["Value"] == 1.0
    assert theo_ten["SoNguonLoi"]["Value"] == 1.0
    assert theo_ten["SoNguonThanhCong"]["Value"] == 2.0
    assert theo_ten["TyLeDuLieuHopLe"]["Value"] == 75.0
    assert theo_ten["DuLieuCuTheoNguon"]["Dimensions"] == [{"Name": "Nguon", "Value": "openweather"}]
    stub_sns.assert_no_pending_responses()
    stub_sqs.assert_no_pending_responses()
    stub_cw.assert_no_pending_responses()


def test_w3_cw_03_cloudwatch_alarms_trong_cfn_hop_le():
    """W3-CW-03: 5 CloudWatch Alarms đúng tên, ngưỡng, SNS action, 4 Tags và không có Dashboard."""
    cfn = _doc_cfn_tuan3()
    resources = cfn["Resources"]

    loai_tai_nguyen = {res["Type"] for res in resources.values()}
    assert "AWS::CloudWatch::Dashboard" not in loai_tai_nguyen

    alarms = {k: v for k, v in resources.items() if v["Type"] == "AWS::CloudWatch::Alarm"}
    assert len(alarms) == 5

    ten_alarms = {res["Properties"]["AlarmName"] for res in alarms.values()}
    assert ten_alarms == {
        "weathercloud-dlq-co-loi",
        "weathercloud-pipeline-that-bai",
        "weathercloud-lambda-thu-thap-loi",
        "weathercloud-du-lieu-cu-stale",
        "weathercloud-ty-le-hop-le-thap",
    }

    for res in alarms.values():
        props = res["Properties"]
        assert props["EvaluationPeriods"] >= 1
        assert props["Period"] >= 300
        assert props["TreatMissingData"] == "notBreaching"
        assert len(props["AlarmActions"]) == 1
        assert isinstance(props["AlarmActions"][0], _CfnTag)
        assert props["AlarmActions"][0].value == "WeatherCloudSnsTopic"
        tags = {t["Key"]: t["Value"] for t in props["Tags"]}
        assert tags == {
            "Project": "WeatherCloud-Analytics",
            "Owner": "student",
            "Environment": "Learner-Lab",
            "Week": "Week-03",
        }

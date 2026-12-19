"""Kiểm thử tích hợp đầu-cuối (End-to-End) và tính nhất quán hạ tầng Tuần 3."""

import json
from datetime import datetime, timezone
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


def test_w3_e2e_01_nhat_quan_cfn_state_machine_eventbridge_alarms():
    """W3-E2E-01: Kiểm tra tính nhất quán đầu-cuối giữa CFN, Step Functions, EventBridge và 5 Alarms."""
    cfn = _doc_cfn_tuan3()
    resources = cfn["Resources"]
    asl = json.loads(Path("infrastructure/step-functions/pipeline-state-machine.json").read_text(encoding="utf-8"))

    # 1. Step Functions có đủ 6 State chuẩn và nối tiếp 3 Lambda
    states = asl["States"]
    assert asl["StartAt"] == "ThuThapDuLieuAPI"
    assert states["ThuThapDuLieuAPI"]["Next"] == "ChuanHoaVaKiemTraChatLuong"
    assert states["ChuanHoaVaKiemTraChatLuong"]["Next"] == "GiamSatVaCanhBaoAQI"
    assert states["GiamSatVaCanhBaoAQI"]["Next"] == "KetThucThanhCong"

    # 2. EventBridge Rule ở trạng thái DISABLED và trỏ tới WeatherCloudStateMachine + EventBridge DLQ
    eb = resources["EventBridgeThuThap60Phut"]["Properties"]
    assert eb["ScheduleExpression"] == "rate(60 minutes)"
    assert eb["State"] == "DISABLED"
    assert eb["Targets"][0]["Arn"].value == "WeatherCloudStateMachine"
    assert eb["Targets"][0]["DeadLetterConfig"]["Arn"].value == "WeatherCloudEventBridgeDLQ.Arn"

    # 3. Đủ 5 CloudWatch Alarms liên kết WeatherCloudSnsTopic và không có Dashboard Tuần 4
    alarms = [res for res in resources.values() if res["Type"] == "AWS::CloudWatch::Alarm"]
    assert len(alarms) == 5
    for alarm in alarms:
        assert alarm["Properties"]["AlarmActions"][0].value == "WeatherCloudSnsTopic"
        assert alarm["Properties"]["TreatMissingData"] == "notBreaching"

    assert all(res["Type"] != "AWS::CloudWatch::Dashboard" for res in resources.values())


def test_w3_e2e_02_chuoi_dau_ra_chuan_hoa_sang_giam_sat(monkeypatch):
    """W3-E2E-02: Đầu ra chuẩn của Lambda chuẩn hóa tương thích hoàn toàn với Lambda giám sát."""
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

    dau_ra_chuan_hoa = {
        "s3_bucket": "weathercloud-analytics-hcm-20261210",
        "thong_ke_dq": {
            "tong_so": 4,
            "hop_le": 4,
            "quarantine": 0,
            "trung_lap": 0,
            "ty_le_loi": 0.0,
            "canh_bao_batch": False,
        },
        "ban_ghi_khong_khi": [
            {
                "nguon": "open_meteo",
                "tieu_chuan_aqi": "european_aqi",
                "aqi": 47.0,
                "thoi_gian_utc": moc_moi,
            },
            {
                "nguon": "openweather",
                "tieu_chuan_aqi": "openweather_1_5",
                "aqi": 2.0,
                "thoi_gian_utc": moc_moi,
            },
        ],
        "moc_theo_nguon": {
            "open_meteo": [moc_moi],
            "openweather": [moc_moi],
            "visual_crossing": [moc_moi],
        },
        "cac_loi_thu_thap": [],
    }

    kq = giam_sat_du_lieu.lambda_handler(dau_ra_chuan_hoa, None)
    assert kq["trang_thai"] == "thanh_cong_toan_phan"
    assert kq["so_canh_bao"] == 0
    assert kq["chi_tiet"] == []
    stub_cw.assert_no_pending_responses()

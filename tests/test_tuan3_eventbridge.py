"""Kiểm thử cấu hình Amazon EventBridge Rule, Target, RetryPolicy, DLQ và tương thích đầu vào (Phiên 4)."""

from pathlib import Path
from unittest.mock import MagicMock

import yaml

from src.lambda_handlers import lambda_thu_thap


class _CfnLoader(yaml.SafeLoader):
    pass


for _tag in ("!Ref", "!GetAtt", "!Sub", "!Not", "!Equals"):
    _CfnLoader.add_constructor(_tag, lambda loader, node: loader.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else loader.construct_sequence(node))


def _doc_cfn_tuan3() -> dict:
    noi_dung = Path("infrastructure/cloudformation/weathercloud-tuan3.yaml").read_text(encoding="utf-8")
    return yaml.load(noi_dung, Loader=_CfnLoader)


def test_w3_eb_01_schedule_expression_60_phut():
    """W3-EB-01: Schedule expression đúng 60 phút."""
    cfn = _doc_cfn_tuan3()
    rule = cfn["Resources"]["EventBridgeThuThap60Phut"]["Properties"]
    assert rule["Name"] == "weathercloud-lich-thu-thap-60p"
    assert rule["ScheduleExpression"] == "rate(60 minutes)"


def test_w3_eb_02_target_tham_chieu_state_machine():
    """W3-EB-02: Target tham chiếu đúng State Machine weathercloud-pipeline."""
    cfn = _doc_cfn_tuan3()
    targets = cfn["Resources"]["EventBridgeThuThap60Phut"]["Properties"]["Targets"]
    assert len(targets) == 1
    assert targets[0]["Id"] == "WeatherCloudStepFunctionsTarget"
    assert targets[0]["Arn"] == "WeatherCloudStateMachine"
    assert targets[0]["RoleArn"] == "LabRoleArn"


def test_w3_eb_03_trang_thai_mac_dinh_disabled():
    """W3-EB-03: Trạng thái mặc định của EventBridge Rule là DISABLED."""
    cfn = _doc_cfn_tuan3()
    rule = cfn["Resources"]["EventBridgeThuThap60Phut"]["Properties"]
    assert rule["State"] == "DISABLED"


def test_w3_eb_04_input_eventbridge_tuong_thich_lambda(monkeypatch):
    """W3-EB-04: Sự kiện Scheduled Event của EventBridge tương thích với lambda_thu_thap."""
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
    monkeypatch.setattr(lambda_thu_thap.open_meteo, "lay_thoi_tiet_hien_tai", lambda *a: {"hourly": {}})
    monkeypatch.setattr(lambda_thu_thap.open_meteo, "lay_khong_khi_hien_tai", lambda *a: {"hourly": {}})
    monkeypatch.setattr(lambda_thu_thap.openweather, "lay_khong_khi_hien_tai", lambda *a: {"list": []})
    monkeypatch.setattr(lambda_thu_thap.visual_crossing, "lay_thoi_tiet_hien_tai", lambda *a: {"days": []})

    su_kien_eb = {
        "version": "0",
        "id": "eb-test-event-id",
        "detail-type": "Scheduled Event",
        "source": "aws.events",
        "time": "2026-12-19T07:00:00Z",
        "region": "us-east-1",
        "resources": ["arn:aws:events:us-east-1:123456789012:rule/weathercloud-lich-thu-thap-60p"],
        "detail": {},
    }
    kq = lambda_thu_thap.lambda_handler(su_kien_eb, None)
    assert kq["s3_bucket"] == "weathercloud-test"
    assert len(kq["cac_tep_raw"]) == 4
    assert kq["cac_loi"] == []


def test_w3_eb_05_retry_policy_va_dlq_hop_le():
    """W3-EB-05: RetryPolicy và DeadLetterConfig + QueuePolicy giới hạn đúng Rule ARN."""
    cfn = _doc_cfn_tuan3()
    target = cfn["Resources"]["EventBridgeThuThap60Phut"]["Properties"]["Targets"][0]
    assert target["RetryPolicy"]["MaximumEventAgeInSeconds"] == 3600
    assert target["RetryPolicy"]["MaximumRetryAttempts"] == 2
    assert target["DeadLetterConfig"]["Arn"] == "WeatherCloudEventBridgeDLQ.Arn"

    dlq = cfn["Resources"]["WeatherCloudEventBridgeDLQ"]["Properties"]
    assert dlq["QueueName"] == "weathercloud-eventbridge-dlq"
    assert dlq["MessageRetentionPeriod"] == 1209600

    stmt = cfn["Resources"]["WeatherCloudEventBridgeDLQPolicy"]["Properties"]["PolicyDocument"]["Statement"][0]
    assert stmt["Principal"]["Service"] == "events.amazonaws.com"
    assert stmt["Action"] == "sqs:SendMessage"
    assert stmt["Condition"]["ArnEquals"]["aws:SourceArn"] == "EventBridgeThuThap60Phut.Arn"


def test_w3_eb_06_resource_tags_day_du():
    """W3-EB-06: Các tài nguyên mới hỗ trợ tagging đều có đủ 4 tag chuẩn Week-03."""
    cfn = _doc_cfn_tuan3()
    tags = {t["Key"]: t["Value"] for t in cfn["Resources"]["WeatherCloudEventBridgeDLQ"]["Properties"]["Tags"]}
    assert tags == {
        "Project": "WeatherCloud-Analytics",
        "Owner": "student",
        "Environment": "Learner-Lab",
        "Week": "Week-03",
    }


def test_w3_eb_07_khong_tao_lai_tai_nguyen_tuan_1_2():
    """W3-EB-07: Template Tuần 3 không tạo lại S3, Secrets Manager, Glue, Athena hay IAM Role."""
    cfn = _doc_cfn_tuan3()
    loai_tai_nguyen = {res["Type"] for res in cfn["Resources"].values()}
    for cam in (
        "AWS::S3::Bucket",
        "AWS::SecretsManager::Secret",
        "AWS::Glue::Database",
        "AWS::Glue::Job",
        "AWS::Athena::WorkGroup",
        "AWS::IAM::Role",
    ):
        assert cam not in loai_tai_nguyen

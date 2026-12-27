"""Kiểm thử cấu trúc CloudFormation và Pipeline Health Dashboard Tuần 4."""

import json
from pathlib import Path
from typing import Any

import yaml


class _CfnTag:
    def __init__(self, loader: yaml.SafeLoader, tag_suffix: str, node: yaml.Node) -> None:
        self.tag = tag_suffix
        self.value = loader.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else loader.construct_sequence(node)


def _doc_cfn_tuan4() -> dict[str, Any]:
    class CfnLoader(yaml.SafeLoader):
        pass

    CfnLoader.add_multi_constructor("!", lambda loader, suffix, node: _CfnTag(loader, suffix, node))
    noi_dung = Path("infrastructure/cloudformation/weathercloud-tuan4.yaml").read_text(encoding="utf-8")
    return yaml.load(noi_dung, Loader=CfnLoader)


def _giai_dashboard_body(cfn: dict[str, Any]) -> dict[str, Any]:
    raw_body = cfn["Resources"]["WeatherCloudPipelineDashboard"]["Properties"]["DashboardBody"].value
    params = {k: v["Default"] for k, v in cfn["Parameters"].items() if "Default" in v}
    params["AWS::Region"] = "us-east-1"
    params["AWS::AccountId"] = "123456789012"
    for k, v in params.items():
        raw_body = raw_body.replace(f"${{{k}}}", str(v))
    return json.loads(raw_body)


def test_w4_dash_01_chi_tao_dashboard_khong_tao_lai_tai_nguyen_cu():
    """W4-DASH-01: Template Tuần 4 chỉ tạo AWS::CloudWatch::Dashboard, không tạo lại tài nguyên Tuần 1-3."""
    cfn = _doc_cfn_tuan4()
    resources = cfn["Resources"]
    assert len(resources) == 1
    dash = resources["WeatherCloudPipelineDashboard"]
    assert dash["Type"] == "AWS::CloudWatch::Dashboard"
    assert cfn["Parameters"]["DashboardName"]["Default"] == "WeatherCloud-Pipeline-Dashboard"


def test_w4_dash_02_dashboard_body_hop_le_va_du_12_widgets():
    """W4-DASH-02: DashboardBody parse JSON hợp lệ, có đủ 12 widgets (text, metric, alarm)."""
    cfn = _doc_cfn_tuan4()
    body = _giai_dashboard_body(cfn)
    widgets = body["widgets"]
    assert len(widgets) == 12
    assert widgets[0]["type"] == "text"
    assert widgets[-1]["type"] == "alarm"
    assert sum(1 for w in widgets if w["type"] == "metric") == 10


def test_w4_dash_03_cac_metric_namespace_va_dimensions_chinh_xac():
    """W4-DASH-03: Kiểm tra đủ metrics thuộc AWS/States, AWS/Events, AWS/Lambda, WeatherCloud/Pipeline, AWS/SQS."""
    cfn = _doc_cfn_tuan4()
    body = _giai_dashboard_body(cfn)
    cac_metric: list[tuple[str, str]] = []
    for w in body["widgets"]:
        if w["type"] != "metric":
            continue
        assert w["properties"]["region"] == "us-east-1"
        assert w["properties"]["setPeriodToTimeRange"] is False
        ns_hien_tai = ""
        metric_hien_tai = ""
        for item in w["properties"]["metrics"]:
            if not item or item[0] == "...":
                continue
            ns = ns_hien_tai if item[0] == "." else item[0]
            name = metric_hien_tai if item[1] == "." else item[1]
            ns_hien_tai = ns
            metric_hien_tai = name
            cac_metric.append((ns, name))

    tap_metric = set(cac_metric)
    for m in ("ExecutionsStarted", "ExecutionsSucceeded", "ExecutionsFailed", "ExecutionsTimedOut", "ExecutionTime"):
        assert ("AWS/States", m) in tap_metric
    for m in ("TriggeredRules", "Invocations", "FailedInvocations"):
        assert ("AWS/Events", m) in tap_metric
    for m in ("Invocations", "Errors", "Duration"):
        assert ("AWS/Lambda", m) in tap_metric
    for m in (
        "ThanhCongToanPhan",
        "ThanhCongMotPhan",
        "SoNguonThanhCong",
        "SoNguonLoi",
        "SoBanGhiHopLe",
        "SoBanGhiQuarantine",
        "TyLeDuLieuHopLe",
        "SoNguonDuLieuCu",
    ):
        assert ("WeatherCloud/Pipeline", m) in tap_metric
    assert ("AWS/SQS", "ApproximateNumberOfMessagesVisible") in tap_metric
    assert ("AWS/SQS", "ApproximateAgeOfOldestMessage") in tap_metric


def test_w4_dash_04_tich_hop_du_5_alarms_tuan_3():
    """W4-DASH-04: Alarm widget tích hợp đủ 5 CloudWatch Alarms đã tạo ở Tuần 3."""
    cfn = _doc_cfn_tuan4()
    body = _giai_dashboard_body(cfn)
    alarm_widget = [w for w in body["widgets"] if w["type"] == "alarm"][0]
    alarms = alarm_widget["properties"]["alarms"]
    assert len(alarms) == 5
    ten_alarms = {a.split(":alarm:")[1] for a in alarms}
    assert ten_alarms == {
        "weathercloud-dlq-co-loi",
        "weathercloud-pipeline-that-bai",
        "weathercloud-lambda-thu-thap-loi",
        "weathercloud-du-lieu-cu-stale",
        "weathercloud-ty-le-hop-le-thap",
    }

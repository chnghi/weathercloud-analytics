"""Kiểm thử Phiên 8B: EventBridge Delivery DLQ (tĩnh/mock), Idempotency replay và CLI scripts."""

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import yaml
from botocore.exceptions import ClientError

from scripts import dong_goi_lambda, thu_thap_hien_tai
from src.lambda_handlers import lambda_chuan_hoa
from src.storage import luu_tru


# ==============================================================================
# 1. EVENTBRIDGE DELIVERY DLQ VS PIPELINE SQS DLQ (KIỂM TRA TĨNH CFN)
# ==============================================================================


class _CfnTagLoader(yaml.SafeLoader):
    pass


def _cfn_tag_constructor(loader: yaml.SafeLoader, tag_suffix: str, node: yaml.Node):
    if isinstance(node, yaml.ScalarNode):
        return {f"!{tag_suffix}": loader.construct_scalar(node)}
    if isinstance(node, yaml.SequenceNode):
        return {f"!{tag_suffix}": loader.construct_sequence(node)}
    return {f"!{tag_suffix}": loader.construct_mapping(node)}


_CfnTagLoader.add_multi_constructor("!", _cfn_tag_constructor)


def test_eventbridge_delivery_dlq_va_tach_biet_hai_dlq() -> None:
    cfn_path = Path("infrastructure/cloudformation/weathercloud-tuan3.yaml")
    tpl = yaml.load(cfn_path.read_text(encoding="utf-8"), Loader=_CfnTagLoader)
    res = tpl["Resources"]

    # Hai SQS DLQ riêng biệt
    assert "WeatherCloudDLQ" in res
    assert "WeatherCloudEventBridgeDLQ" in res
    assert res["WeatherCloudDLQ"]["Properties"]["QueueName"] != res["WeatherCloudEventBridgeDLQ"]["Properties"]["QueueName"]

    # EventBridge Rule cấu hình Target, RetryPolicy và DeadLetterConfig
    eb_rule = res["EventBridgeThuThap60Phut"]["Properties"]
    assert eb_rule["ScheduleExpression"] == "rate(60 minutes)"
    assert eb_rule["State"] == "DISABLED"
    target = eb_rule["Targets"][0]
    assert "!Ref" in target["Arn"]
    assert target["RetryPolicy"]["MaximumRetryAttempts"] >= 1
    assert target["RetryPolicy"]["MaximumEventAgeInSeconds"] >= 60
    assert target["DeadLetterConfig"]["Arn"] == {"!GetAtt": "WeatherCloudEventBridgeDLQ.Arn"}

    # WeatherCloudEventBridgeDLQPolicy cho phép events.amazonaws.com gửi vào DLQ
    dlq_policy = res["WeatherCloudEventBridgeDLQPolicy"]["Properties"]["PolicyDocument"]["Statement"][0]
    assert dlq_policy["Principal"]["Service"] == "events.amazonaws.com"
    assert dlq_policy["Action"] == "sqs:SendMessage"


# ==============================================================================
# 2. IDEMPOTENCY REPLAY (LOCAL / MOCK)
# ==============================================================================


def test_idempotency_replay_nhieu_lan_va_chong_trung(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raw_payload = {
        "current": {
            "time": "2026-12-27T10:00",
            "temperature_2m": 30.5,
            "relative_humidity_2m": 72.0,
            "precipitation": 0.0,
            "wind_speed_10m": 11.0,
        }
    }
    mock_s3 = MagicMock()
    uploaded: dict[str, bytes] = {}

    def gia_get_object(Bucket: str, Key: str) -> dict:
        body = MagicMock()
        body.read.return_value = json.dumps(raw_payload).encode("utf-8")
        return {"Body": body}

    def gia_put_object(Bucket: str, Key: str, Body: bytes, **kwargs) -> None:
        uploaded[Key] = Body

    mock_s3.get_object.side_effect = gia_get_object
    mock_s3.put_object.side_effect = gia_put_object
    monkeypatch.setattr(lambda_chuan_hoa.boto3, "client", lambda *args, **kwargs: mock_s3)

    event = {
        "s3_bucket": "weathercloud-test",
        "cac_tep_raw": [
            {"nguon": "open_meteo", "loai_du_lieu": "thoi_tiet", "s3_key": "raw/om_1.json"},
            {"nguon": "open_meteo", "loai_du_lieu": "thoi_tiet", "s3_key": "raw/om_2.json"},
        ],
    }

    # Replay 3 lần liên tiếp cùng input
    ket_qua_cac_lan = [lambda_chuan_hoa.lambda_handler(event, None) for _ in range(3)]
    for kq in ket_qua_cac_lan:
        assert kq["thong_ke_dq"]["tong_so"] == 2
        assert kq["thong_ke_dq"]["hop_le"] == 1
        assert kq["thong_ke_dq"]["trung_lap"] == 1

    # Cùng 1 S3 Object Key, nội dung không bị nhân đôi
    assert len(uploaded) == 1
    expected_key = "processed/thoi_tiet/nguon=open_meteo/nam=2026/thang=12/ngay=27/thoi_tiet_20261227_10.jsonl"
    assert expected_key in uploaded
    lines = uploaded[expected_key].decode("utf-8").strip().splitlines()
    assert len(lines) == 1

    # Kiểm tra replay JSONL cục bộ giữ nguyên 1 bản ghi
    ban_ghi = json.loads(lines[0])
    luu_tru.luu_jsonl_idempotent_cuc_bo([ban_ghi], tmp_path)
    luu_tru.luu_jsonl_idempotent_cuc_bo([ban_ghi], tmp_path)
    local_file = tmp_path / "processed/thoi_tiet/nguon=open_meteo/nam=2026/thang=12/ngay=27/thoi_tiet_20261227.jsonl"
    assert len(local_file.read_text(encoding="utf-8").strip().splitlines()) == 1

    # Kiểm tra S3 PutObject lỗi truyền exception rõ ràng
    mock_s3.put_object.side_effect = ClientError({"Error": {"Code": "InternalError", "Message": "S3 Err"}}, "PutObject")
    with pytest.raises(ClientError):
        lambda_chuan_hoa.lambda_handler(event, None)


# ==============================================================================
# 3. NÂNG CAO COVERAGE SCRIPTS (THU_THAP_HIEN_TAI, DONG_GOI_LAMBDA)
# ==============================================================================


def test_thu_thap_hien_tai_main_va_xu_ly_loi_api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENWEATHER_API_KEY", "fake-ow")
    monkeypatch.setenv("VISUAL_CROSSING_API_KEY", "fake-vc")

    monkeypatch.setattr(
        thu_thap_hien_tai.open_meteo,
        "lay_thoi_tiet_hien_tai",
        lambda *a: {
            "current": {
                "time": "2026-12-27T10:00",
                "temperature_2m": 30.0,
                "relative_humidity_2m": 70.0,
                "precipitation": 0.0,
                "wind_speed_10m": 10.0,
            }
        },
    )
    monkeypatch.setattr(
        thu_thap_hien_tai.open_meteo,
        "lay_khong_khi_hien_tai",
        lambda *a: {"current": {"time": "2026-12-27T10:00", "european_aqi": 40, "us_aqi": 50, "pm2_5": 10.0, "pm10": 18.0}},
    )
    monkeypatch.setattr(
        thu_thap_hien_tai.openweather,
        "lay_khong_khi_hien_tai",
        lambda *a: (_ for _ in ()).throw(RuntimeError("Simulated API error")),
    )
    monkeypatch.setattr(
        thu_thap_hien_tai.visual_crossing,
        "lay_thoi_tiet_hien_tai",
        lambda *a: {"currentConditions": {"datetimeEpoch": 1798365600, "temp": 31.0, "humidity": 65.0, "precip": 0.0, "windspeed": 12.0}},
    )

    assert thu_thap_hien_tai.main() == 0
    snap = json.loads((tmp_path / "dashboard/data/latest.json").read_text(encoding="utf-8"))
    assert len(snap["thoi_tiet"]) == 2
    assert len(snap["chat_luong_khong_khi"]) == 1


def test_dong_goi_lambda_main_mock_pip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def gia_cai_dat(thu_muc_dich: Path) -> None:
        for pkg in ("requests", "jsonschema", "dotenv", "rpds"):
            (thu_muc_dich / pkg).mkdir(parents=True, exist_ok=True)
            (thu_muc_dich / pkg / "__init__.py").write_text("", encoding="utf-8")
        (thu_muc_dich / "rpds" / "rpds.cpython-311-x86_64-linux-gnu.so").write_bytes(b"ELF")

    monkeypatch.setattr(dong_goi_lambda, "cai_dat_thu_vien_linux", gia_cai_dat)
    out_zip = tmp_path / "lambda.zip"
    monkeypatch.setattr(sys, "argv", ["dong_goi_lambda.py", "--xuat", str(out_zip)])
    assert dong_goi_lambda.main() == 0
    assert out_zip.exists()


def test_idempotency_noi_dung_moi_ghi_de_sach_va_giu_ban_ghi_khac(tmp_path: Path) -> None:
    bg_1 = {
        "id_ban_ghi": "open_meteo_thoi_tiet_2026-12-27T10:00:00Z",
        "nguon": "open_meteo",
        "loai_du_lieu": "thoi_tiet",
        "thoi_gian_utc": "2026-12-27T10:00:00Z",
        "nhiet_do_c": 30.0,
    }
    bg_1_cap_nhat = {**bg_1, "nhiet_do_c": 31.5}
    bg_2 = {
        "id_ban_ghi": "open_meteo_thoi_tiet_2026-12-27T11:00:00Z",
        "nguon": "open_meteo",
        "loai_du_lieu": "thoi_tiet",
        "thoi_gian_utc": "2026-12-27T11:00:00Z",
        "nhiet_do_c": 29.0,
    }
    luu_tru.luu_jsonl_idempotent_cuc_bo([bg_1, bg_2], tmp_path)
    luu_tru.luu_jsonl_idempotent_cuc_bo([bg_1_cap_nhat], tmp_path)

    tep = tmp_path / "processed/thoi_tiet/nguon=open_meteo/nam=2026/thang=12/ngay=27/thoi_tiet_20261227.jsonl"
    rows = [json.loads(line) for line in tep.read_text(encoding="utf-8").strip().splitlines()]
    assert len(rows) == 2
    assert rows[0]["nhiet_do_c"] == 31.5
    assert rows[1]["nhiet_do_c"] == 29.0


def test_thu_thap_lich_su_helpers_va_loi_api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import date, datetime, timezone
    from scripts import thu_thap_lich_su
    from src.cau_hinh import tai_cau_hinh
    from src.ingestion.base_adapter import LoiAPI

    d1, d2 = date(2026, 12, 26), date(2026, 12, 27)
    ts1 = int(datetime(2026, 12, 26, 0, 0, tzinfo=timezone.utc).timestamp())
    ts2 = int(datetime(2026, 12, 27, 23, 0, tzinfo=timezone.utc).timestamp())

    assert thu_thap_lich_su._kiem_tra_raw_phu_hop({"hourly": {"time": ["2026-12-26T00:00", "2026-12-27T23:00"]}}, "open_meteo", d1, d2) is True
    assert thu_thap_lich_su._kiem_tra_raw_phu_hop({"list": [{"dt": ts1}, {"dt": ts2}]}, "openweather", d1, d2) is True
    assert thu_thap_lich_su._kiem_tra_raw_phu_hop({"days": [{"hours": [{"datetimeEpoch": ts1}, {"datetimeEpoch": ts2}]}]}, "visual_crossing", d1, d2) is True
    assert thu_thap_lich_su._kiem_tra_raw_phu_hop({}, "open_meteo", d1, d2) is False
    assert thu_thap_lich_su._tim_raw_moi_nhat(tmp_path, "open_meteo", "thoi_tiet") is None

    ch = tai_cau_hinh(dung_aws_secrets=False)
    monkeypatch.setattr(
        thu_thap_lich_su.open_meteo,
        "lay_thoi_tiet_lich_su",
        lambda *a, **kw: {
            "hourly": {
                "time": ["2026-12-26T00:00", "2026-12-27T23:00"],
                "temperature_2m": [30.0, 29.0],
                "relative_humidity_2m": [70.0, 75.0],
                "precipitation": [0.0, 0.0],
                "wind_speed_10m": [10.0, 8.0],
            }
        },
    )
    monkeypatch.setattr(
        thu_thap_lich_su.open_meteo,
        "lay_khong_khi_lich_su",
        lambda *a, **kw: (_ for _ in ()).throw(LoiAPI("Mock OM Air Err")),
    )
    kq = thu_thap_lich_su.chay_backfill(
        ch,
        ["open_meteo"],
        d1,
        d2,
        thu_muc_du_lieu=tmp_path,
        bo_qua_da_xong=False,
    )
    assert kq["nguon"]["open_meteo_thoi_tiet"]["trang_thai"] == "thanh_cong"
    assert kq["nguon"]["open_meteo_khong_khi"]["trang_thai"] == "that_bai"

"""Kiểm thử script xuất dữ liệu AWS S3 và cấu trúc Weather & Air Quality Dashboard Tuần 4."""

import json
from io import BytesIO
from pathlib import Path

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber

from scripts import xuat_dashboard_tu_aws as xuat


def _body(text: str) -> BytesIO:
    return BytesIO(text.encode("utf-8"))


def test_w4_wd_01_xuat_du_lieu_s3_dung_schema_va_metadata(tmp_path):
    """W4-WD-01: Đọc phân trang S3, chuẩn hóa UTC, lọc trường, giữ null, khử trùng và tạo metadata."""
    s3 = boto3.client("s3", region_name="us-east-1")
    stub = Stubber(s3)

    # Page 1 & Page 2 cho processed/thoi_tiet/ (kiểm tra phân trang + trùng lặp + JSON lỗi + thiếu trường)
    stub.add_response(
        "list_objects_v2",
        {
            "IsTruncated": True,
            "NextContinuationToken": "tok1",
            "Contents": [{"Key": "processed/thoi_tiet/a.jsonl", "Size": 100}],
        },
        {"Bucket": "b", "Prefix": "processed/thoi_tiet/"},
    )
    stub.add_response(
        "get_object",
        {
            "Body": _body(
                json.dumps(
                    {
                        "id_ban_ghi": "om_tt_1",
                        "nguon": "open_meteo",
                        "loai_du_lieu": "thoi_tiet",
                        "dia_diem": "TP. Hồ Chí Minh",
                        "thoi_gian_utc": "2026-12-27T05:00:00+00:00",
                        "nhiet_do_c": 31.5,
                        "do_am_phan_tram": 65.0,
                        "luong_mua_mm": None,
                        "toc_do_gio_kmh": 12.0,
                        "raw_secret_field": "khong_duoc_xuat",
                    }
                )
                + "\n{json_loi}\n"
                + json.dumps({"nguon": "open_meteo"})
            )
        },
        {"Bucket": "b", "Key": "processed/thoi_tiet/a.jsonl"},
    )
    stub.add_response(
        "list_objects_v2",
        {
            "IsTruncated": False,
            "Contents": [{"Key": "processed/thoi_tiet/b.jsonl", "Size": 100}],
        },
        {"Bucket": "b", "Prefix": "processed/thoi_tiet/", "ContinuationToken": "tok1"},
    )
    stub.add_response(
        "get_object",
        {
            "Body": _body(
                json.dumps(
                    {
                        "id_ban_ghi": "om_tt_1",
                        "nguon": "open_meteo",
                        "loai_du_lieu": "thoi_tiet",
                        "thoi_gian_utc": "2026-12-27T05:00:00Z",
                        "nhiet_do_c": 32.0,
                        "do_am_phan_tram": 64.0,
                        "luong_mua_mm": None,
                        "toc_do_gio_kmh": 13.0,
                    }
                )
            )
        },
        {"Bucket": "b", "Key": "processed/thoi_tiet/b.jsonl"},
    )

    # Không khí: 2 thang AQI khác nhau
    stub.add_response(
        "list_objects_v2",
        {"IsTruncated": False, "Contents": [{"Key": "processed/chat_luong_khong_khi/c.jsonl", "Size": 100}]},
        {"Bucket": "b", "Prefix": "processed/chat_luong_khong_khi/"},
    )
    stub.add_response(
        "get_object",
        {
            "Body": _body(
                json.dumps(
                    {
                        "id_ban_ghi": "ow_kk_1",
                        "nguon": "openweather",
                        "loai_du_lieu": "chat_luong_khong_khi",
                        "thoi_gian_utc": "2026-12-27T05:52:31Z",
                        "aqi": 5.0,
                        "tieu_chuan_aqi": "openweather_1_5",
                        "thang_aqi": "1-5",
                        "pm2_5": 75.47,
                        "pm10": 79.26,
                        "don_vi_do": "ug/m3",
                    }
                )
                + "\n"
                + json.dumps(
                    {
                        "id_ban_ghi": "om_kk_1",
                        "nguon": "open_meteo",
                        "loai_du_lieu": "chat_luong_khong_khi",
                        "thoi_gian_utc": "2026-12-27T05:00:00Z",
                        "aqi": 71.0,
                        "tieu_chuan_aqi": "european_aqi",
                        "thang_aqi": "0-500",
                        "pm2_5": 15.3,
                        "pm10": 16.0,
                        "don_vi_do": "ug/m3",
                    }
                )
            )
        },
        {"Bucket": "b", "Key": "processed/chat_luong_khong_khi/c.jsonl"},
    )

    # Quarantine
    stub.add_response(
        "list_objects_v2",
        {"IsTruncated": False, "Contents": []},
        {"Bucket": "b", "Prefix": "quarantine/"},
    )
    stub.activate()

    tep_xuat = tmp_path / "latest.json"
    kq = xuat.xuat_tu_s3_ra_dashboard(s3, bucket="b", region="us-east-1", duong_dan_xuat=tep_xuat)

    assert len(kq["thoi_tiet"]) == 1
    assert kq["thoi_tiet"][0]["luong_mua_mm"] is None
    assert "raw_secret_field" not in kq["thoi_tiet"][0]
    assert kq["thoi_tiet"][0]["thoi_gian_utc"] == "2026-12-27T05:00:00Z"
    assert len(kq["chat_luong_khong_khi"]) == 2
    assert {x["tieu_chuan_aqi"] for x in kq["chat_luong_khong_khi"]} == {"openweather_1_5", "european_aqi"}
    assert kq["metadata"]["so_object_da_doc"] == 3
    assert kq["metadata"]["so_ban_ghi_bo_qua"] == 2
    assert kq["metadata"]["thoi_diem_quan_sat_som_nhat_utc"] == "2026-12-27T05:00:00Z"
    assert kq["metadata"]["thoi_diem_quan_sat_gan_nhat_utc"] == "2026-12-27T05:52:31Z"
    assert tep_xuat.exists()
    stub.assert_no_pending_responses()


def test_w4_wd_02_tap_du_lieu_rong_va_loi_aws(tmp_path):
    """W4-WD-02: Xử lý tập dữ liệu rỗng và lỗi AccessDenied từ S3."""
    s3 = boto3.client("s3", region_name="us-east-1")
    stub = Stubber(s3)
    for prefix in ("processed/thoi_tiet/", "processed/chat_luong_khong_khi/", "quarantine/"):
        stub.add_response("list_objects_v2", {"IsTruncated": False, "Contents": []}, {"Bucket": "b", "Prefix": prefix})
    stub.activate()

    kq = xuat.xuat_tu_s3_ra_dashboard(s3, bucket="b", duong_dan_xuat=tmp_path / "empty.json")
    assert kq["thoi_tiet"] == []
    assert kq["chat_luong_khong_khi"] == []
    assert kq["metadata"]["thoi_diem_quan_sat_gan_nhat_utc"] is None
    stub.assert_no_pending_responses()

    s3_err = boto3.client("s3", region_name="us-east-1")
    stub_err = Stubber(s3_err)
    stub_err.add_client_error("list_objects_v2", service_error_code="AccessDenied", service_message="Access Denied")
    stub_err.activate()
    with pytest.raises(ClientError):
        xuat.xuat_tu_s3_ra_dashboard(s3_err, bucket="b", duong_dan_xuat=tmp_path / "err.json")
    stub_err.assert_no_pending_responses()


def test_w4_wd_04_sap_xep_timestamp_timezone_va_quarantine(tmp_path):
    """W4-WD-04: Chuẩn hóa +07:00 sang UTC, sắp xếp tăng dần theo thời gian và đếm quarantine."""
    s3 = boto3.client("s3", region_name="us-east-1")
    stub = Stubber(s3)
    stub.add_response(
        "list_objects_v2",
        {"IsTruncated": False, "Contents": [{"Key": "processed/thoi_tiet/t.jsonl", "Size": 100}]},
        {"Bucket": "b", "Prefix": "processed/thoi_tiet/"},
    )
    stub.add_response(
        "get_object",
        {
            "Body": _body(
                json.dumps({"id_ban_ghi": "t2", "nguon": "visual_crossing", "thoi_gian_utc": "2026-12-27T14:00:00+07:00", "nhiet_do_c": 32.0})
                + "\n"
                + json.dumps({"id_ban_ghi": "t1", "nguon": "open_meteo", "thoi_gian_utc": "2026-12-27T06:00:00Z", "nhiet_do_c": 30.0})
            )
        },
        {"Bucket": "b", "Key": "processed/thoi_tiet/t.jsonl"},
    )
    stub.add_response(
        "list_objects_v2",
        {"IsTruncated": False, "Contents": []},
        {"Bucket": "b", "Prefix": "processed/chat_luong_khong_khi/"},
    )
    stub.add_response(
        "list_objects_v2",
        {"IsTruncated": False, "Contents": [{"Key": "quarantine/thoi_tiet/nguon=open_meteo/q.jsonl", "Size": 50}]},
        {"Bucket": "b", "Prefix": "quarantine/"},
    )
    stub.add_response(
        "get_object",
        {
            "Body": _body(
                json.dumps({"id_ban_ghi": "q1", "nguon": "open_meteo", "loai_du_lieu": "thoi_tiet"})
                + "\n"
                + json.dumps({"id_ban_ghi": "q2", "nguon": "open_meteo", "loai_du_lieu": "thoi_tiet"})
                + "\n"
            )
        },
        {"Bucket": "b", "Key": "quarantine/thoi_tiet/nguon=open_meteo/q.jsonl"},
    )
    stub.activate()

    kq = xuat.xuat_tu_s3_ra_dashboard(s3, bucket="b", duong_dan_xuat=tmp_path / "sorted.json")
    assert [x["id_ban_ghi"] for x in kq["thoi_tiet"]] == ["t1", "t2"]
    assert kq["thoi_tiet"][1]["thoi_gian_utc"] == "2026-12-27T07:00:00Z"
    assert kq["metadata"]["cac_nguon_api"] == ["open_meteo", "visual_crossing"]
    assert kq["thong_ke_quarantine"]["open_meteo_thoi_tiet"] == 2
    stub.assert_no_pending_responses()


def test_w4_wd_03_giao_dien_khong_chua_credentials_va_phan_biet_thang_aqi():
    """W4-WD-03: Kiểm tra HTML/JS không lộ credentials và phân biệt thang đo AQI."""
    html = Path("dashboard/index.html").read_text(encoding="utf-8")
    js = Path("dashboard/js/app.js").read_text(encoding="utf-8")
    assert "Weather &amp; Air Quality Dashboard" in html
    assert "Asia/Ho_Chi_Minh" in html
    assert "yAxisID" in js
    assert "European AQI" in js and "OpenWeather" in js
    for nhay_cam in ("AKIA", "ASIA", "aws_secret_access_key", "aws_session_token", "OPENWEATHER_API_KEY"):
        assert nhay_cam not in js
        assert nhay_cam not in html

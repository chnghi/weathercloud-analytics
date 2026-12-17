"""Kiểm thử bổ sung Giai đoạn J: xử lý lỗi API, trường hợp biên DQ, Backfill 30 ngày và ranh giới UTC/UTC+7."""

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
import requests

from scripts.thu_thap_lich_su import chay_backfill, main as backfill_main
from src.cau_hinh import CauHinhHeThong
from src.ingestion.base_adapter import LoiAPI, goi_get_json
from src.transformation.chuan_hoa import (
    chuan_hoa_open_meteo_thoi_tiet,
    chuan_hoa_openweather_khong_khi,
    chuan_hoa_thoi_gian_utc,
    chuan_hoa_visual_crossing_thoi_tiet,
)
from src.validation.kiem_tra_chat_luong import kiem_tra_lo_du_lieu


def _resp(status: int, json_val=None, json_err: Exception | None = None) -> MagicMock:
    r = MagicMock()
    r.status_code = status
    if json_err is not None:
        r.json.side_effect = json_err
    else:
        r.json.return_value = json_val if json_val is not None else {}
    r.raise_for_status.return_value = None
    return r


def _cau_hinh_mau() -> CauHinhHeThong:
    return CauHinhHeThong(
        ten_du_an="WeatherCloud-Analytics",
        aws_region="us-east-1",
        dia_diem="Ho Chi Minh City",
        vi_do=10.8231,
        kinh_do=106.6297,
        mui_gio_hien_thi="Asia/Ho_Chi_Minh",
        tan_suat_phut=60,
        so_ngay_lich_su=30,
        s3_bucket="test",
        ten_secret_aws="weathercloud/api-keys",
        glue_database="weathercloud_db",
        athena_workgroup="weathercloud-workgroup",
        openweather_api_key="key-ow",
        visual_crossing_api_key="key-vc",
    )


@pytest.mark.parametrize("ma_http", [401, 403])
def test_http_401_403_khong_retry(ma_http: int):
    with patch("src.ingestion.base_adapter.requests.get", return_value=_resp(ma_http)) as m_get:
        with pytest.raises(LoiAPI):
            goi_get_json("https://api.example.com", so_lan_thu_lai=3)
        assert m_get.call_count == 1


@pytest.mark.parametrize("ma_http", [429, 500, 503])
def test_http_429_500_503_retry_du_so_lan(ma_http: int):
    with patch("src.ingestion.base_adapter.requests.get", return_value=_resp(ma_http)) as m_get, \
         patch("src.ingestion.base_adapter.time.sleep"):
        with pytest.raises(LoiAPI):
            goi_get_json("https://api.example.com", so_lan_thu_lai=3, thoi_gian_cho_goc=0.01)
        assert m_get.call_count == 3


def test_mat_ket_noi_va_timeout_retry():
    with patch("src.ingestion.base_adapter.requests.get", side_effect=[requests.ConnectionError(), requests.Timeout(), _resp(200, {"ok": 1})]) as m_get, \
         patch("src.ingestion.base_adapter.time.sleep"):
        kq = goi_get_json("https://api.example.com", so_lan_thu_lai=3, thoi_gian_cho_goc=0.01)
        assert kq == {"ok": 1}
        assert m_get.call_count == 3


def test_json_sai_cau_truc_va_du_lieu_rong():
    with patch("src.ingestion.base_adapter.requests.get", return_value=_resp(200, json_err=ValueError("Invalid JSON"))):
        with pytest.raises(ValueError):
            goi_get_json("https://api.example.com", so_lan_thu_lai=1)

    assert chuan_hoa_open_meteo_thoi_tiet({}, "HCM", 10.8, 106.6, che_do="lich_su") == []
    assert chuan_hoa_openweather_khong_khi({"list": []}, "HCM", 10.8, 106.6, che_do="lich_su") == []
    assert chuan_hoa_visual_crossing_thoi_tiet({"days": []}, "HCM", 10.8, 106.6, che_do="lich_su") == []


def test_dq_thieu_truong_sai_kieu_ngoai_khoang_va_lo_hon_hop():
    tg_hop_le = "2026-12-05T12:00:00Z"
    bg_hop_le = {
        "id_ban_ghi": "open_meteo_thoi_tiet_20261205T120000Z",
        "nguon": "open_meteo",
        "loai_du_lieu": "thoi_tiet",
        "dia_diem": "Ho Chi Minh City",
        "vi_do": 10.8231,
        "kinh_do": 106.6297,
        "thoi_gian_utc": tg_hop_le,
        "thoi_gian_thu_thap_utc": tg_hop_le,
        "nhiet_do_c": 28.0,
        "do_am_phan_tram": 75.0,
        "luong_mua_mm": 0.0,
        "toc_do_gio_kmh": 10.0,
        "don_vi_do": {"nhiet_do": "C", "do_am": "%", "luong_mua": "mm", "toc_do_gio": "km/h"},
        "che_do_thu_thap": "lich_su",
    }
    bg_thieu_truong = {"nguon": "open_meteo", "loai_du_lieu": "thoi_tiet"}
    bg_sai_kieu = dict(bg_hop_le, nhiet_do_c="28.0")  # str thay vì number
    bg_ngoai_khoang = dict(bg_hop_le, thoi_gian_utc="2026-12-09T00:00:00Z", id_ban_ghi="ngoai_khoang")

    kq = kiem_tra_lo_du_lieu(
        [bg_hop_le, bg_thieu_truong, bg_sai_kieu, bg_ngoai_khoang],
        ngay_bat_dau_utc=date(2026, 11, 9),
        ngay_ket_thuc_utc=date(2026, 12, 8),
    )
    assert kq["thong_ke"]["hop_le"] == 1
    assert kq["thong_ke"]["quarantine"] == 3
    ds_ly_do = [q["ly_do_loi"] for q in kq["quarantine"]]
    assert ds_ly_do.count("LOI_SCHEMA") == 2
    assert "LOI_NGOAI_KHOANG_THOI_GIAN" in ds_ly_do


def test_ranh_gioi_mui_gio_utc_va_utc_cong_7():
    # 00:00:00 giờ Việt Nam (UTC+7) ngày 09/12 phải là 17:00:00Z ngày 08/12 UTC
    assert chuan_hoa_thoi_gian_utc("2026-12-09T00:00:00+07:00") == "2026-12-08T17:00:00Z"
    assert chuan_hoa_thoi_gian_utc("2026-11-09T00:00:00+07:00") == "2026-11-08T17:00:00Z"


def test_backfill_dung_30_ngay_va_chay_lai_khong_trung(tmp_path: Path):
    with patch("scripts.thu_thap_lich_su.tai_cau_hinh", return_value=_cau_hinh_mau()), \
         patch("scripts.thu_thap_lich_su.chay_backfill") as m_backfill:
        m_backfill.return_value = {"ok": True}
        backfill_main(["--so-ngay", "30", "--nguon", "open_meteo"])
        args_goi = m_backfill.call_args.kwargs
        ngay_bd = args_goi["ngay_bat_dau"]
        ngay_kt = args_goi["ngay_ket_thuc"]
        assert (ngay_kt - ngay_bd).days + 1 == 30
        assert ngay_kt == datetime.now(timezone.utc).date() - timedelta(days=1)

    # Kiểm thử chạy lại không tạo trùng khi bo_qua_da_xong=False (ép chạy lại)
    hom_qua = datetime.now(timezone.utc).date() - timedelta(days=1)
    dl_gia = {
        "latitude": 10.82,
        "longitude": 106.63,
        "hourly": {
            "time": [f"{hom_qua.isoformat()}T00:00"],
            "temperature_2m": [27.0],
            "relative_humidity_2m": [80],
            "precipitation": [0.0],
            "wind_speed_10m": [8.0],
        },
    }
    with patch("scripts.thu_thap_lich_su.open_meteo.lay_thoi_tiet_lich_su", return_value=dl_gia), \
         patch("scripts.thu_thap_lich_su.open_meteo.lay_khong_khi_lich_su", side_effect=LoiAPI("Lỗi giả lập")):
        chay_backfill(_cau_hinh_mau(), ["open_meteo"], hom_qua, hom_qua, thu_muc_du_lieu=tmp_path, bo_qua_da_xong=False)
        chay_backfill(_cau_hinh_mau(), ["open_meteo"], hom_qua, hom_qua, thu_muc_du_lieu=tmp_path, bo_qua_da_xong=False)

    tep_jsonl = list((tmp_path / "processed" / "thoi_tiet").rglob("*.jsonl"))
    assert len(tep_jsonl) == 1
    assert len(tep_jsonl[0].read_text(encoding="utf-8").strip().splitlines()) == 1

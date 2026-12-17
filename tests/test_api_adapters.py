"""Unit Test cho các API adapters và cơ chế retry/xử lý lỗi (sử dụng dữ liệu giả lập)."""

from unittest.mock import MagicMock, patch
import pytest
import requests

from src.ingestion import open_meteo, openweather, visual_crossing
from src.ingestion.base_adapter import LoiAPI, LoiThieuAPIKey, goi_get_json


def _tao_response(status_code: int, json_data: dict) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data
    resp.raise_for_status.return_value = None
    return resp


def test_open_meteo_thoi_tiet_thanh_cong():
    # Dữ liệu giả lập dùng cho Unit Test
    du_lieu_gia = {"latitude": 10.82, "longitude": 106.63, "current": {"time": "2026-12-10T00:00", "temperature_2m": 27.5}}
    with patch("src.ingestion.base_adapter.requests.get", return_value=_tao_response(200, du_lieu_gia)):
        kq = open_meteo.lay_thoi_tiet_hien_tai(10.8231, 106.6297)
        assert kq["current"]["temperature_2m"] == 27.5


def test_openweather_thieu_api_key():
    with pytest.raises(LoiThieuAPIKey):
        openweather.lay_khong_khi_hien_tai(10.8231, 106.6297, "")


def test_visual_crossing_thieu_api_key():
    with pytest.raises(LoiThieuAPIKey):
        visual_crossing.lay_thoi_tiet_hien_tai(10.8231, 106.6297, "")


def test_retry_khi_gap_429_roi_thanh_cong():
    # Dữ liệu giả lập dùng cho Unit Test
    du_lieu_gia = {"ok": True}
    ds_phan_hoi = [_tao_response(429, {}), _tao_response(200, du_lieu_gia)]
    with patch("src.ingestion.base_adapter.requests.get", side_effect=ds_phan_hoi), \
         patch("src.ingestion.base_adapter.time.sleep"):
        kq = goi_get_json("https://example.com/api", so_lan_thu_lai=3, thoi_gian_cho_goc=0.1)
        assert kq["ok"] is True


def test_khong_retry_khi_loi_xac_thuc_401():
    with patch("src.ingestion.base_adapter.requests.get", return_value=_tao_response(401, {})) as mock_get:
        with pytest.raises(LoiAPI):
            goi_get_json("https://example.com/api", so_lan_thu_lai=3)
        assert mock_get.call_count == 1


def test_that_bai_sau_khi_het_so_lan_retry():
    with patch("src.ingestion.base_adapter.requests.get", side_effect=requests.Timeout("Timeout")), \
         patch("src.ingestion.base_adapter.time.sleep"):
        with pytest.raises(LoiAPI):
            goi_get_json("https://example.com/api", so_lan_thu_lai=2, thoi_gian_cho_goc=0.01)

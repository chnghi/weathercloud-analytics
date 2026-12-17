"""Adapter thu thập dữ liệu chất lượng không khí từ OpenWeather Air Pollution API."""

from datetime import datetime, timedelta, timezone
from typing import Any
from src.ingestion.base_adapter import LoiThieuAPIKey, goi_get_json

URL_HIEN_TAI = "https://api.openweathermap.org/data/2.5/air_pollution"
URL_LICH_SU = "https://api.openweathermap.org/data/2.5/air_pollution/history"


def lay_khong_khi_hien_tai(vi_do: float, kinh_do: float, api_key: str) -> dict[str, Any]:
    """Lấy dữ liệu chất lượng không khí hiện tại (thang AQI 1-5, nồng độ ug/m3)."""
    if not api_key:
        raise LoiThieuAPIKey("Thiếu OPENWEATHER_API_KEY để gọi OpenWeather API.")

    tham_so = {
        "lat": vi_do,
        "lon": kinh_do,
        "appid": api_key,
    }
    return goi_get_json(URL_HIEN_TAI, tham_so=tham_so)


def lay_khong_khi_lich_su(
    vi_do: float,
    kinh_do: float,
    api_key: str,
    bat_dau_unix: int | None = None,
    ket_thuc_unix: int | None = None,
    so_ngay: int = 30,
) -> dict[str, Any]:
    """Lấy dữ liệu chất lượng không khí lịch sử theo Unix UTC timestamp."""
    if not api_key:
        raise LoiThieuAPIKey("Thiếu OPENWEATHER_API_KEY để gọi OpenWeather API.")

    if bat_dau_unix is None or ket_thuc_unix is None:
        hien_tai = datetime.now(timezone.utc)
        ket_thuc_unix = int(hien_tai.timestamp())
        bat_dau_unix = int((hien_tai - timedelta(days=so_ngay)).timestamp())

    tham_so = {
        "lat": vi_do,
        "lon": kinh_do,
        "start": bat_dau_unix,
        "end": ket_thuc_unix,
        "appid": api_key,
    }
    return goi_get_json(URL_LICH_SU, tham_so=tham_so)

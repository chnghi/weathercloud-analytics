"""Adapter thu thập dữ liệu thời tiết và chất lượng không khí từ Open-Meteo."""

from datetime import datetime, timedelta, timezone
from typing import Any
from src.ingestion.base_adapter import goi_get_json

URL_THOI_TIET = "https://api.open-meteo.com/v1/forecast"
URL_KHONG_KHI = "https://air-quality-api.open-meteo.com/v1/air-quality"


def lay_thoi_tiet_hien_tai(vi_do: float, kinh_do: float) -> dict[str, Any]:
    """Lấy dữ liệu thời tiết hiện tại theo tọa độ (đơn vị chuẩn metric, UTC)."""
    tham_so = {
        "latitude": vi_do,
        "longitude": kinh_do,
        "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
        "timezone": "UTC",
    }
    return goi_get_json(URL_THOI_TIET, tham_so=tham_so)


def lay_thoi_tiet_lich_su(
    vi_do: float,
    kinh_do: float,
    ngay_bat_dau: str | None = None,
    ngay_ket_thuc: str | None = None,
    so_ngay: int = 30,
) -> dict[str, Any]:
    """Lấy dữ liệu thời tiết theo giờ trong khoảng ngày cấu hình (UTC)."""
    if not ngay_bat_dau or not ngay_ket_thuc:
        hom_nay = datetime.now(timezone.utc).date()
        ngay_ket_thuc = hom_nay.isoformat()
        ngay_bat_dau = (hom_nay - timedelta(days=so_ngay)).isoformat()

    tham_so = {
        "latitude": vi_do,
        "longitude": kinh_do,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "start_date": ngay_bat_dau,
        "end_date": ngay_ket_thuc,
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
        "timezone": "UTC",
    }
    return goi_get_json(URL_THOI_TIET, tham_so=tham_so)


def lay_khong_khi_hien_tai(vi_do: float, kinh_do: float) -> dict[str, Any]:
    """Lấy dữ liệu chất lượng không khí hiện tại từ Open-Meteo Air Quality API."""
    tham_so = {
        "latitude": vi_do,
        "longitude": kinh_do,
        "current": "european_aqi,us_aqi,pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone",
        "timezone": "UTC",
    }
    return goi_get_json(URL_KHONG_KHI, tham_so=tham_so)


def lay_khong_khi_lich_su(
    vi_do: float,
    kinh_do: float,
    ngay_bat_dau: str | None = None,
    ngay_ket_thuc: str | None = None,
    so_ngay: int = 30,
) -> dict[str, Any]:
    """Lấy dữ liệu chất lượng không khí theo giờ trong khoảng ngày cấu hình (UTC)."""
    if not ngay_bat_dau or not ngay_ket_thuc:
        hom_nay = datetime.now(timezone.utc).date()
        ngay_ket_thuc = hom_nay.isoformat()
        ngay_bat_dau = (hom_nay - timedelta(days=so_ngay)).isoformat()

    tham_so = {
        "latitude": vi_do,
        "longitude": kinh_do,
        "hourly": "european_aqi,us_aqi,pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone",
        "start_date": ngay_bat_dau,
        "end_date": ngay_ket_thuc,
        "timezone": "UTC",
    }
    return goi_get_json(URL_KHONG_KHI, tham_so=tham_so)

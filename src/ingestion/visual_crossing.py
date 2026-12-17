"""Adapter thu thập dữ liệu thời tiết từ Visual Crossing Timeline Weather API."""

from datetime import datetime, timedelta, timezone
from typing import Any
from src.ingestion.base_adapter import LoiThieuAPIKey, goi_get_json

URL_TIMELINE = "https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline"


def lay_thoi_tiet_hien_tai(vi_do: float, kinh_do: float, api_key: str) -> dict[str, Any]:
    """Lấy dữ liệu thời tiết hiện tại theo tọa độ (unitGroup=metric)."""
    if not api_key:
        raise LoiThieuAPIKey("Thiếu VISUAL_CROSSING_API_KEY để gọi Visual Crossing API.")

    url = f"{URL_TIMELINE}/{vi_do},{kinh_do}/today"
    tham_so = {
        "unitGroup": "metric",
        "include": "current",
        "elements": "datetime,datetimeEpoch,temp,humidity,precip,windspeed",
        "contentType": "json",
        "key": api_key,
    }
    return goi_get_json(url, tham_so=tham_so)


def lay_thoi_tiet_lich_su(
    vi_do: float,
    kinh_do: float,
    api_key: str,
    ngay_bat_dau: str | None = None,
    ngay_ket_thuc: str | None = None,
    so_ngay: int = 30,
) -> dict[str, Any]:
    """Lấy dữ liệu thời tiết lịch sử theo giờ từ Visual Crossing (lưu ý giới hạn 1000 bản ghi/ngày)."""
    if not api_key:
        raise LoiThieuAPIKey("Thiếu VISUAL_CROSSING_API_KEY để gọi Visual Crossing API.")

    if not ngay_bat_dau or not ngay_ket_thuc:
        hom_nay = datetime.now(timezone.utc).date()
        ngay_ket_thuc = hom_nay.isoformat()
        ngay_bat_dau = (hom_nay - timedelta(days=so_ngay)).isoformat()

    url = f"{URL_TIMELINE}/{vi_do},{kinh_do}/{ngay_bat_dau}/{ngay_ket_thuc}"
    tham_so = {
        "unitGroup": "metric",
        "include": "hours",
        "elements": "datetime,datetimeEpoch,temp,humidity,precip,windspeed",
        "contentType": "json",
        "key": api_key,
    }
    return goi_get_json(url, tham_so=tham_so)

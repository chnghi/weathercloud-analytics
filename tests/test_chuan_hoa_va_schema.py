"""Unit Test cho chuẩn hóa dữ liệu và JSON Schema (sử dụng dữ liệu giả lập)."""

from src.transformation.chuan_hoa import (
    chuan_hoa_open_meteo_khong_khi,
    chuan_hoa_open_meteo_thoi_tiet,
    chuan_hoa_openweather_khong_khi,
    chuan_hoa_visual_crossing_thoi_tiet,
)
from src.validation.kiem_tra_chat_luong import kiem_tra_schema


def test_chuan_hoa_open_meteo_giu_nguyen_null():
    # Dữ liệu giả lập dùng cho Unit Test: precipitation là None không được biến thành 0
    dl_gia = {
        "latitude": 10.8231,
        "longitude": 106.6297,
        "current": {
            "time": "2026-12-10T00:00",
            "temperature_2m": 28.0,
            "relative_humidity_2m": 75,
            "precipitation": None,
            "wind_speed_10m": 10.5,
        },
    }
    kq = chuan_hoa_open_meteo_thoi_tiet(dl_gia, "Ho Chi Minh City", 10.8231, 106.6297)
    assert len(kq) == 1
    bg = kq[0]
    assert bg["thoi_gian_utc"] == "2026-12-10T00:00:00Z"
    assert bg["luong_mua_mm"] is None
    assert kiem_tra_schema(bg) == []


def test_chuan_hoa_openweather_khong_khi_va_thang_aqi():
    # Dữ liệu giả lập dùng cho Unit Test
    dl_gia = {
        "coord": {"lon": 106.6297, "lat": 10.8231},
        "list": [
            {
                "dt": 1796860800,
                "main": {"aqi": 2},
                "components": {"pm2_5": 18.2, "pm10": 25.4, "co": 410.0, "no2": 12.1, "so2": 3.0, "o3": 35.0},
            }
        ],
    }
    kq = chuan_hoa_openweather_khong_khi(dl_gia, "Ho Chi Minh City", 10.8231, 106.6297)
    assert len(kq) == 1
    bg = kq[0]
    assert bg["tieu_chuan_aqi"] == "openweather_1_5"
    assert bg["thang_aqi"] == "1-5"
    assert bg["don_vi_do"] == "ug/m3"
    assert kiem_tra_schema(bg) == []


def test_chuan_hoa_open_meteo_khong_khi_lich_su():
    # Dữ liệu giả lập dùng cho Unit Test
    dl_gia = {
        "latitude": 10.82,
        "longitude": 106.63,
        "hourly": {
            "time": ["2026-12-09T00:00", "2026-12-09T01:00"],
            "european_aqi": [35, 42],
            "pm2_5": [15.0, 19.5],
            "pm10": [22.0, 28.0],
            "carbon_monoxide": [300.0, 320.0],
            "nitrogen_dioxide": [10.0, 11.0],
            "sulphur_dioxide": [2.0, 2.5],
            "ozone": [40.0, 42.0],
        },
    }
    kq = chuan_hoa_open_meteo_khong_khi(dl_gia, "Ho Chi Minh City", 10.8231, 106.6297, che_do="lich_su")
    assert len(kq) == 2
    assert kq[0]["tieu_chuan_aqi"] == "european_aqi"
    assert kiem_tra_schema(kq[0]) == []


def test_chuan_hoa_visual_crossing_hien_tai():
    # Dữ liệu giả lập dùng cho Unit Test
    dl_gia = {
        "latitude": 10.8231,
        "longitude": 106.6297,
        "currentConditions": {
            "datetimeEpoch": 1796860800,
            "temp": 29.1,
            "humidity": 70.0,
            "precip": 0.0,
            "windspeed": 12.0,
        },
    }
    kq = chuan_hoa_visual_crossing_thoi_tiet(dl_gia, "Ho Chi Minh City", 10.8231, 106.6297)
    assert len(kq) == 1
    assert kq[0]["nguon"] == "visual_crossing"
    assert kiem_tra_schema(kq[0]) == []

"""Chuẩn hóa dữ liệu thời tiết và chất lượng không khí về định dạng thống nhất (UTC)."""

from datetime import datetime, timezone
from typing import Any, Optional


def chuan_hoa_thoi_gian_utc(gia_tri: Any) -> str:
    """Chuyển đổi chuỗi ISO hoặc Unix timestamp sang chuỗi ISO 8601 UTC."""
    if isinstance(gia_tri, (int, float)):
        dt = datetime.fromtimestamp(float(gia_tri), tz=timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    if isinstance(gia_tri, str):
        chuoi = gia_tri.strip()
        if chuoi.endswith("Z"):
            chuoi = chuoi[:-1] + "+00:00"
        dt = datetime.fromisoformat(chuoi)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    raise ValueError(f"Không thể chuẩn hóa thời gian từ giá trị: {gia_tri!r}")


def _thoi_gian_hien_tai_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _lay_so(gia_tri: Any) -> Optional[float]:
    """Chuyển sang float nếu có giá trị, giữ nguyên None nếu thiếu (không thay bằng 0)."""
    if gia_tri is None:
        return None
    return float(gia_tri)


def _tao_id_ban_ghi(nguon: str, loai_ngan: str, thoi_gian_utc: str) -> str:
    moc = thoi_gian_utc.replace("-", "").replace(":", "")
    return f"{nguon}_{loai_ngan}_{moc}"


def _tao_ban_ghi_thoi_tiet(
    nguon: str,
    dia_diem: str,
    vi_do: float,
    kinh_do: float,
    thoi_gian_utc: str,
    thoi_gian_thu_thap_utc: str,
    nhiet_do_c: Optional[float],
    do_am_phan_tram: Optional[float],
    luong_mua_mm: Optional[float],
    toc_do_gio_kmh: Optional[float],
    che_do_thu_thap: str,
) -> dict[str, Any]:
    return {
        "id_ban_ghi": _tao_id_ban_ghi(nguon, "thoi_tiet", thoi_gian_utc),
        "nguon": nguon,
        "loai_du_lieu": "thoi_tiet",
        "dia_diem": dia_diem,
        "vi_do": float(vi_do),
        "kinh_do": float(kinh_do),
        "thoi_gian_utc": thoi_gian_utc,
        "thoi_gian_thu_thap_utc": thoi_gian_thu_thap_utc,
        "nhiet_do_c": _lay_so(nhiet_do_c),
        "do_am_phan_tram": _lay_so(do_am_phan_tram),
        "luong_mua_mm": _lay_so(luong_mua_mm),
        "toc_do_gio_kmh": _lay_so(toc_do_gio_kmh),
        "don_vi_do": {
            "nhiet_do": "C",
            "do_am": "%",
            "luong_mua": "mm",
            "toc_do_gio": "km/h",
        },
        "che_do_thu_thap": che_do_thu_thap,
    }


def _tao_ban_ghi_khong_khi(
    nguon: str,
    dia_diem: str,
    vi_do: float,
    kinh_do: float,
    thoi_gian_utc: str,
    thoi_gian_thu_thap_utc: str,
    aqi: Optional[float],
    tieu_chuan_aqi: str,
    thang_aqi: str,
    pm2_5: Optional[float],
    pm10: Optional[float],
    co: Optional[float],
    no2: Optional[float],
    so2: Optional[float],
    o3: Optional[float],
    che_do_thu_thap: str,
) -> dict[str, Any]:
    return {
        "id_ban_ghi": _tao_id_ban_ghi(nguon, "khong_khi", thoi_gian_utc),
        "nguon": nguon,
        "loai_du_lieu": "chat_luong_khong_khi",
        "dia_diem": dia_diem,
        "vi_do": float(vi_do),
        "kinh_do": float(kinh_do),
        "thoi_gian_utc": thoi_gian_utc,
        "thoi_gian_thu_thap_utc": thoi_gian_thu_thap_utc,
        "aqi": _lay_so(aqi),
        "tieu_chuan_aqi": tieu_chuan_aqi,
        "thang_aqi": thang_aqi,
        "pm2_5": _lay_so(pm2_5),
        "pm10": _lay_so(pm10),
        "co": _lay_so(co),
        "no2": _lay_so(no2),
        "so2": _lay_so(so2),
        "o3": _lay_so(o3),
        "don_vi_do": "ug/m3",
        "che_do_thu_thap": che_do_thu_thap,
    }


def chuan_hoa_open_meteo_thoi_tiet(
    dl_goc: dict[str, Any],
    dia_diem: str,
    vi_do: float,
    kinh_do: float,
    che_do: str = "hien_tai",
) -> list[dict[str, Any]]:
    """Chuẩn hóa dữ liệu thời tiết từ Open-Meteo (current hoặc hourly)."""
    thu_thap_utc = _thoi_gian_hien_tai_utc()
    ket_qua: list[dict[str, Any]] = []

    if che_do == "hien_tai" and "current" in dl_goc:
        cur = dl_goc["current"]
        tg = chuan_hoa_thoi_gian_utc(cur["time"])
        ket_qua.append(
            _tao_ban_ghi_thoi_tiet(
                nguon="open_meteo",
                dia_diem=dia_diem,
                vi_do=dl_goc.get("latitude", vi_do),
                kinh_do=dl_goc.get("longitude", kinh_do),
                thoi_gian_utc=tg,
                thoi_gian_thu_thap_utc=thu_thap_utc,
                nhiet_do_c=cur.get("temperature_2m"),
                do_am_phan_tram=cur.get("relative_humidity_2m"),
                luong_mua_mm=cur.get("precipitation"),
                toc_do_gio_kmh=cur.get("wind_speed_10m"),
                che_do_thu_thap="hien_tai",
            )
        )
    elif "hourly" in dl_goc:
        hourly = dl_goc["hourly"]
        ds_tg = hourly.get("time", [])
        ds_nhiet = hourly.get("temperature_2m", [])
        ds_am = hourly.get("relative_humidity_2m", [])
        ds_mua = hourly.get("precipitation", [])
        ds_gio = hourly.get("wind_speed_10m", [])
        for i, tg_raw in enumerate(ds_tg):
            tg = chuan_hoa_thoi_gian_utc(tg_raw)
            ket_qua.append(
                _tao_ban_ghi_thoi_tiet(
                    nguon="open_meteo",
                    dia_diem=dia_diem,
                    vi_do=dl_goc.get("latitude", vi_do),
                    kinh_do=dl_goc.get("longitude", kinh_do),
                    thoi_gian_utc=tg,
                    thoi_gian_thu_thap_utc=thu_thap_utc,
                    nhiet_do_c=ds_nhiet[i] if i < len(ds_nhiet) else None,
                    do_am_phan_tram=ds_am[i] if i < len(ds_am) else None,
                    luong_mua_mm=ds_mua[i] if i < len(ds_mua) else None,
                    toc_do_gio_kmh=ds_gio[i] if i < len(ds_gio) else None,
                    che_do_thu_thap=che_do,
                )
            )
    return ket_qua


def chuan_hoa_open_meteo_khong_khi(
    dl_goc: dict[str, Any],
    dia_diem: str,
    vi_do: float,
    kinh_do: float,
    che_do: str = "hien_tai",
) -> list[dict[str, Any]]:
    """Chuẩn hóa dữ liệu chất lượng không khí từ Open-Meteo (thang european_aqi)."""
    thu_thap_utc = _thoi_gian_hien_tai_utc()
    ket_qua: list[dict[str, Any]] = []

    if che_do == "hien_tai" and "current" in dl_goc:
        cur = dl_goc["current"]
        tg = chuan_hoa_thoi_gian_utc(cur["time"])
        ket_qua.append(
            _tao_ban_ghi_khong_khi(
                nguon="open_meteo",
                dia_diem=dia_diem,
                vi_do=dl_goc.get("latitude", vi_do),
                kinh_do=dl_goc.get("longitude", kinh_do),
                thoi_gian_utc=tg,
                thoi_gian_thu_thap_utc=thu_thap_utc,
                aqi=cur.get("european_aqi"),
                tieu_chuan_aqi="european_aqi",
                thang_aqi="0-500",
                pm2_5=cur.get("pm2_5"),
                pm10=cur.get("pm10"),
                co=cur.get("carbon_monoxide"),
                no2=cur.get("nitrogen_dioxide"),
                so2=cur.get("sulphur_dioxide"),
                o3=cur.get("ozone"),
                che_do_thu_thap="hien_tai",
            )
        )
    elif "hourly" in dl_goc:
        hourly = dl_goc["hourly"]
        ds_tg = hourly.get("time", [])
        ds_aqi = hourly.get("european_aqi", [])
        ds_pm25 = hourly.get("pm2_5", [])
        ds_pm10 = hourly.get("pm10", [])
        ds_co = hourly.get("carbon_monoxide", [])
        ds_no2 = hourly.get("nitrogen_dioxide", [])
        ds_so2 = hourly.get("sulphur_dioxide", [])
        ds_o3 = hourly.get("ozone", [])
        for i, tg_raw in enumerate(ds_tg):
            tg = chuan_hoa_thoi_gian_utc(tg_raw)
            ket_qua.append(
                _tao_ban_ghi_khong_khi(
                    nguon="open_meteo",
                    dia_diem=dia_diem,
                    vi_do=dl_goc.get("latitude", vi_do),
                    kinh_do=dl_goc.get("longitude", kinh_do),
                    thoi_gian_utc=tg,
                    thoi_gian_thu_thap_utc=thu_thap_utc,
                    aqi=ds_aqi[i] if i < len(ds_aqi) else None,
                    tieu_chuan_aqi="european_aqi",
                    thang_aqi="0-500",
                    pm2_5=ds_pm25[i] if i < len(ds_pm25) else None,
                    pm10=ds_pm10[i] if i < len(ds_pm10) else None,
                    co=ds_co[i] if i < len(ds_co) else None,
                    no2=ds_no2[i] if i < len(ds_no2) else None,
                    so2=ds_so2[i] if i < len(ds_so2) else None,
                    o3=ds_o3[i] if i < len(ds_o3) else None,
                    che_do_thu_thap=che_do,
                )
            )
    return ket_qua


def chuan_hoa_openweather_khong_khi(
    dl_goc: dict[str, Any],
    dia_diem: str,
    vi_do: float,
    kinh_do: float,
    che_do: str = "hien_tai",
) -> list[dict[str, Any]]:
    """Chuẩn hóa dữ liệu chất lượng không khí từ OpenWeather (thang AQI 1-5)."""
    thu_thap_utc = _thoi_gian_hien_tai_utc()
    coord = dl_goc.get("coord", {})
    lat = coord.get("lat", vi_do)
    lon = coord.get("lon", kinh_do)
    ket_qua: list[dict[str, Any]] = []

    for muc in dl_goc.get("list", []):
        tg = chuan_hoa_thoi_gian_utc(muc["dt"])
        main = muc.get("main", {})
        comp = muc.get("components", {})
        ket_qua.append(
            _tao_ban_ghi_khong_khi(
                nguon="openweather",
                dia_diem=dia_diem,
                vi_do=lat,
                kinh_do=lon,
                thoi_gian_utc=tg,
                thoi_gian_thu_thap_utc=thu_thap_utc,
                aqi=main.get("aqi"),
                tieu_chuan_aqi="openweather_1_5",
                thang_aqi="1-5",
                pm2_5=comp.get("pm2_5"),
                pm10=comp.get("pm10"),
                co=comp.get("co"),
                no2=comp.get("no2"),
                so2=comp.get("so2"),
                o3=comp.get("o3"),
                che_do_thu_thap=che_do,
            )
        )
    return ket_qua


def chuan_hoa_visual_crossing_thoi_tiet(
    dl_goc: dict[str, Any],
    dia_diem: str,
    vi_do: float,
    kinh_do: float,
    che_do: str = "hien_tai",
) -> list[dict[str, Any]]:
    """Chuẩn hóa dữ liệu thời tiết từ Visual Crossing Timeline API."""
    thu_thap_utc = _thoi_gian_hien_tai_utc()
    lat = dl_goc.get("latitude", vi_do)
    lon = dl_goc.get("longitude", kinh_do)
    ket_qua: list[dict[str, Any]] = []

    if che_do == "hien_tai" and "currentConditions" in dl_goc:
        cur = dl_goc["currentConditions"]
        tg = chuan_hoa_thoi_gian_utc(cur["datetimeEpoch"])
        ket_qua.append(
            _tao_ban_ghi_thoi_tiet(
                nguon="visual_crossing",
                dia_diem=dia_diem,
                vi_do=lat,
                kinh_do=lon,
                thoi_gian_utc=tg,
                thoi_gian_thu_thap_utc=thu_thap_utc,
                nhiet_do_c=cur.get("temp"),
                do_am_phan_tram=cur.get("humidity"),
                luong_mua_mm=cur.get("precip"),
                toc_do_gio_kmh=cur.get("windspeed"),
                che_do_thu_thap="hien_tai",
            )
        )
    else:
        for ngay in dl_goc.get("days", []):
            for gio in ngay.get("hours", []):
                tg = chuan_hoa_thoi_gian_utc(gio["datetimeEpoch"])
                ket_qua.append(
                    _tao_ban_ghi_thoi_tiet(
                        nguon="visual_crossing",
                        dia_diem=dia_diem,
                        vi_do=lat,
                        kinh_do=lon,
                        thoi_gian_utc=tg,
                        thoi_gian_thu_thap_utc=thu_thap_utc,
                        nhiet_do_c=gio.get("temp"),
                        do_am_phan_tram=gio.get("humidity"),
                        luong_mua_mm=gio.get("precip"),
                        toc_do_gio_kmh=gio.get("windspeed"),
                        che_do_thu_thap=che_do,
                    )
                )
    return ket_qua

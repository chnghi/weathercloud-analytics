"""Kiểm tra chất lượng dữ liệu: Schema, Missing, Range, Duplicate, Timestamp, Batch và Quarantine."""

from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional
from jsonschema import Draft202012Validator, ValidationError

SCHEMA_THOI_TIET: dict[str, Any] = {
    "type": "object",
    "required": [
        "id_ban_ghi",
        "nguon",
        "loai_du_lieu",
        "dia_diem",
        "vi_do",
        "kinh_do",
        "thoi_gian_utc",
        "thoi_gian_thu_thap_utc",
        "nhiet_do_c",
        "do_am_phan_tram",
        "luong_mua_mm",
        "toc_do_gio_kmh",
        "don_vi_do",
        "che_do_thu_thap",
    ],
    "properties": {
        "id_ban_ghi": {"type": "string", "minLength": 1},
        "nguon": {"type": "string", "enum": ["open_meteo", "visual_crossing"]},
        "loai_du_lieu": {"type": "string", "const": "thoi_tiet"},
        "dia_diem": {"type": "string", "minLength": 1},
        "vi_do": {"type": "number"},
        "kinh_do": {"type": "number"},
        "thoi_gian_utc": {"type": "string", "minLength": 20},
        "thoi_gian_thu_thap_utc": {"type": "string", "minLength": 20},
        "nhiet_do_c": {"type": ["number", "null"]},
        "do_am_phan_tram": {"type": ["number", "null"]},
        "luong_mua_mm": {"type": ["number", "null"]},
        "toc_do_gio_kmh": {"type": ["number", "null"]},
        "don_vi_do": {"type": "object"},
        "che_do_thu_thap": {"type": "string", "enum": ["hien_tai", "lich_su"]},
    },
}

SCHEMA_KHONG_KHI: dict[str, Any] = {
    "type": "object",
    "required": [
        "id_ban_ghi",
        "nguon",
        "loai_du_lieu",
        "dia_diem",
        "vi_do",
        "kinh_do",
        "thoi_gian_utc",
        "thoi_gian_thu_thap_utc",
        "aqi",
        "tieu_chuan_aqi",
        "thang_aqi",
        "pm2_5",
        "pm10",
        "co",
        "no2",
        "so2",
        "o3",
        "don_vi_do",
        "che_do_thu_thap",
    ],
    "properties": {
        "id_ban_ghi": {"type": "string", "minLength": 1},
        "nguon": {"type": "string", "enum": ["open_meteo", "openweather"]},
        "loai_du_lieu": {"type": "string", "const": "chat_luong_khong_khi"},
        "dia_diem": {"type": "string", "minLength": 1},
        "vi_do": {"type": "number"},
        "kinh_do": {"type": "number"},
        "thoi_gian_utc": {"type": "string", "minLength": 20},
        "thoi_gian_thu_thap_utc": {"type": "string", "minLength": 20},
        "aqi": {"type": ["number", "null"]},
        "tieu_chuan_aqi": {"type": "string", "enum": ["openweather_1_5", "european_aqi", "us_aqi"]},
        "thang_aqi": {"type": "string", "minLength": 1},
        "pm2_5": {"type": ["number", "null"]},
        "pm10": {"type": ["number", "null"]},
        "co": {"type": ["number", "null"]},
        "no2": {"type": ["number", "null"]},
        "so2": {"type": ["number", "null"]},
        "o3": {"type": ["number", "null"]},
        "don_vi_do": {"type": "string", "const": "ug/m3"},
        "che_do_thu_thap": {"type": "string", "enum": ["hien_tai", "lich_su"]},
    },
}

NGUONG_THOI_TIET = {
    "nhiet_do_c": (-10.0, 55.0),
    "do_am_phan_tram": (0.0, 100.0),
    "luong_mua_mm": (0.0, 500.0),
    "toc_do_gio_kmh": (0.0, 250.0),
}

NGUONG_KHONG_KHI = {
    "pm2_5": (0.0, 2000.0),
    "pm10": (0.0, 2000.0),
    "co": (0.0, 100000.0),
    "no2": (0.0, 5000.0),
    "so2": (0.0, 5000.0),
    "o3": (0.0, 5000.0),
}


_VALIDATOR_THOI_TIET = Draft202012Validator(SCHEMA_THOI_TIET)
_VALIDATOR_KHONG_KHI = Draft202012Validator(SCHEMA_KHONG_KHI)


def kiem_tra_schema(ban_ghi: dict[str, Any]) -> list[str]:
    """Kiểm tra bản ghi theo JSON Schema tương ứng (dùng validator biên dịch sẵn)."""
    loai = ban_ghi.get("loai_du_lieu")
    if loai == "thoi_tiet":
        validator = _VALIDATOR_THOI_TIET
    elif loai == "chat_luong_khong_khi":
        validator = _VALIDATOR_KHONG_KHI
    else:
        return [f"Loại dữ liệu không hợp lệ: {loai!r}"]

    try:
        validator.validate(ban_ghi)
        return []
    except ValidationError as err:
        return [f"Lỗi schema: {err.message}"]


def kiem_tra_thieu_du_lieu(ban_ghi: dict[str, Any]) -> list[str]:
    """Phát hiện trường hợp tất cả các chỉ số đo đều bị thiếu (null)."""
    loai = ban_ghi.get("loai_du_lieu")
    if loai == "thoi_tiet":
        cac_truong = ["nhiet_do_c", "do_am_phan_tram", "luong_mua_mm", "toc_do_gio_kmh"]
    elif loai == "chat_luong_khong_khi":
        cac_truong = ["aqi", "pm2_5", "pm10", "co", "no2", "so2", "o3"]
    else:
        return ["Không xác định được danh sách trường đo để kiểm tra thiếu dữ liệu."]

    if all(ban_ghi.get(t) is None for t in cac_truong):
        return ["Tất cả các chỉ số đo đều là null."]
    return []


def kiem_tra_nguong(ban_ghi: dict[str, Any]) -> list[str]:
    """Kiểm tra giá trị các chỉ số nằm trong ngưỡng vật lý hợp lệ."""
    loi: list[str] = []
    loai = ban_ghi.get("loai_du_lieu")

    if loai == "thoi_tiet":
        bang_nguong = NGUONG_THOI_TIET
    elif loai == "chat_luong_khong_khi":
        bang_nguong = dict(NGUONG_KHONG_KHI)
        tieu_chuan = ban_ghi.get("tieu_chuan_aqi")
        if tieu_chuan == "openweather_1_5":
            bang_nguong["aqi"] = (1.0, 5.0)
        else:
            bang_nguong["aqi"] = (0.0, 500.0)
    else:
        return ["Loại dữ liệu không hợp lệ khi kiểm tra ngưỡng."]

    for truong, (thap, cao) in bang_nguong.items():
        gia_tri = ban_ghi.get(truong)
        if gia_tri is not None and (gia_tri < thap or gia_tri > cao):
            loi.append(f"Giá trị {truong} ({gia_tri}) nằm ngoài khoảng [{thap}, {cao}].")
    return loi


def kiem_tra_thoi_gian(
    ban_ghi: dict[str, Any],
    so_ngay_toi_da: int = 45,
    cho_phep_tuong_lai_phut: int = 15,
    ngay_bat_dau_utc: Optional[date] = None,
    ngay_ket_thuc_utc: Optional[date] = None,
) -> tuple[str, list[str]]:
    """Kiểm tra định dạng UTC, mốc thời gian và phạm vi ngày yêu cầu."""
    chuoi_tg = ban_ghi.get("thoi_gian_utc")
    if not isinstance(chuoi_tg, str) or not chuoi_tg.endswith("Z"):
        return "LOI_THOI_GIAN", [f"Thời gian không đúng chuẩn UTC ISO 8601 (thiếu 'Z'): {chuoi_tg!r}"]

    try:
        dt = datetime.fromisoformat(chuoi_tg.replace("Z", "+00:00"))
    except ValueError:
        return "LOI_THOI_GIAN", [f"Thời gian không thể phân tích: {chuoi_tg!r}"]

    hien_tai = datetime.now(timezone.utc)
    if dt > hien_tai + timedelta(minutes=cho_phep_tuong_lai_phut):
        return "LOI_THOI_GIAN", [f"Thời gian vượt quá hiện tại ({chuoi_tg})."]
    if dt < hien_tai - timedelta(days=so_ngay_toi_da):
        return "LOI_THOI_GIAN", [f"Thời gian quá cũ vượt ngưỡng {so_ngay_toi_da} ngày ({chuoi_tg})."]

    ngay_utc = dt.date()
    if ngay_bat_dau_utc and ngay_utc < ngay_bat_dau_utc:
        return "LOI_NGOAI_KHOANG_THOI_GIAN", [f"Thời gian {chuoi_tg} trước ngày bắt đầu {ngay_bat_dau_utc.isoformat()}."]
    if ngay_ket_thuc_utc and ngay_utc > ngay_ket_thuc_utc:
        return "LOI_NGOAI_KHOANG_THOI_GIAN", [f"Thời gian {chuoi_tg} sau ngày kết thúc {ngay_ket_thuc_utc.isoformat()}."]
    return "", []


def tao_khoa_trung_lap(ban_ghi: dict[str, Any]) -> tuple[str, str, str]:
    """Tạo khóa xác định trùng lặp theo (nguon, loai_du_lieu, thoi_gian_utc)."""
    return (
        str(ban_ghi.get("nguon", "")),
        str(ban_ghi.get("loai_du_lieu", "")),
        str(ban_ghi.get("thoi_gian_utc", "")),
    )


def tao_ban_ghi_quarantine(
    ban_ghi: dict[str, Any],
    ly_do_loi: str,
    chi_tiet_loi: list[str],
) -> dict[str, Any]:
    """Đóng gói bản ghi lỗi kèm lý do để lưu vào quarantine."""
    return {
        "nguon": ban_ghi.get("nguon", "khong_xac_dinh"),
        "loai_du_lieu": ban_ghi.get("loai_du_lieu", "khong_xac_dinh"),
        "thoi_gian_kiem_tra_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ly_do_loi": ly_do_loi,
        "chi_tiet_loi": chi_tiet_loi,
        "du_lieu_goc": ban_ghi,
    }


def kiem_tra_lo_du_lieu(
    ds_ban_ghi: list[dict[str, Any]],
    khoa_da_co: Optional[set[tuple[str, str, str]]] = None,
    so_ngay_toi_da: int = 45,
    ngay_bat_dau_utc: Optional[date] = None,
    ngay_ket_thuc_utc: Optional[date] = None,
) -> dict[str, Any]:
    """Kiểm tra toàn bộ lô dữ liệu, tách thành danh sách hợp lệ, quarantine và thống kê."""
    da_thay: set[tuple[str, str, str]] = set(khoa_da_co) if khoa_da_co else set()
    hop_le: list[dict[str, Any]] = []
    quarantine: list[dict[str, Any]] = []
    trung_lap: list[dict[str, Any]] = []

    for ban_ghi in ds_ban_ghi:
        loi_schema = kiem_tra_schema(ban_ghi)
        if loi_schema:
            quarantine.append(tao_ban_ghi_quarantine(ban_ghi, "LOI_SCHEMA", loi_schema))
            continue

        loi_thieu = kiem_tra_thieu_du_lieu(ban_ghi)
        if loi_thieu:
            quarantine.append(tao_ban_ghi_quarantine(ban_ghi, "LOI_THIEU_DU_LIEU", loi_thieu))
            continue

        ma_loi_tg, loi_tg = kiem_tra_thoi_gian(
            ban_ghi,
            so_ngay_toi_da=so_ngay_toi_da,
            ngay_bat_dau_utc=ngay_bat_dau_utc,
            ngay_ket_thuc_utc=ngay_ket_thuc_utc,
        )
        if loi_tg:
            quarantine.append(tao_ban_ghi_quarantine(ban_ghi, ma_loi_tg, loi_tg))
            continue

        loi_nguong = kiem_tra_nguong(ban_ghi)
        if loi_nguong:
            quarantine.append(tao_ban_ghi_quarantine(ban_ghi, "LOI_NGOAI_NGUONG", loi_nguong))
            continue

        khoa = tao_khoa_trung_lap(ban_ghi)
        if khoa in da_thay:
            trung_lap.append(ban_ghi)
            continue

        da_thay.add(khoa)
        hop_le.append(ban_ghi)

    tong_so = len(ds_ban_ghi)
    ty_le_loi = (len(quarantine) / tong_so) if tong_so > 0 else 0.0
    canh_bao_batch = tong_so == 0 or ty_le_loi > 0.5

    return {
        "hop_le": hop_le,
        "quarantine": quarantine,
        "trung_lap": trung_lap,
        "thong_ke": {
            "tong_so": tong_so,
            "hop_le": len(hop_le),
            "quarantine": len(quarantine),
            "trung_lap": len(trung_lap),
            "ty_le_loi": round(ty_le_loi, 4),
            "canh_bao_batch": canh_bao_batch,
        },
    }

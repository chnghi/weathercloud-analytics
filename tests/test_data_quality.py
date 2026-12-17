"""Unit Test cho Data Quality, Quarantine và lưu trữ Idempotent (dữ liệu giả lập)."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.storage.luu_tru import luu_jsonl_idempotent_cuc_bo
from src.validation.kiem_tra_chat_luong import kiem_tra_lo_du_lieu


def _mau_thoi_tiet(thoi_gian_utc: str, nhiet_do: float | None = 28.0) -> dict:
    return {
        "id_ban_ghi": f"open_meteo_thoi_tiet_{thoi_gian_utc.replace('-', '').replace(':', '')}",
        "nguon": "open_meteo",
        "loai_du_lieu": "thoi_tiet",
        "dia_diem": "Ho Chi Minh City",
        "vi_do": 10.8231,
        "kinh_do": 106.6297,
        "thoi_gian_utc": thoi_gian_utc,
        "thoi_gian_thu_thap_utc": thoi_gian_utc,
        "nhiet_do_c": nhiet_do,
        "do_am_phan_tram": 75.0,
        "luong_mua_mm": 0.0,
        "toc_do_gio_kmh": 8.0,
        "don_vi_do": {"nhiet_do": "C", "do_am": "%", "luong_mua": "mm", "toc_do_gio": "km/h"},
        "che_do_thu_thap": "hien_tai",
    }


def test_data_quality_hop_le_va_trung_lap():
    tg = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    bg1 = _mau_thoi_tiet(tg, 28.5)
    bg2 = _mau_thoi_tiet(tg, 28.5)  # Trùng lặp
    kq = kiem_tra_lo_du_lieu([bg1, bg2])
    assert kq["thong_ke"]["hop_le"] == 1
    assert kq["thong_ke"]["trung_lap"] == 1
    assert kq["thong_ke"]["quarantine"] == 0


def test_data_quality_ngoai_nguong_va_thieu_du_lieu_vao_quarantine():
    tg = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    bg_ngoai_nguong = _mau_thoi_tiet(tg, nhiet_do=99.0)  # Quá nóng -> lỗi ngưỡng
    bg_thieu_het = _mau_thoi_tiet(tg, nhiet_do=None)
    bg_thieu_het["do_am_phan_tram"] = None
    bg_thieu_het["luong_mua_mm"] = None
    bg_thieu_het["toc_do_gio_kmh"] = None

    kq = kiem_tra_lo_du_lieu([bg_ngoai_nguong, bg_thieu_het])
    assert kq["thong_ke"]["hop_le"] == 0
    assert kq["thong_ke"]["quarantine"] == 2
    assert kq["thong_ke"]["canh_bao_batch"] is True
    ly_do = {q["ly_do_loi"] for q in kq["quarantine"]}
    assert ly_do == {"LOI_NGOAI_NGUONG", "LOI_THIEU_DU_LIEU"}


def test_data_quality_thoi_gian_tuong_lai_vao_quarantine():
    tg_tuong_lai = (datetime.now(timezone.utc) + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
    bg = _mau_thoi_tiet(tg_tuong_lai, 27.0)
    kq = kiem_tra_lo_du_lieu([bg])
    assert kq["thong_ke"]["quarantine"] == 1
    assert kq["quarantine"][0]["ly_do_loi"] == "LOI_THOI_GIAN"


def test_luu_jsonl_idempotent_khong_tao_trung(tmp_path: Path):
    tg = "2026-12-10T00:00:00Z"
    bg = _mau_thoi_tiet(tg, 27.5)
    luu_jsonl_idempotent_cuc_bo([bg], tmp_path)
    cac_file = luu_jsonl_idempotent_cuc_bo([bg], tmp_path)
    assert len(cac_file) == 1
    dong = cac_file[0].read_text(encoding="utf-8").strip().splitlines()
    assert len(dong) == 1

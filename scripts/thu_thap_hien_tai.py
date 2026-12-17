"""Script chạy 1 chu kỳ thu thập dữ liệu hiện tại cục bộ và xuất snapshot cho Dashboard."""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.cau_hinh import tai_cau_hinh
from src.ingestion import open_meteo, openweather, visual_crossing
from src.storage.luu_tru import (
    luu_json_cuc_bo,
    luu_jsonl_idempotent_cuc_bo,
    luu_quarantine_cuc_bo,
    tao_duong_dan_raw,
)
from src.transformation.chuan_hoa import (
    chuan_hoa_open_meteo_khong_khi,
    chuan_hoa_open_meteo_thoi_tiet,
    chuan_hoa_openweather_khong_khi,
    chuan_hoa_visual_crossing_thoi_tiet,
)
from src.validation.kiem_tra_chat_luong import kiem_tra_lo_du_lieu

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("thu_thap_hien_tai")


def doc_tat_ca_processed(thu_muc_du_lieu: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Đọc toàn bộ dữ liệu đã chuẩn hóa từ thư mục processed/ cục bộ."""
    ds_thoi_tiet: list[dict[str, Any]] = []
    ds_khong_khi: list[dict[str, Any]] = []

    thu_muc_tt = thu_muc_du_lieu / "processed" / "thoi_tiet"
    if thu_muc_tt.exists():
        for tep in sorted(thu_muc_tt.rglob("*.jsonl")):
            with tep.open("r", encoding="utf-8") as f:
                for dong in f:
                    if dong.strip():
                        ds_thoi_tiet.append(json.loads(dong))

    thu_muc_kk = thu_muc_du_lieu / "processed" / "chat_luong_khong_khi"
    if thu_muc_kk.exists():
        for tep in sorted(thu_muc_kk.rglob("*.jsonl")):
            with tep.open("r", encoding="utf-8") as f:
                for dong in f:
                    if dong.strip():
                        ds_khong_khi.append(json.loads(dong))

    return ds_thoi_tiet, ds_khong_khi


def _dem_quarantine_theo_nguon(thu_muc_du_lieu: Path) -> dict[str, int]:
    """Đếm số bản ghi quarantine thực tế theo từng nguồn và loại dữ liệu."""
    dem: dict[str, int] = {}
    thu_muc_q = thu_muc_du_lieu / "quarantine"
    if not thu_muc_q.exists():
        return dem
    for tep in thu_muc_q.rglob("*.jsonl"):
        with tep.open("r", encoding="utf-8") as f:
            for dong in f:
                if dong.strip():
                    obj = json.loads(dong)
                    khoa = f"{obj.get('nguon', 'khac')}_{obj.get('loai_du_lieu', 'khac')}"
                    dem[khoa] = dem.get(khoa, 0) + 1
    return dem


def xuat_du_lieu_dashboard(thu_muc_du_lieu: Path, duong_dan_xuat: Path) -> None:
    """Xuất dữ liệu thật đã thu thập ra JSON để Dashboard hiển thị."""
    ds_tt, ds_kk = doc_tat_ca_processed(thu_muc_du_lieu)
    goi_tin = {
        "cap_nhat_luc_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dia_diem": "TP. Hồ Chí Minh",
        "thong_ke_quarantine": _dem_quarantine_theo_nguon(thu_muc_du_lieu),
        "thoi_tiet": sorted(ds_tt, key=lambda x: x["thoi_gian_utc"]),
        "chat_luong_khong_khi": sorted(ds_kk, key=lambda x: x["thoi_gian_utc"]),
    }
    luu_json_cuc_bo(goi_tin, duong_dan_xuat)


def main() -> int:
    cau_hinh = tai_cau_hinh()
    thu_muc_du_lieu = Path("data")
    moc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tat_ca_ban_ghi: list[dict[str, Any]] = []

    cac_bo_thu = [
        ("open_meteo", "thoi_tiet", lambda: open_meteo.lay_thoi_tiet_hien_tai(cau_hinh.vi_do, cau_hinh.kinh_do), chuan_hoa_open_meteo_thoi_tiet),
        ("open_meteo", "chat_luong_khong_khi", lambda: open_meteo.lay_khong_khi_hien_tai(cau_hinh.vi_do, cau_hinh.kinh_do), chuan_hoa_open_meteo_khong_khi),
        ("openweather", "chat_luong_khong_khi", lambda: openweather.lay_khong_khi_hien_tai(cau_hinh.vi_do, cau_hinh.kinh_do, cau_hinh.openweather_api_key), chuan_hoa_openweather_khong_khi),
        ("visual_crossing", "thoi_tiet", lambda: visual_crossing.lay_thoi_tiet_hien_tai(cau_hinh.vi_do, cau_hinh.kinh_do, cau_hinh.visual_crossing_api_key), chuan_hoa_visual_crossing_thoi_tiet),
    ]

    for nguon, loai, ham_goi, ham_chuan in cac_bo_thu:
        try:
            dl_goc = ham_goi()
            luu_json_cuc_bo(dl_goc, thu_muc_du_lieu / tao_duong_dan_raw(nguon, loai, moc))
            tat_ca_ban_ghi.extend(ham_chuan(dl_goc, cau_hinh.dia_diem, cau_hinh.vi_do, cau_hinh.kinh_do, che_do="hien_tai"))
        except Exception as err:
            logger.error("Lỗi thu thập %s (%s): %s", nguon, loai, err)

    kq_dq = kiem_tra_lo_du_lieu(tat_ca_ban_ghi)
    if kq_dq["hop_le"]:
        luu_jsonl_idempotent_cuc_bo(kq_dq["hop_le"], thu_muc_du_lieu)
    if kq_dq["quarantine"]:
        luu_quarantine_cuc_bo(kq_dq["quarantine"], thu_muc_du_lieu)

    xuat_du_lieu_dashboard(thu_muc_du_lieu, Path("dashboard/data/latest.json"))
    logger.info("Hoàn tất chu kỳ thu thập: %s", kq_dq["thong_ke"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

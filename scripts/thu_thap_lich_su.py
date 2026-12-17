"""Script thu thập dữ liệu lịch sử (Historical Backfill) cho 3 nguồn API."""

import argparse
import json
import logging
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from src.cau_hinh import CauHinhHeThong, tai_cau_hinh
from src.ingestion import open_meteo, openweather, visual_crossing
from src.ingestion.base_adapter import LoiAPI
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

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("thu_thap_lich_su")


def doc_trang_thai(duong_dan_state: Path) -> dict[str, Any]:
    """Đọc trạng thái checkpoint backfill để tiếp tục khi có lỗi hoặc thiếu dữ liệu."""
    if duong_dan_state.exists():
        with duong_dan_state.open("r", encoding="utf-8") as f:
            du_lieu = json.load(f)
            du_lieu.setdefault("hoan_thanh", {})
            du_lieu.setdefault("chua_day_du", {})
            return du_lieu
    return {"hoan_thanh": {}, "chua_day_du": {}}


def luu_trang_thai(duong_dan_state: Path, trang_thai: dict[str, Any]) -> None:
    """Lưu trạng thái checkpoint backfill."""
    duong_dan_state.parent.mkdir(parents=True, exist_ok=True)
    with duong_dan_state.open("w", encoding="utf-8") as f:
        json.dump(trang_thai, f, ensure_ascii=False, indent=2)


def kiem_tra_do_day_du(
    ds_ban_ghi: list[dict[str, Any]],
    ngay_bat_dau: date,
    ngay_ket_thuc: date,
) -> dict[str, Any]:
    """Kiểm tra độ đầy đủ dữ liệu theo giờ trong khoảng ngày yêu cầu."""
    so_ngay = (ngay_ket_thuc - ngay_bat_dau).days + 1
    ky_vong_gio = so_ngay * 24
    cac_moc_duy_nhat = {bg["thoi_gian_utc"][:13] for bg in ds_ban_ghi}
    so_gio_co = len(cac_moc_duy_nhat)
    so_gio_thieu = max(0, ky_vong_gio - so_gio_co)
    ty_le = round((so_gio_co / ky_vong_gio) * 100, 2) if ky_vong_gio > 0 else 0.0
    return {
        "so_ngay": so_ngay,
        "ky_vong_gio": ky_vong_gio,
        "so_gio_co_du_lieu": so_gio_co,
        "so_gio_thieu": so_gio_thieu,
        "ty_le_day_du_phan_tram": ty_le,
    }


def _kiem_tra_raw_phu_hop(
    dl_goc: dict[str, Any],
    nguon: str,
    ngay_bat_dau: date,
    ngay_ket_thuc: date,
) -> bool:
    """Xác minh dữ liệu raw có bao phủ khoảng ngày UTC yêu cầu hay không."""
    cac_ngay: set[date] = set()
    if nguon == "open_meteo":
        for tg in dl_goc.get("hourly", {}).get("time", []):
            cac_ngay.add(date.fromisoformat(tg[:10]))
    elif nguon == "openweather":
        for muc in dl_goc.get("list", []):
            dt = datetime.fromtimestamp(float(muc["dt"]), tz=timezone.utc)
            cac_ngay.add(dt.date())
    elif nguon == "visual_crossing":
        for ngay in dl_goc.get("days", []):
            for gio in ngay.get("hours", []):
                dt = datetime.fromtimestamp(float(gio["datetimeEpoch"]), tz=timezone.utc)
                cac_ngay.add(dt.date())

    if not cac_ngay:
        return False
    return min(cac_ngay) <= ngay_bat_dau and max(cac_ngay) >= ngay_ket_thuc


def _tim_raw_moi_nhat(thu_muc_du_lieu: Path, nguon: str, loai: str) -> Optional[Path]:
    """Tìm file raw lịch sử mới nhất đã tải về để tái sử dụng, tránh gọi lại API."""
    thu_muc_nguon = thu_muc_du_lieu / "raw" / f"nguon={nguon}"
    if not thu_muc_nguon.exists():
        return None
    cac_tep = sorted(thu_muc_nguon.rglob(f"{loai}_lich_su_*.json"))
    return cac_tep[-1] if cac_tep else None


def chay_backfill(
    cau_hinh: CauHinhHeThong,
    ds_nguon: list[str],
    ngay_bat_dau: date,
    ngay_ket_thuc: date,
    thu_muc_du_lieu: Path = Path("data"),
    bo_qua_da_xong: bool = True,
    dung_raw_neu_co: bool = False,
) -> dict[str, Any]:
    """Thực thi thu thập lịch sử cho các nguồn, lưu trữ và trả về thống kê."""
    duong_dan_state = thu_muc_du_lieu / "checkpoints" / "backfill_state.json"
    trang_thai = doc_trang_thai(duong_dan_state)
    khoa_khoang = f"{ngay_bat_dau.isoformat()}_{ngay_ket_thuc.isoformat()}"

    tong_ket: dict[str, Any] = {
        "tu_ngay": ngay_bat_dau.isoformat(),
        "den_ngay": ngay_ket_thuc.isoformat(),
        "nguon": {},
    }

    so_ngay_toi_da_check = max(45, (date.today() - ngay_bat_dau).days + 5)

    tac_vu = [
        ("open_meteo_thoi_tiet", "open_meteo", "thoi_tiet"),
        ("open_meteo_khong_khi", "open_meteo", "chat_luong_khong_khi"),
        ("openweather_khong_khi", "openweather", "chat_luong_khong_khi"),
        ("visual_crossing_thoi_tiet", "visual_crossing", "thoi_tiet"),
    ]

    for ma_tac_vu, nguon, loai in tac_vu:
        if nguon not in ds_nguon:
            continue

        da_xong = trang_thai.get("hoan_thanh", {}).get(ma_tac_vu, [])
        if bo_qua_da_xong and khoa_khoang in da_xong:
            logger.info("Bỏ qua %s (%s) vì đã hoàn thành trước đó.", ma_tac_vu, khoa_khoang)
            tong_ket["nguon"][ma_tac_vu] = {"trang_thai": "bo_qua_da_hoan_thanh"}
            continue

        try:
            tep_raw_co_san = _tim_raw_moi_nhat(thu_muc_du_lieu, nguon, loai) if dung_raw_neu_co else None
            dl_goc: Optional[dict[str, Any]] = None
            da_dung_raw = False
            if tep_raw_co_san is not None:
                dl_tam = json.loads(tep_raw_co_san.read_text(encoding="utf-8"))
                if _kiem_tra_raw_phu_hop(dl_tam, nguon, ngay_bat_dau, ngay_ket_thuc):
                    logger.info("Tái sử dụng dữ liệu raw hợp lệ cho %s: %s", ma_tac_vu, tep_raw_co_san)
                    dl_goc = dl_tam
                    da_dung_raw = True
                else:
                    logger.warning("File raw %s không bao phủ khoảng %s..%s, sẽ gọi API.", tep_raw_co_san, ngay_bat_dau, ngay_ket_thuc)

            if dl_goc is not None:
                if ma_tac_vu == "open_meteo_thoi_tiet":
                    ds_chuan = chuan_hoa_open_meteo_thoi_tiet(dl_goc, cau_hinh.dia_diem, cau_hinh.vi_do, cau_hinh.kinh_do, che_do="lich_su")
                elif ma_tac_vu == "open_meteo_khong_khi":
                    ds_chuan = chuan_hoa_open_meteo_khong_khi(dl_goc, cau_hinh.dia_diem, cau_hinh.vi_do, cau_hinh.kinh_do, che_do="lich_su")
                elif ma_tac_vu == "openweather_khong_khi":
                    ds_chuan = chuan_hoa_openweather_khong_khi(dl_goc, cau_hinh.dia_diem, cau_hinh.vi_do, cau_hinh.kinh_do, che_do="lich_su")
                else:
                    ds_chuan = chuan_hoa_visual_crossing_thoi_tiet(dl_goc, cau_hinh.dia_diem, cau_hinh.vi_do, cau_hinh.kinh_do, che_do="lich_su")
            elif ma_tac_vu == "open_meteo_thoi_tiet":
                dl_goc = open_meteo.lay_thoi_tiet_lich_su(
                    cau_hinh.vi_do, cau_hinh.kinh_do,
                    ngay_bat_dau.isoformat(), ngay_ket_thuc.isoformat(),
                )
                ds_chuan = chuan_hoa_open_meteo_thoi_tiet(
                    dl_goc, cau_hinh.dia_diem, cau_hinh.vi_do, cau_hinh.kinh_do, che_do="lich_su"
                )
            elif ma_tac_vu == "open_meteo_khong_khi":
                dl_goc = open_meteo.lay_khong_khi_lich_su(
                    cau_hinh.vi_do, cau_hinh.kinh_do,
                    ngay_bat_dau.isoformat(), ngay_ket_thuc.isoformat(),
                )
                ds_chuan = chuan_hoa_open_meteo_khong_khi(
                    dl_goc, cau_hinh.dia_diem, cau_hinh.vi_do, cau_hinh.kinh_do, che_do="lich_su"
                )
            elif ma_tac_vu == "openweather_khong_khi":
                bat_dau_dt = datetime.combine(ngay_bat_dau, datetime.min.time(), tzinfo=timezone.utc)
                ket_thuc_dt = datetime.combine(ngay_ket_thuc, datetime.max.time(), tzinfo=timezone.utc)
                dl_goc = openweather.lay_khong_khi_lich_su(
                    cau_hinh.vi_do, cau_hinh.kinh_do, cau_hinh.openweather_api_key,
                    bat_dau_unix=int(bat_dau_dt.timestamp()),
                    ket_thuc_unix=int(ket_thuc_dt.timestamp()),
                )
                ds_chuan = chuan_hoa_openweather_khong_khi(
                    dl_goc, cau_hinh.dia_diem, cau_hinh.vi_do, cau_hinh.kinh_do, che_do="lich_su"
                )
            else:
                # Visual Crossing dùng múi giờ địa phương (UTC+7), nên lấy thêm +1 ngày để đủ 17:00Z-23:00Z
                ngay_kt_vc = (ngay_ket_thuc + timedelta(days=1)).isoformat()
                dl_goc = visual_crossing.lay_thoi_tiet_lich_su(
                    cau_hinh.vi_do, cau_hinh.kinh_do, cau_hinh.visual_crossing_api_key,
                    ngay_bat_dau.isoformat(), ngay_kt_vc,
                )
                ds_chuan = chuan_hoa_visual_crossing_thoi_tiet(
                    dl_goc, cau_hinh.dia_diem, cau_hinh.vi_do, cau_hinh.kinh_do, che_do="lich_su"
                )

            # Lưu raw nếu mới gọi API
            if not da_dung_raw:
                moc_hien_tai = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                duong_dan_raw = thu_muc_du_lieu / tao_duong_dan_raw(nguon, f"{loai}_lich_su", moc_hien_tai)
                luu_json_cuc_bo(dl_goc, duong_dan_raw)

            # Kiểm tra chất lượng (kèm kiểm tra phạm vi ngày UTC yêu cầu)
            kq_dq = kiem_tra_lo_du_lieu(
                ds_chuan,
                so_ngay_toi_da=so_ngay_toi_da_check,
                ngay_bat_dau_utc=ngay_bat_dau,
                ngay_ket_thuc_utc=ngay_ket_thuc,
            )
            if kq_dq["hop_le"]:
                luu_jsonl_idempotent_cuc_bo(kq_dq["hop_le"], thu_muc_du_lieu)
            if kq_dq["quarantine"]:
                luu_quarantine_cuc_bo(kq_dq["quarantine"], thu_muc_du_lieu)

            do_day_du = kiem_tra_do_day_du(kq_dq["hop_le"], ngay_bat_dau, ngay_ket_thuc)

            # Chỉ đánh dấu hoàn thành khi không thiếu mốc giờ nào; nếu còn thiếu ghi vào chua_day_du
            if do_day_du["so_gio_thieu"] == 0:
                ds_hoan_thanh = trang_thai.setdefault("hoan_thanh", {}).setdefault(ma_tac_vu, [])
                if khoa_khoang not in ds_hoan_thanh:
                    ds_hoan_thanh.append(khoa_khoang)
                trang_thai.get("chua_day_du", {}).pop(ma_tac_vu, None)
            else:
                trang_thai.setdefault("chua_day_du", {})[ma_tac_vu] = {
                    "khoang": khoa_khoang,
                    "so_gio_thieu": do_day_du["so_gio_thieu"],
                }
            luu_trang_thai(duong_dan_state, trang_thai)

            tong_ket["nguon"][ma_tac_vu] = {
                "trang_thai": "thanh_cong",
                "thong_ke_dq": kq_dq["thong_ke"],
                "do_day_du": do_day_du,
            }
            logger.info("Hoàn thành %s: %d bản ghi hợp lệ, %d lỗi.", ma_tac_vu, kq_dq["thong_ke"]["hop_le"], kq_dq["thong_ke"]["quarantine"])

        except LoiAPI as err:
            logger.error("Lỗi API khi backfill %s: %s", ma_tac_vu, err)
            tong_ket["nguon"][ma_tac_vu] = {
                "trang_thai": "that_bai",
                "loi": str(err),
            }
        except Exception as err:
            logger.error("Lỗi không mong muốn khi backfill %s: %s", ma_tac_vu, err)
            tong_ket["nguon"][ma_tac_vu] = {
                "trang_thai": "that_bai",
                "loi": str(err),
            }

    return tong_ket


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Thu thập dữ liệu lịch sử WeatherCloud Analytics")
    parser.add_argument("--so-ngay", type=int, default=None, help="Số ngày lịch sử cần thu thập (mặc định theo .env)")
    parser.add_argument("--tu-ngay", type=str, default=None, help="Ngày bắt đầu YYYY-MM-DD")
    parser.add_argument("--den-ngay", type=str, default=None, help="Ngày kết thúc YYYY-MM-DD")
    parser.add_argument("--nguon", nargs="+", default=["open_meteo", "openweather", "visual_crossing"], help="Danh sách nguồn")
    parser.add_argument("--chay-lai", action="store_true", help="Bỏ qua checkpoint và chạy lại từ đầu")
    parser.add_argument("--tu-raw", action="store_true", help="Tái sử dụng file raw đã tải về nếu có")
    args = parser.parse_args(argv)

    cau_hinh = tai_cau_hinh()
    so_ngay = args.so_ngay if args.so_ngay is not None else cau_hinh.so_ngay_lich_su

    if args.tu_ngay and args.den_ngay:
        ngay_bd = date.fromisoformat(args.tu_ngay)
        ngay_kt = date.fromisoformat(args.den_ngay)
    else:
        # Lấy đúng so_ngay ngày UTC đã kết thúc (tính đến hôm qua UTC)
        ngay_kt = datetime.now(timezone.utc).date() - timedelta(days=1)
        ngay_bd = ngay_kt - timedelta(days=max(1, so_ngay) - 1)

    kq = chay_backfill(
        cau_hinh=cau_hinh,
        ds_nguon=args.nguon,
        ngay_bat_dau=ngay_bd,
        ngay_ket_thuc=ngay_kt,
        bo_qua_da_xong=not args.chay_lai,
        dung_raw_neu_co=args.tu_raw,
    )
    print(json.dumps(kq, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

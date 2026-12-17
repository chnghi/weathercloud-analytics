"""AWS Lambda thu thập dữ liệu từ 3 API và lưu bản gốc vào S3 raw/."""

import logging
from datetime import datetime, timezone
from typing import Any

import boto3

from src.cau_hinh import tai_cau_hinh
from src.ingestion import open_meteo, openweather, visual_crossing
from src.ingestion.base_adapter import LoiAPI
from src.storage.luu_tru import tai_len_s3_json, tao_duong_dan_raw

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Thu thập dữ liệu hiện tại từ 3 nguồn và lưu lên S3 raw/."""
    ch = tai_cau_hinh(dung_aws_secrets=True)
    if not ch.s3_bucket:
        raise ValueError("Thiếu biến môi trường S3_BUCKET_NAME.")

    s3 = boto3.client("s3", region_name=ch.aws_region)
    moc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ket_qua_raw: list[dict[str, str]] = []
    cac_loi: list[dict[str, str]] = []

    danh_sach_goi = [
        ("open_meteo", "thoi_tiet", lambda: open_meteo.lay_thoi_tiet_hien_tai(ch.vi_do, ch.kinh_do)),
        ("open_meteo", "chat_luong_khong_khi", lambda: open_meteo.lay_khong_khi_hien_tai(ch.vi_do, ch.kinh_do)),
        ("openweather", "chat_luong_khong_khi", lambda: openweather.lay_khong_khi_hien_tai(ch.vi_do, ch.kinh_do, ch.openweather_api_key)),
        ("visual_crossing", "thoi_tiet", lambda: visual_crossing.lay_thoi_tiet_hien_tai(ch.vi_do, ch.kinh_do, ch.visual_crossing_api_key)),
    ]

    for nguon, loai, ham_goi in danh_sach_goi:
        try:
            dl_goc = ham_goi()
            s3_key = tao_duong_dan_raw(nguon, loai, moc)
            tai_len_s3_json(s3, ch.s3_bucket, s3_key, dl_goc)
            ket_qua_raw.append({"nguon": nguon, "loai_du_lieu": loai, "s3_key": s3_key})
            logger.info("Đã lưu raw lên S3: s3://%s/%s", ch.s3_bucket, s3_key)
        except Exception as err:
            logger.error("Lỗi thu thập %s (%s): %s", nguon, loai, type(err).__name__)
            cac_loi.append({"nguon": nguon, "loai_du_lieu": loai, "loi": str(err)})

    if not ket_qua_raw:
        raise LoiAPI(f"Tất cả nguồn API đều thất bại: {cac_loi}")

    return {
        "s3_bucket": ch.s3_bucket,
        "thoi_gian_thu_thap_utc": moc,
        "cac_tep_raw": ket_qua_raw,
        "cac_loi": cac_loi,
    }

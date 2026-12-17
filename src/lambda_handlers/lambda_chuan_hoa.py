"""AWS Lambda chuẩn hóa dữ liệu từ S3 raw/, kiểm tra chất lượng và lưu processed/ hoặc quarantine/."""

import json
import logging
from collections import defaultdict
from typing import Any

import boto3

from src.cau_hinh import tai_cau_hinh
from src.storage.luu_tru import (
    tai_len_s3_jsonl,
    tao_duong_dan_processed,
    tao_duong_dan_quarantine,
)
from src.transformation.chuan_hoa import (
    chuan_hoa_open_meteo_khong_khi,
    chuan_hoa_open_meteo_thoi_tiet,
    chuan_hoa_openweather_khong_khi,
    chuan_hoa_visual_crossing_thoi_tiet,
)
from src.validation.kiem_tra_chat_luong import kiem_tra_lo_du_lieu

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Đọc các file raw từ S3, chuẩn hóa, kiểm tra Data Quality và phân loại lưu trữ."""
    ch = tai_cau_hinh(dung_aws_secrets=False)
    bucket = event.get("s3_bucket") or ch.s3_bucket
    cac_tep_raw = event.get("cac_tep_raw", [])

    s3 = boto3.client("s3", region_name=ch.aws_region)
    tat_ca_ban_ghi: list[dict[str, Any]] = []

    for tep in cac_tep_raw:
        obj = s3.get_object(Bucket=bucket, Key=tep["s3_key"])
        dl_goc = json.loads(obj["Body"].read().decode("utf-8"))
        nguon = tep["nguon"]
        loai = tep["loai_du_lieu"]

        if nguon == "open_meteo" and loai == "thoi_tiet":
            tat_ca_ban_ghi.extend(chuan_hoa_open_meteo_thoi_tiet(dl_goc, ch.dia_diem, ch.vi_do, ch.kinh_do))
        elif nguon == "open_meteo" and loai == "chat_luong_khong_khi":
            tat_ca_ban_ghi.extend(chuan_hoa_open_meteo_khong_khi(dl_goc, ch.dia_diem, ch.vi_do, ch.kinh_do))
        elif nguon == "openweather":
            tat_ca_ban_ghi.extend(chuan_hoa_openweather_khong_khi(dl_goc, ch.dia_diem, ch.vi_do, ch.kinh_do))
        elif nguon == "visual_crossing":
            tat_ca_ban_ghi.extend(chuan_hoa_visual_crossing_thoi_tiet(dl_goc, ch.dia_diem, ch.vi_do, ch.kinh_do))

    kq_dq = kiem_tra_lo_du_lieu(tat_ca_ban_ghi)

    nhom_hop_le: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for bg in kq_dq["hop_le"]:
        # Lưu theo mốc giờ UTC để các lần chạy Lambda trong ngày không ghi đè dữ liệu giờ trước
        key = tao_duong_dan_processed(bg["loai_du_lieu"], bg["nguon"], bg["thoi_gian_utc"], theo_gio=True)
        nhom_hop_le[key][bg["id_ban_ghi"]] = bg
    for key, ban_do_bg in nhom_hop_le.items():
        ds_sap_xep = sorted(ban_do_bg.values(), key=lambda x: x["thoi_gian_utc"])
        tai_len_s3_jsonl(s3, bucket, key, ds_sap_xep)

    nhom_loi: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for bg_loi in kq_dq["quarantine"]:
        key = tao_duong_dan_quarantine(bg_loi["nguon"], bg_loi["thoi_gian_kiem_tra_utc"])
        nhom_loi[key].append(bg_loi)
    for key, ds in nhom_loi.items():
        tai_len_s3_jsonl(s3, bucket, key, ds)

    if kq_dq["thong_ke"]["canh_bao_batch"]:
        logger.warning("Cảnh báo tỷ lệ lỗi Batch cao: %s", kq_dq["thong_ke"])

    ban_ghi_khong_khi = [bg for bg in kq_dq["hop_le"] if bg["loai_du_lieu"] == "chat_luong_khong_khi"]
    moc_theo_nguon: dict[str, list[str]] = defaultdict(list)
    for bg in kq_dq["hop_le"]:
        moc_theo_nguon[bg["nguon"]].append(bg["thoi_gian_utc"])

    return {
        "s3_bucket": bucket,
        "thong_ke_dq": kq_dq["thong_ke"],
        "ban_ghi_khong_khi": ban_ghi_khong_khi,
        "moc_theo_nguon": dict(moc_theo_nguon),
        "cac_loi_thu_thap": event.get("cac_loi", []),
    }

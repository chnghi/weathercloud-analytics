"""Xuất dữ liệu thực tế từ Amazon S3 processed/ ra snapshot JSON cục bộ cho Dashboard."""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError


BUCKET_MAC_DINH = "weathercloud-analytics-hcm-20261210"
REGION_MAC_DINH = "us-east-1"
PROFILE_MAC_DINH = "learnerlab"
DUONG_DAN_XUAT_MAC_DINH = Path("dashboard/data/latest.json")

TRUONG_THOI_TIET = (
    "id_ban_ghi",
    "nguon",
    "loai_du_lieu",
    "dia_diem",
    "thoi_gian_utc",
    "nhiet_do_c",
    "do_am_phan_tram",
    "luong_mua_mm",
    "toc_do_gio_kmh",
    "che_do_thu_thap",
)

TRUONG_KHONG_KHI = (
    "id_ban_ghi",
    "nguon",
    "loai_du_lieu",
    "dia_diem",
    "thoi_gian_utc",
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
)


def chuan_hoa_moc_utc(gia_tri: Any) -> str | None:
    """Chuẩn hóa timestamp về dạng ISO 8601 UTC kết thúc bằng Z."""
    if not gia_tri or not isinstance(gia_tri, str):
        return None
    try:
        dt = datetime.fromisoformat(gia_tri.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _loc_truong_ban_ghi(bg: dict[str, Any], danh_sach_truong: tuple[str, ...]) -> dict[str, Any] | None:
    """Kiểm tra trường bắt buộc, chuẩn hóa UTC và chỉ giữ các trường cần thiết."""
    id_bg = bg.get("id_ban_ghi")
    nguon = bg.get("nguon")
    moc_utc = chuan_hoa_moc_utc(bg.get("thoi_gian_utc"))
    if not id_bg or not nguon or not moc_utc:
        return None

    ket_qua = {k: bg.get(k) for k in danh_sach_truong}
    ket_qua["thoi_gian_utc"] = moc_utc
    return ket_qua


def _doc_jsonl_tu_s3(
    s3_client: Any,
    bucket: str,
    prefix: str,
    danh_sach_truong: tuple[str, ...],
) -> tuple[list[dict[str, Any]], int, int]:
    """Đọc và khử trùng các bản ghi JSONL theo prefix trên S3; trả về (ds, so_object, so_bo_qua)."""
    ban_do: dict[str, dict[str, Any]] = {}
    so_object = 0
    so_bo_qua = 0

    paginator = s3_client.get_paginator("list_objects_v2")
    for trang in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in trang.get("Contents", []):
            key = obj["Key"]
            if not key.endswith(".jsonl"):
                continue
            so_object += 1
            noi_dung = s3_client.get_object(Bucket=bucket, Key=key)["Body"].read().decode("utf-8")
            for dong in noi_dung.splitlines():
                if not dong.strip():
                    continue
                try:
                    raw_bg = json.loads(dong)
                except json.JSONDecodeError:
                    so_bo_qua += 1
                    continue
                if not isinstance(raw_bg, dict):
                    so_bo_qua += 1
                    continue
                bg_sach = _loc_truong_ban_ghi(raw_bg, danh_sach_truong)
                if bg_sach is None:
                    so_bo_qua += 1
                    continue
                ban_do[bg_sach["id_ban_ghi"]] = bg_sach

    ds_sap_xep = sorted(ban_do.values(), key=lambda x: x["thoi_gian_utc"])
    return ds_sap_xep, so_object, so_bo_qua


def _dem_quarantine_tu_s3(s3_client: Any, bucket: str) -> tuple[dict[str, int], int]:
    """Đếm số bản ghi quarantine theo nguồn và loại từ S3."""
    dem: dict[str, int] = {}
    so_object = 0
    paginator = s3_client.get_paginator("list_objects_v2")
    for trang in paginator.paginate(Bucket=bucket, Prefix="quarantine/"):
        for obj in trang.get("Contents", []):
            key = obj["Key"]
            if not key.endswith(".jsonl"):
                continue
            so_object += 1
            noi_dung = s3_client.get_object(Bucket=bucket, Key=key)["Body"].read().decode("utf-8")
            for dong in noi_dung.splitlines():
                if not dong.strip():
                    continue
                try:
                    bg = json.loads(dong)
                except json.JSONDecodeError:
                    continue
                khoa = f"{bg.get('nguon', 'khac')}_{bg.get('loai_du_lieu', 'khac')}"
                dem[khoa] = dem.get(khoa, 0) + 1
    return dem, so_object


def _ghi_json_an_toan(du_lieu: dict[str, Any], duong_dan: Path) -> None:
    """Ghi JSON UTF-8 thông qua tệp tạm để tránh hỏng snapshot nếu bị gián đoạn."""
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    tep_tam = duong_dan.with_suffix(".json.tmp")
    tep_tam.write_text(json.dumps(du_lieu, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tep_tam, duong_dan)


def xuat_tu_s3_ra_dashboard(
    s3_client: Any,
    bucket: str = BUCKET_MAC_DINH,
    region: str = REGION_MAC_DINH,
    duong_dan_xuat: Path = DUONG_DAN_XUAT_MAC_DINH,
) -> dict[str, Any]:
    """Tổng hợp dữ liệu processed/ và quarantine/ từ S3 thành snapshot JSON cho Dashboard."""
    ds_tt, obj_tt, bo_qua_tt = _doc_jsonl_tu_s3(s3_client, bucket, "processed/thoi_tiet/", TRUONG_THOI_TIET)
    ds_kk, obj_kk, bo_qua_kk = _doc_jsonl_tu_s3(
        s3_client, bucket, "processed/chat_luong_khong_khi/", TRUONG_KHONG_KHI
    )
    thong_ke_q, obj_q = _dem_quarantine_tu_s3(s3_client, bucket)

    tat_ca_moc = sorted({bg["thoi_gian_utc"] for bg in (*ds_tt, *ds_kk)})
    cac_nguon = sorted({bg["nguon"] for bg in (*ds_tt, *ds_kk)})
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    goi_tin = {
        "cap_nhat_luc_utc": generated_at,
        "dia_diem": "TP. Hồ Chí Minh",
        "metadata": {
            "generated_at": generated_at,
            "region": region,
            "source_bucket": bucket,
            "source_prefixes": ["processed/thoi_tiet/", "processed/chat_luong_khong_khi/", "quarantine/"],
            "phuong_thuc": "Snapshot JSON xuất từ Amazon S3 (chế độ chỉ đọc, không kết nối realtime)",
            "so_object_da_doc": obj_tt + obj_kk + obj_q,
            "so_ban_ghi_thoi_tiet": len(ds_tt),
            "so_ban_ghi_khong_khi": len(ds_kk),
            "so_ban_ghi_bo_qua": bo_qua_tt + bo_qua_kk,
            "thoi_diem_quan_sat_som_nhat_utc": tat_ca_moc[0] if tat_ca_moc else None,
            "thoi_diem_quan_sat_gan_nhat_utc": tat_ca_moc[-1] if tat_ca_moc else None,
            "cac_nguon_api": cac_nguon,
        },
        "thong_ke_quarantine": thong_ke_q,
        "thoi_tiet": ds_tt,
        "chat_luong_khong_khi": ds_kk,
    }
    _ghi_json_an_toan(goi_tin, duong_dan_xuat)
    return goi_tin


def main() -> int:
    parser = argparse.ArgumentParser(description="Xuất dữ liệu từ S3 processed/ về Dashboard cục bộ.")
    parser.add_argument("--profile", default=PROFILE_MAC_DINH)
    parser.add_argument("--region", default=REGION_MAC_DINH)
    parser.add_argument("--bucket", default=BUCKET_MAC_DINH)
    parser.add_argument("--output", type=Path, default=DUONG_DAN_XUAT_MAC_DINH)
    args = parser.parse_args()

    try:
        session = boto3.Session(profile_name=args.profile, region_name=args.region)
        s3 = session.client("s3")
        kq = xuat_tu_s3_ra_dashboard(s3, bucket=args.bucket, region=args.region, duong_dan_xuat=args.output)
        print(
            json.dumps(
                {
                    "trang_thai": "thanh_cong",
                    "tep_xuat": str(args.output),
                    "metadata": kq["metadata"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    except (ClientError, BotoCoreError, ValueError) as err:
        print(json.dumps({"trang_thai": "loi", "chi_tiet": str(err)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

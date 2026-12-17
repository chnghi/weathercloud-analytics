"""Lưu trữ dữ liệu JSON/JSONL theo cấu trúc phân vùng (partition) cục bộ và S3."""

import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def tao_duong_dan_processed(
    loai_du_lieu: str,
    nguon: str,
    thoi_gian_utc: str,
    theo_gio: bool = False,
) -> str:
    """Tạo đường dẫn phân vùng Hive-style cho dữ liệu đã chuẩn hóa."""
    ngay_str = thoi_gian_utc[:10]  # YYYY-MM-DD
    nam, thang, ngay = ngay_str.split("-")
    ten_ngan = "thoi_tiet" if loai_du_lieu == "thoi_tiet" else "khong_khi"
    if theo_gio:
        gio = thoi_gian_utc[11:13]
        return f"processed/{loai_du_lieu}/nguon={nguon}/nam={nam}/thang={thang}/ngay={ngay}/{ten_ngan}_{nam}{thang}{ngay}_{gio}.jsonl"
    return f"processed/{loai_du_lieu}/nguon={nguon}/nam={nam}/thang={thang}/ngay={ngay}/{ten_ngan}_{nam}{thang}{ngay}.jsonl"


def tao_duong_dan_raw(nguon: str, loai_du_lieu: str, thoi_gian_utc: str) -> str:
    """Tạo đường dẫn lưu trữ dữ liệu thô theo ngày/giờ UTC."""
    nam, thang, ngay = thoi_gian_utc[:10].split("-")
    gio = thoi_gian_utc[11:19].replace(":", "")
    return f"raw/nguon={nguon}/nam={nam}/thang={thang}/ngay={ngay}/{loai_du_lieu}_{gio}.json"


def tao_duong_dan_quarantine(nguon: str, thoi_gian_utc: str) -> str:
    """Tạo đường dẫn lưu trữ dữ liệu lỗi trong quarantine."""
    nam, thang, ngay = thoi_gian_utc[:10].split("-")
    gio = thoi_gian_utc[11:19].replace(":", "")
    return f"quarantine/nguon={nguon}/nam={nam}/thang={thang}/ngay={ngay}/loi_{gio}.jsonl"


def luu_json_cuc_bo(du_lieu: Any, duong_dan: Path) -> Path:
    """Ghi một đối tượng JSON ra file cục bộ."""
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    with duong_dan.open("w", encoding="utf-8") as f:
        json.dump(du_lieu, f, ensure_ascii=False, indent=2)
    return duong_dan


def luu_jsonl_idempotent_cuc_bo(ds_ban_ghi: list[dict[str, Any]], thu_muc_goc: Path) -> list[Path]:
    """Lưu danh sách bản ghi vào file JSONL theo partition, tự động gộp và khử trùng theo id_ban_ghi."""
    nhom: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for bg in ds_ban_ghi:
        key = tao_duong_dan_processed(bg["loai_du_lieu"], bg["nguon"], bg["thoi_gian_utc"])
        nhom[key].append(bg)

    cac_file: list[Path] = []
    for key_tuong_doi, ds_moi in nhom.items():
        tep = thu_muc_goc / key_tuong_doi
        tep.parent.mkdir(parents=True, exist_ok=True)

        ban_do: dict[str, dict[str, Any]] = {}
        if tep.exists():
            with tep.open("r", encoding="utf-8") as f:
                for dong in f:
                    dong = dong.strip()
                    if dong:
                        cu = json.loads(dong)
                        ban_do[cu["id_ban_ghi"]] = cu

        for moi in ds_moi:
            ban_do[moi["id_ban_ghi"]] = moi

        ds_sap_xep = sorted(ban_do.values(), key=lambda x: x["thoi_gian_utc"])
        with tep.open("w", encoding="utf-8") as f:
            for bg in ds_sap_xep:
                f.write(json.dumps(bg, ensure_ascii=False) + "\n")
        cac_file.append(tep)

    return cac_file


def luu_quarantine_cuc_bo(ds_loi: list[dict[str, Any]], thu_muc_goc: Path) -> list[Path]:
    """Lưu danh sách bản ghi lỗi vào thư mục quarantine cục bộ."""
    nhom: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in ds_loi:
        key = tao_duong_dan_quarantine(item["nguon"], item["thoi_gian_kiem_tra_utc"])
        nhom[key].append(item)

    cac_file: list[Path] = []
    for key_tuong_doi, ds in nhom.items():
        tep = thu_muc_goc / key_tuong_doi
        tep.parent.mkdir(parents=True, exist_ok=True)
        with tep.open("a", encoding="utf-8") as f:
            for item in ds:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        cac_file.append(tep)
    return cac_file


def tai_len_s3_json(s3_client: Any, bucket: str, key: str, du_lieu: Any) -> None:
    """Tải một đối tượng JSON lên Amazon S3."""
    s3_client.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(du_lieu, ensure_ascii=False).encode("utf-8"),
        ContentType="application/json; charset=utf-8",
    )


def tai_len_s3_jsonl(s3_client: Any, bucket: str, key: str, ds_ban_ghi: list[dict[str, Any]]) -> None:
    """Tải danh sách bản ghi dạng JSON Lines lên Amazon S3."""
    noi_dung = "\n".join(json.dumps(bg, ensure_ascii=False) for bg in ds_ban_ghi) + "\n"
    s3_client.put_object(
        Bucket=bucket,
        Key=key,
        Body=noi_dung.encode("utf-8"),
        ContentType="application/x-ndjson; charset=utf-8",
    )

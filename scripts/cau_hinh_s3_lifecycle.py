"""Triển khai an toàn chính sách Amazon S3 Lifecycle 90 ngày cho WeatherCloud Analytics."""

import argparse
import json
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError


DUONG_DAN_MAC_DINH = Path("infrastructure/s3/lifecycle-tuan4.json")


def doc_cau_hinh_muc_tieu(duong_dan: Path = DUONG_DAN_MAC_DINH) -> list[dict[str, Any]]:
    """Đọc danh sách Lifecycle Rules mục tiêu từ tệp JSON."""
    du_lieu = json.loads(duong_dan.read_text(encoding="utf-8"))
    rules = du_lieu.get("Rules", [])
    if not isinstance(rules, list) or not rules:
        raise ValueError("Tệp cấu hình Lifecycle không có Rules hợp lệ.")
    return rules


def _lay_prefix_rule(rule: dict[str, Any]) -> str:
    """Trích xuất Prefix từ Rule (hỗ trợ Filter.Prefix và Filter.And.Prefix)."""
    flt = rule.get("Filter") or {}
    if "Prefix" in flt:
        return str(flt["Prefix"])
    if "And" in flt and "Prefix" in flt["And"]:
        return str(flt["And"]["Prefix"])
    return str(rule.get("Prefix", ""))


def lay_lifecycle_hien_tai(s3_client: Any, bucket: str) -> list[dict[str, Any]]:
    """Đọc Lifecycle Configuration hiện tại; trả về [] nếu chưa cấu hình."""
    try:
        ph = s3_client.get_bucket_lifecycle_configuration(Bucket=bucket)
        return list(ph.get("Rules", []))
    except ClientError as err:
        ma_loi = err.response.get("Error", {}).get("Code", "")
        if ma_loi == "NoSuchLifecycleConfiguration":
            return []
        raise


def kiem_tra_xung_dot_va_gop(
    rules_hien_tai: list[dict[str, Any]],
    rules_muc_tieu: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], bool]:
    """Kiểm tra xung đột ID/Prefix, bảo toàn rules khác và phát hiện idempotent."""
    theo_id_muc_tieu = {r["ID"]: r for r in rules_muc_tieu}
    prefix_muc_tieu = {_lay_prefix_rule(r) for r in rules_muc_tieu}

    ket_qua: list[dict[str, Any]] = []
    da_co_y_het = set()

    for rule_cu in rules_hien_tai:
        rid = rule_cu.get("ID", "")
        prefix_cu = _lay_prefix_rule(rule_cu)
        if rid in theo_id_muc_tieu:
            if rule_cu != theo_id_muc_tieu[rid]:
                raise ValueError(f"Xung đột cấu hình cho Rule ID '{rid}', dừng để tránh ghi đè ngoài ý muốn.")
            da_co_y_het.add(rid)
            ket_qua.append(rule_cu)
            continue
        if prefix_cu in prefix_muc_tieu:
            raise ValueError(f"Xung đột phạm vi Prefix '{prefix_cu}' với Rule hiện có '{rid}'.")
        ket_qua.append(rule_cu)

    thay_doi = False
    for rule_moi in rules_muc_tieu:
        if rule_moi["ID"] not in da_co_y_het:
            ket_qua.append(rule_moi)
            thay_doi = True

    return ket_qua, thay_doi


def trien_khai_lifecycle(
    s3_client: Any,
    bucket: str,
    duong_dan_json: Path = DUONG_DAN_MAC_DINH,
    dry_run: bool = False,
    tep_luu_truoc: Path | None = None,
) -> dict[str, Any]:
    """Kiểm tra, áp dụng và xác minh S3 Lifecycle Configuration."""
    rules_muc_tieu = doc_cau_hinh_muc_tieu(duong_dan_json)
    rules_hien_tai = lay_lifecycle_hien_tai(s3_client, bucket)

    if tep_luu_truoc is not None:
        tep_luu_truoc.parent.mkdir(parents=True, exist_ok=True)
        tep_luu_truoc.write_text(
            json.dumps({"Rules": rules_hien_tai}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    rules_hop_nhat, can_cap_nhat = kiem_tra_xung_dot_va_gop(rules_hien_tai, rules_muc_tieu)

    if dry_run:
        return {
            "trang_thai": "dry_run",
            "bucket": bucket,
            "can_cap_nhat": can_cap_nhat,
            "so_rule_hien_tai": len(rules_hien_tai),
            "so_rule_du_kien": len(rules_hop_nhat),
            "rules": rules_hop_nhat,
        }

    if not can_cap_nhat:
        return {
            "trang_thai": "khong_thay_doi_idempotent",
            "bucket": bucket,
            "so_rule_xac_minh": len(rules_hien_tai),
            "rules": rules_hien_tai,
        }

    s3_client.put_bucket_lifecycle_configuration(
        Bucket=bucket,
        LifecycleConfiguration={"Rules": rules_hop_nhat},
    )
    rules_sau = lay_lifecycle_hien_tai(s3_client, bucket)
    return {
        "trang_thai": "da_cap_nhat",
        "bucket": bucket,
        "so_rule_xac_minh": len(rules_sau),
        "rules": rules_sau,
        "huong_dan_rollback": (
            f"aws s3api delete-bucket-lifecycle --bucket {bucket}"
            if not rules_hien_tai
            else f"aws s3api put-bucket-lifecycle-configuration --bucket {bucket} --lifecycle-configuration file://<tep_luu_truoc>"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Triển khai S3 Lifecycle 90 ngày cho WeatherCloud Analytics.")
    parser.add_argument("--profile", default="learnerlab")
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--bucket", default="weathercloud-analytics-hcm-20261210")
    parser.add_argument("--cau-hinh", type=Path, default=DUONG_DAN_MAC_DINH)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--luu-truoc", type=Path, default=None)
    args = parser.parse_args()

    try:
        session = boto3.Session(profile_name=args.profile, region_name=args.region)
        s3_client = session.client("s3")
        kq = trien_khai_lifecycle(
            s3_client=s3_client,
            bucket=args.bucket,
            duong_dan_json=args.cau_hinh,
            dry_run=args.dry_run,
            tep_luu_truoc=args.luu_truoc,
        )
        print(json.dumps(kq, ensure_ascii=False, indent=2))
        return 0
    except (ClientError, BotoCoreError, ValueError) as err:
        print(json.dumps({"trang_thai": "loi", "chi_tiet": str(err)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

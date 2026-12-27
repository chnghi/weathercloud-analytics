"""Đánh giá chất lượng dữ liệu và tạo manifest SHA-256 cho snapshot nghiên cứu (chạy offline)."""

import argparse
import csv
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def tinh_sha256_tep(duong_dan: Path) -> str:
    """Tính mã băm SHA-256 của một tệp."""
    h = hashlib.sha256()
    with duong_dan.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def phan_tich_chat_luong_snapshot(du_lieu: dict[str, Any]) -> dict[str, Any]:
    """Phân tích toàn diện độ đầy đủ, missing/null, trùng lặp, quarantine và schema trên snapshot."""
    ds_tt = du_lieu.get("thoi_tiet", [])
    ds_kk = du_lieu.get("chat_luong_khong_khi", [])
    tat_ca = ds_tt + ds_kk

    id_dem = Counter(bg.get("id_ban_ghi") for bg in tat_ca if bg.get("id_ban_ghi"))
    so_id_duy_nhat = len(id_dem)
    so_trung_lap = sum(v - 1 for v in id_dem.values() if v > 1)

    theo_nguon_loai: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for bg in tat_ca:
        khoa = f"{bg.get('nguon', 'khac')}__{bg.get('loai_du_lieu', 'khac')}"
        theo_nguon_loai[khoa].append(bg)

    truong_tt = ["nhiet_do_c", "do_am_phan_tram", "luong_mua_mm", "toc_do_gio_kmh"]
    truong_kk = ["aqi", "pm2_5", "pm10", "co", "no2", "so2", "o3"]

    ma_tran_nguon: list[dict[str, Any]] = []
    for khoa in sorted(theo_nguon_loai):
        nguon, loai = khoa.split("__", 1)
        ds = theo_nguon_loai[khoa]
        cac_moc = sorted({bg["thoi_gian_utc"][:13] for bg in ds if bg.get("thoi_gian_utc")})
        cac_ngay = sorted({bg["thoi_gian_utc"][:10] for bg in ds if bg.get("thoi_gian_utc")})
        che_do = Counter(bg.get("che_do_thu_thap", "khong_ro") for bg in ds)
        cac_truong = truong_tt if loai == "thoi_tiet" else truong_kk
        missing_theo_truong = {
            t: sum(1 for bg in ds if bg.get(t) is None) for t in cac_truong
        }
        ma_tran_nguon.append(
            {
                "nguon": nguon,
                "loai_du_lieu": loai,
                "so_ban_ghi": len(ds),
                "so_id_duy_nhat": len({bg.get("id_ban_ghi") for bg in ds}),
                "so_khung_gio_duy_nhat": len(cac_moc),
                "so_ngay_co_du_lieu": len(cac_ngay),
                "moc_som_nhat_utc": min((bg["thoi_gian_utc"] for bg in ds if bg.get("thoi_gian_utc")), default=None),
                "moc_gan_nhat_utc": max((bg["thoi_gian_utc"] for bg in ds if bg.get("thoi_gian_utc")), default=None),
                "che_do_thu_thap": dict(che_do),
                "missing_theo_truong": missing_theo_truong,
            }
        )

    return {
        "metadata_goc": du_lieu.get("metadata", {}),
        "tong_ban_ghi": len(tat_ca),
        "so_ban_ghi_thoi_tiet": len(ds_tt),
        "so_ban_ghi_khong_khi": len(ds_kk),
        "so_id_duy_nhat": so_id_duy_nhat,
        "so_ban_ghi_trung_lap": so_trung_lap,
        "thong_ke_quarantine": du_lieu.get("thong_ke_quarantine", {}),
        "ma_tran_nguon": ma_tran_nguon,
    }


def tao_manifest_va_xuat_ket_qua(
    duong_dan_snapshot: Path,
    thu_muc_ket_qua: Path,
    duong_dan_manifest: Path,
) -> dict[str, Any]:
    """Đọc snapshot, phân tích chất lượng, ghi CSV/JSON và tạo manifest SHA-256."""
    du_lieu = json.loads(duong_dan_snapshot.read_text(encoding="utf-8"))
    kq = phan_tich_chat_luong_snapshot(du_lieu)

    thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
    duong_dan_manifest.parent.mkdir(parents=True, exist_ok=True)

    tep_json = thu_muc_ket_qua / "data_quality_summary.json"
    tep_json.write_text(json.dumps(kq, ensure_ascii=False, indent=2), encoding="utf-8")

    tep_csv = thu_muc_ket_qua / "source_quality_matrix.csv"
    with tep_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "nguon",
                "loai_du_lieu",
                "so_ban_ghi",
                "so_id_duy_nhat",
                "so_khung_gio_duy_nhat",
                "so_ngay_co_du_lieu",
                "moc_som_nhat_utc",
                "moc_gan_nhat_utc",
                "che_do_thu_thap",
                "missing_theo_truong",
            ],
        )
        writer.writeheader()
        for row in kq["ma_tran_nguon"]:
            writer.writerow(
                {
                    **row,
                    "che_do_thu_thap": json.dumps(row["che_do_thu_thap"], ensure_ascii=False),
                    "missing_theo_truong": json.dumps(row["missing_theo_truong"], ensure_ascii=False),
                }
            )

    try:
        commit_hash = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit_hash = "unknown"

    manifest = {
        "extracted_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_snapshot_generated_at": du_lieu.get("metadata", {}).get("generated_at"),
        "source_bucket": du_lieu.get("metadata", {}).get("source_bucket"),
        "git_commit": commit_hash,
        "tong_ban_ghi": kq["tong_ban_ghi"],
        "so_id_duy_nhat": kq["so_id_duy_nhat"],
        "files_sha256": {
            duong_dan_snapshot.as_posix(): tinh_sha256_tep(duong_dan_snapshot),
            tep_json.as_posix(): tinh_sha256_tep(tep_json),
            tep_csv.as_posix(): tinh_sha256_tep(tep_csv),
        },
    }
    duong_dan_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return kq


def main() -> int:
    parser = argparse.ArgumentParser(description="Đánh giá chất lượng dữ liệu snapshot WeatherCloud Analytics.")
    parser.add_argument("--snapshot", type=Path, default=Path("dashboard/data/latest.json"))
    parser.add_argument("--results-dir", type=Path, default=Path("docs/analytics/results"))
    parser.add_argument("--manifest", type=Path, default=Path("docs/analytics/manifests/snapshot_manifest.json"))
    args = parser.parse_args()
    kq = tao_manifest_va_xuat_ket_qua(args.snapshot, args.results_dir, args.manifest)
    print(json.dumps({"tong_ban_ghi": kq["tong_ban_ghi"], "so_id_duy_nhat": kq["so_id_duy_nhat"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

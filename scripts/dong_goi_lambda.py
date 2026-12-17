"""Script đóng gói Lambda deployment package chuẩn Linux x86_64 (AWS Lambda Python 3.11)."""

import argparse
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

GOI_PHU_THUOC_LAMBDA = ("requests", "jsonschema", "python-dotenv")


def cai_dat_thu_vien_linux(thu_muc_dich: Path) -> None:
    """Tải và cài đặt wheel tương thích AWS Lambda Amazon Linux 2 x86_64 Python 3.11."""
    lenh = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--platform",
        "manylinux2014_x86_64",
        "--implementation",
        "cp",
        "--python-version",
        "3.11",
        "--only-binary=:all:",
        "--quiet",
        "--target",
        str(thu_muc_dich),
        *GOI_PHU_THUOC_LAMBDA,
    ]
    proc = subprocess.run(lenh, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Lỗi tải wheel Linux x86_64 cho Lambda: {proc.stderr.strip()}")


def dong_goi_zip(
    duong_dan_xuat: Path = Path("outputs/weathercloud-lambda.zip"),
    thu_muc_src: Path = Path("src"),
) -> Path:
    """Đóng gói src/ và thư viện Linux x86_64 (trừ boto3 có sẵn trên Lambda) vào ZIP."""
    duong_dan_xuat.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp_dir:
        thu_muc_build = Path(tmp_dir)
        cai_dat_thu_vien_linux(thu_muc_build)

        with zipfile.ZipFile(duong_dan_xuat, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for tep in sorted(thu_muc_src.rglob("*")):
                if tep.is_file() and "__pycache__" not in tep.parts and tep.suffix != ".pyc":
                    zf.write(tep, arcname=tep.as_posix())

            for tep in sorted(thu_muc_build.rglob("*")):
                if (
                    tep.is_file()
                    and "__pycache__" not in tep.parts
                    and "bin" not in tep.parts
                    and tep.suffix not in (".pyc", ".pyd", ".dll", ".exe")
                ):
                    arc = tep.relative_to(thu_muc_build).as_posix()
                    zf.write(tep, arcname=arc)

    return duong_dan_xuat


def kiem_tra_goi_zip(duong_dan_zip: Path) -> dict[str, object]:
    """Kiểm tra cấu trúc ZIP, handler bắt buộc và tính tương thích Linux x86_64."""
    handler_bat_buoc = [
        "src/lambda_handlers/lambda_thu_thap.py",
        "src/lambda_handlers/lambda_chuan_hoa.py",
        "requests/__init__.py",
        "jsonschema/__init__.py",
        "dotenv/__init__.py",
    ]
    with zipfile.ZipFile(duong_dan_zip, "r") as zf:
        danh_sach = set(zf.namelist())
        thieu = [h for h in handler_bat_buoc if h not in danh_sach]
        tep_windows = [f for f in danh_sach if f.endswith((".pyd", ".dll", ".exe"))]
        co_rpds_linux = any(f.startswith("rpds/") and f.endswith(".so") for f in danh_sach)

    kich_thuoc_mb = round(duong_dan_zip.stat().st_size / (1024 * 1024), 2)
    return {
        "duong_dan": str(duong_dan_zip),
        "kich_thuoc_mb": kich_thuoc_mb,
        "tong_so_tep": len(danh_sach),
        "thieu": thieu,
        "tep_windows_khong_tuong_thich": tep_windows,
        "co_rpds_linux_so": co_rpds_linux,
        "hop_le": len(thieu) == 0 and len(tep_windows) == 0 and co_rpds_linux,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Đóng gói Lambda deployment package chuẩn Linux x86_64")
    parser.add_argument("--xuat", default="outputs/weathercloud-lambda.zip", help="Đường dẫn file ZIP đầu ra")
    args = parser.parse_args()

    tep_zip = dong_goi_zip(Path(args.xuat))
    kq = kiem_tra_goi_zip(tep_zip)
    print(kq)
    return 0 if kq["hop_le"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

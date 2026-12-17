"""Quản lý cấu hình dự án từ biến môi trường và AWS Secrets Manager."""

import json
import os
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass
class CauHinhHeThong:
    """Lưu trữ tham số cấu hình không chứa bí mật khi log."""

    ten_du_an: str
    aws_region: str
    dia_diem: str
    vi_do: float
    kinh_do: float
    mui_gio_hien_thi: str
    tan_suat_phut: int
    so_ngay_lich_su: int
    s3_bucket: str
    ten_secret_aws: str
    glue_database: str
    athena_workgroup: str
    openweather_api_key: str
    visual_crossing_api_key: str


def _lay_secret_tu_aws(ten_secret: str, region: str) -> dict:
    """Đọc API key từ AWS Secrets Manager khi chạy trên môi trường AWS."""
    if not ten_secret:
        return {}
    try:
        import boto3
        client = boto3.client("secretsmanager", region_name=region)
        phan_hoi = client.get_secret_value(SecretId=ten_secret)
        chuoi_secret = phan_hoi.get("SecretString", "{}")
        return json.loads(chuoi_secret)
    except Exception:
        return {}


def tai_cau_hinh(dung_aws_secrets: bool = False) -> CauHinhHeThong:
    """Tải cấu hình từ .env hoặc biến môi trường hệ thống."""
    load_dotenv()

    aws_region = os.getenv("AWS_REGION", "us-east-1")
    ten_secret_aws = os.getenv("AWS_SECRET_NAME", "weathercloud/api-keys")

    openweather_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    visual_crossing_key = os.getenv("VISUAL_CROSSING_API_KEY", "").strip()

    if dung_aws_secrets and (not openweather_key or not visual_crossing_key):
        du_lieu_secret = _lay_secret_tu_aws(ten_secret_aws, aws_region)
        if not openweather_key:
            openweather_key = str(du_lieu_secret.get("OPENWEATHER_API_KEY", "")).strip()
        if not visual_crossing_key:
            visual_crossing_key = str(du_lieu_secret.get("VISUAL_CROSSING_API_KEY", "")).strip()

    return CauHinhHeThong(
        ten_du_an=os.getenv("PROJECT_NAME", "WeatherCloud-Analytics"),
        aws_region=aws_region,
        dia_diem=os.getenv("LOCATION_NAME", "Ho Chi Minh City"),
        vi_do=float(os.getenv("LATITUDE", "10.8231")),
        kinh_do=float(os.getenv("LONGITUDE", "106.6297")),
        mui_gio_hien_thi=os.getenv("TIMEZONE", "Asia/Ho_Chi_Minh"),
        tan_suat_phut=int(os.getenv("INGESTION_INTERVAL_MINUTES", "60")),
        so_ngay_lich_su=int(os.getenv("BACKFILL_DAYS", "30")),
        s3_bucket=os.getenv("S3_BUCKET_NAME", "").strip(),
        ten_secret_aws=ten_secret_aws,
        glue_database=os.getenv("GLUE_DATABASE", "weathercloud_db"),
        athena_workgroup=os.getenv("ATHENA_WORKGROUP", "weathercloud-workgroup"),
        openweather_api_key=openweather_key,
        visual_crossing_api_key=visual_crossing_key,
    )

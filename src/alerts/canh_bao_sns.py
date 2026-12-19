"""Gửi cảnh báo lỗi thu thập và cảnh báo AQI cao qua Amazon SNS."""

import json
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


def kiem_tra_nguong_aqi(ban_ghi: dict[str, Any]) -> Optional[str]:
    """Kiểm tra ngưỡng AQI cao theo đúng tiêu chuẩn của từng nguồn."""
    aqi = ban_ghi.get("aqi")
    tieu_chuan = ban_ghi.get("tieu_chuan_aqi")
    if aqi is None:
        return None

    if tieu_chuan == "openweather_1_5" and aqi >= 4:
        return f"Cảnh báo AQI OpenWeather cao: {aqi}/5 (PM2.5={ban_ghi.get('pm2_5')} ug/m3)"
    if tieu_chuan == "european_aqi" and aqi >= 80:
        return f"Cảnh báo European AQI cao: {aqi} (PM2.5={ban_ghi.get('pm2_5')} ug/m3)"
    if tieu_chuan == "us_aqi" and aqi >= 101:
        return f"Cảnh báo US AQI cao: {aqi} (PM2.5={ban_ghi.get('pm2_5')} ug/m3)"
    return None


def gui_canh_bao_sns(
    sns_client: Any,
    topic_arn: str,
    tieu_de: str,
    noi_dung: dict[str, Any] | str,
) -> Optional[str]:
    """Gửi thông điệp cảnh báo tới Amazon SNS Topic."""
    if not topic_arn:
        logger.warning("Chưa cấu hình SNS_TOPIC_ARN, bỏ qua gửi cảnh báo: %s", tieu_de)
        return None

    thong_diep = noi_dung if isinstance(noi_dung, str) else json.dumps(noi_dung, ensure_ascii=False, indent=2)
    ph = sns_client.publish(
        TopicArn=topic_arn,
        Subject=tieu_de[:100],
        Message=thong_diep,
    )
    return ph.get("MessageId")

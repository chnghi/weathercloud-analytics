"""Giám sát dữ liệu cũ theo từng nguồn, lỗi API từng phần, AQI cao và gửi cảnh báo SNS/DLQ."""

import json
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any

import boto3

from src.alerts.canh_bao_sns import gui_canh_bao_sns, kiem_tra_nguong_aqi

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

CAC_NGUON_MAC_DINH = ("open_meteo", "openweather", "visual_crossing")


def kiem_tra_du_lieu_cu(ds_thoi_gian_utc: list[str], nguong_phut: int = 90) -> bool:
    """Trả về True nếu không có dữ liệu hoặc bản ghi mới nhất cũ hơn ngưỡng phút."""
    cac_moc: list[datetime] = []
    for tg in ds_thoi_gian_utc:
        try:
            cac_moc.append(datetime.fromisoformat(tg.replace("Z", "+00:00")))
        except (ValueError, AttributeError):
            continue

    if not cac_moc:
        return True

    moc_moi_nhat = max(cac_moc)
    return (datetime.now(timezone.utc) - moc_moi_nhat) > timedelta(minutes=nguong_phut)


def _tinh_chi_so_du_lieu(
    ds_khong_khi: list[dict[str, Any]],
    thong_ke_dq: dict[str, Any],
    cac_loi_nguon: list[dict[str, Any]],
) -> tuple[float, float, float, float, float]:
    """Tính số nguồn thành công/lỗi, số bản ghi hợp lệ/quarantine và tỷ lệ hợp lệ."""
    so_nguon_loi = len({str(x.get("nguon", "khac")) for x in cac_loi_nguon})
    so_nguon_thanh_cong = max(0, len(CAC_NGUON_MAC_DINH) - so_nguon_loi)

    so_hop_le = float(thong_ke_dq.get("hop_le", len(ds_khong_khi)))
    so_quarantine = float(thong_ke_dq.get("quarantine", 0))
    if "ty_le_hop_le" in thong_ke_dq:
        ty_le_hop_le = float(thong_ke_dq["ty_le_hop_le"])
    else:
        tong = so_hop_le + so_quarantine
        if tong > 0:
            ty_le_hop_le = round((so_hop_le / tong) * 100.0, 2)
        else:
            ty_le_hop_le = 0.0 if so_nguon_loi > 0 else 100.0

    return float(so_nguon_thanh_cong), float(so_nguon_loi), so_hop_le, so_quarantine, ty_le_hop_le


def _gui_metric_cloudwatch(
    cw_client: Any,
    thanh_cong_toan_phan: bool,
    cac_loi_nguon: list[dict[str, Any]],
    ds_khong_khi: list[dict[str, Any]],
    thong_ke_dq: dict[str, Any],
    ds_nguon_cu: list[str],
) -> None:
    """Gửi bộ Custom Metrics pipeline, chất lượng dữ liệu và Stale Data lên CloudWatch."""
    so_thanh_cong, so_loi, so_hop_le, so_quarantine, ty_le_hop_le = _tinh_chi_so_du_lieu(
        ds_khong_khi, thong_ke_dq, cac_loi_nguon
    )

    metrics: list[dict[str, Any]] = [
        {"MetricName": "ThanhCongToanPhan", "Value": 1.0 if thanh_cong_toan_phan else 0.0, "Unit": "Count"},
        {"MetricName": "ThanhCongMotPhan", "Value": 0.0 if thanh_cong_toan_phan else 1.0, "Unit": "Count"},
        {"MetricName": "SoNguonThanhCong", "Value": so_thanh_cong, "Unit": "Count"},
        {"MetricName": "SoNguonLoi", "Value": so_loi, "Unit": "Count"},
        {"MetricName": "SoBanGhiHopLe", "Value": so_hop_le, "Unit": "Count"},
        {"MetricName": "SoBanGhiQuarantine", "Value": so_quarantine, "Unit": "Count"},
        {"MetricName": "TyLeDuLieuHopLe", "Value": ty_le_hop_le, "Unit": "Percent"},
        {"MetricName": "SoNguonDuLieuCu", "Value": float(len(ds_nguon_cu)), "Unit": "Count"},
    ]
    for nguon_loi in sorted({str(loi.get("nguon", "khac")) for loi in cac_loi_nguon}):
        metrics.append({
            "MetricName": "LoiTheoNguon",
            "Dimensions": [{"Name": "Nguon", "Value": nguon_loi}],
            "Value": 1.0,
            "Unit": "Count",
        })
    for nguon_cu in sorted(set(ds_nguon_cu)):
        metrics.append({
            "MetricName": "DuLieuCuTheoNguon",
            "Dimensions": [{"Name": "Nguon", "Value": nguon_cu}],
            "Value": 1.0,
            "Unit": "Count",
        })
    try:
        cw_client.put_metric_data(Namespace="WeatherCloud/Pipeline", MetricData=metrics)
    except Exception as err:
        logger.warning("Không thể gửi metric CloudWatch: %s", type(err).__name__)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda giám sát AQI cao, lỗi từng nguồn API và phát hiện dữ liệu cũ theo nguồn."""
    region = os.getenv("AWS_REGION", "us-east-1")
    topic_arn = os.getenv("SNS_TOPIC_ARN", "")
    dlq_url = os.getenv("SQS_DLQ_URL", "")

    sns_client = boto3.client("sns", region_name=region)
    sqs_client = boto3.client("sqs", region_name=region)
    cw_client = boto3.client("cloudwatch", region_name=region)

    ds_khong_khi = event.get("ban_ghi_khong_khi", [])
    moc_theo_nguon: dict[str, list[str]] = event.get("moc_theo_nguon", {})
    cac_loi_thu_thap: list[dict[str, Any]] = event.get("cac_loi_thu_thap", [])
    thong_ke_dq: dict[str, Any] = event.get("thong_ke_dq", {})

    canh_bao_da_gui: list[str] = []

    # 1. Xử lý lỗi từng nguồn API: đẩy vào SQS DLQ và cảnh báo SNS đúng nguồn lỗi
    if cac_loi_thu_thap:
        ten_cac_nguon_loi = ", ".join(sorted({str(x.get("nguon", "")) for x in cac_loi_thu_thap}))
        gui_canh_bao_sns(
            sns_client,
            topic_arn,
            f"[WeatherCloud] Lỗi thu thập nguồn: {ten_cac_nguon_loi}",
            {"cac_loi_thu_thap": cac_loi_thu_thap},
        )
        canh_bao_da_gui.append(f"LOI_NGUON:{ten_cac_nguon_loi}")

        if dlq_url:
            sqs_client.send_message(
                QueueUrl=dlq_url,
                MessageBody=json.dumps({"loai": "LOI_MOT_PHAN_API", "cac_loi": cac_loi_thu_thap}, ensure_ascii=False),
            )

    # 2. Stale Data Detection theo từng nguồn
    ds_nguon_cu: list[str] = []
    if moc_theo_nguon:
        for nguon in CAC_NGUON_MAC_DINH:
            if kiem_tra_du_lieu_cu(moc_theo_nguon.get(nguon, []), nguong_phut=90):
                ds_nguon_cu.append(nguon)
                gui_canh_bao_sns(
                    sns_client,
                    topic_arn,
                    f"[WeatherCloud] Dữ liệu cũ/thiếu - {nguon}",
                    f"Nguồn {nguon} không có dữ liệu mới hợp lệ trong 90 phút qua.",
                )
                canh_bao_da_gui.append(f"DU_LIEU_CU_{nguon}")
    else:
        ds_moc_tg = [bg["thoi_gian_utc"] for bg in ds_khong_khi if "thoi_gian_utc" in bg]
        if kiem_tra_du_lieu_cu(ds_moc_tg, nguong_phut=90):
            ds_nguon_cu.append("tong_hop")
            gui_canh_bao_sns(
                sns_client,
                topic_arn,
                "[WeatherCloud] Cảnh báo dữ liệu cũ",
                "Không có dữ liệu chất lượng không khí mới trong 90 phút qua.",
            )
            canh_bao_da_gui.append("DU_LIEU_CU")

    # 3. Đẩy bộ Custom Metrics lên CloudWatch
    _gui_metric_cloudwatch(
        cw_client,
        len(cac_loi_thu_thap) == 0,
        cac_loi_thu_thap,
        ds_khong_khi,
        thong_ke_dq,
        ds_nguon_cu,
    )

    # 3. Cảnh báo AQI cao theo đúng tiêu chuẩn
    for bg in ds_khong_khi:
        thong_bao_aqi = kiem_tra_nguong_aqi(bg)
        if thong_bao_aqi:
            gui_canh_bao_sns(
                sns_client,
                topic_arn,
                f"[WeatherCloud] Cảnh báo AQI cao - {bg.get('nguon')}",
                {"thong_bao": thong_bao_aqi, "thoi_gian_utc": bg.get("thoi_gian_utc")},
            )
            canh_bao_da_gui.append(f"AQI_CAO_{bg.get('nguon')}")

    return {
        "trang_thai": "thanh_cong_mot_phan" if cac_loi_thu_thap else "thanh_cong_toan_phan",
        "so_canh_bao": len(canh_bao_da_gui),
        "chi_tiet": canh_bao_da_gui,
    }

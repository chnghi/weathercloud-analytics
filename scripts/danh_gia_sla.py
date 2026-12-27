"""Công cụ tổng hợp và tính toán các chỉ số SLA từ dữ liệu execution thực tế (offline/read-only)."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median
from typing import Any


CHU_KY_MUC_TIEU_GIAY = 3600.0


def chuan_hoa_moc_utc(gia_tri: Any) -> datetime | None:
    """Chuyển chuỗi ISO 8601 (UTC hoặc có offset) sang datetime UTC."""
    if not gia_tri or not isinstance(gia_tri, str):
        return None
    try:
        dt = datetime.fromisoformat(gia_tri.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _tong_hop_so(ds: list[float]) -> dict[str, float | None]:
    if not ds:
        return {"min": None, "max": None, "mean": None, "median": None}
    return {
        "min": round(min(ds), 3),
        "max": round(max(ds), 3),
        "mean": round(mean(ds), 3),
        "median": round(median(ds), 3),
    }


def _ty_le(tu: float, mau: float) -> float | None:
    if mau <= 0:
        return None
    return round((tu / mau) * 100.0, 2)


def tinh_chi_so_sla(
    executions: list[dict[str, Any]],
    nguon_du_kien_moi_chu_ky: int = 3,
    ban_ghi_du_kien_moi_chu_ky: int = 4,
    nguong_freshness_phut: float = 90.0,
) -> dict[str, Any]:
    """Tính toàn bộ chỉ số SLA từ danh sách execution đã chuẩn hóa."""
    tu_dong: list[dict[str, Any]] = []
    so_thu_cong = 0
    da_thay_id: set[str] = set()
    so_trung_lap_exec = 0

    for ex in executions:
        if ex.get("trigger_source") != "aws.events" or ex.get("loai_kich_hoat") == "thu_cong":
            so_thu_cong += 1
            continue
        khoa = str(ex.get("event_id") or ex.get("execution_id") or "")
        if khoa and khoa in da_thay_id:
            so_trung_lap_exec += 1
            continue
        if khoa:
            da_thay_id.add(khoa)
        tu_dong.append(ex)

    tong_exec = len(tu_dong)
    so_succeeded = sum(1 for x in tu_dong if x.get("status") == "SUCCEEDED")
    so_full_ok = sum(
        1
        for x in tu_dong
        if x.get("status") == "SUCCEEDED" and x.get("pipeline_status") == "thanh_cong_toan_phan"
    )

    tong_nguon_ok = sum(int(x.get("api_sources_succeeded") or 0) for x in tu_dong)
    tong_nguon_du_kien = tong_exec * nguon_du_kien_moi_chu_ky

    tong_ban_ghi_thu = sum(int(x.get("records_collected") or 0) for x in tu_dong)
    tong_ban_ghi_du_kien = tong_exec * ban_ghi_du_kien_moi_chu_ky

    tong_hop_le = sum(int(x.get("records_valid") or 0) for x in tu_dong)
    tong_quarantine = sum(int(x.get("records_quarantine") or 0) for x in tu_dong)
    tong_dq_mau = tong_hop_le + tong_quarantine

    ds_trigger_delay: list[float] = []
    ds_duration: list[float] = []
    ds_e2e_latency: list[float] = []
    ds_event_times: list[datetime] = []
    ds_freshness_phut: list[float] = []
    so_nguon_stale = 0

    for x in tu_dong:
        ev_dt = chuan_hoa_moc_utc(x.get("event_time_utc"))
        st_dt = chuan_hoa_moc_utc(x.get("start_time"))
        en_dt = chuan_hoa_moc_utc(x.get("end_time"))

        if ev_dt is not None:
            ds_event_times.append(ev_dt)
        if ev_dt is not None and st_dt is not None:
            ds_trigger_delay.append((st_dt - ev_dt).total_seconds())
        if st_dt is not None and en_dt is not None:
            ds_duration.append((en_dt - st_dt).total_seconds())
        if ev_dt is not None and en_dt is not None:
            ds_e2e_latency.append((en_dt - ev_dt).total_seconds())

        ref_dt = chuan_hoa_moc_utc(x.get("monitoring_time")) or en_dt
        if ref_dt is not None:
            for obs_iso in x.get("observation_timestamps_utc", []):
                obs_dt = chuan_hoa_moc_utc(obs_iso)
                if obs_dt is not None:
                    tuoi_phut = (ref_dt - obs_dt).total_seconds() / 60.0
                    ds_freshness_phut.append(tuoi_phut)
                    if tuoi_phut > nguong_freshness_phut:
                        so_nguon_stale += 1

    ds_event_times.sort()
    intervals = [
        round((ds_event_times[i] - ds_event_times[i - 1]).total_seconds(), 3)
        for i in range(1, len(ds_event_times))
    ]
    jitters = [round(iv - CHU_KY_MUC_TIEU_GIAY, 3) for iv in intervals]

    return {
        "sample_size": tong_exec,
        "manual_executions_excluded": so_thu_cong,
        "duplicate_executions_excluded": so_trung_lap_exec,
        "execution_success_rate_pct": _ty_le(so_succeeded, tong_exec),
        "full_pipeline_success_rate_pct": _ty_le(so_full_ok, tong_exec),
        "api_source_success_rate_pct": _ty_le(tong_nguon_ok, tong_nguon_du_kien),
        "data_completeness_rate_pct": _ty_le(tong_ban_ghi_thu, tong_ban_ghi_du_kien),
        "data_quality_rate_pct": _ty_le(tong_hop_le, tong_dq_mau),
        "totals": {
            "executions_succeeded": so_succeeded,
            "executions_full_success": so_full_ok,
            "api_sources_succeeded": tong_nguon_ok,
            "api_sources_expected": tong_nguon_du_kien,
            "records_collected": tong_ban_ghi_thu,
            "records_expected": tong_ban_ghi_du_kien,
            "records_valid": tong_hop_le,
            "records_quarantine": tong_quarantine,
        },
        "trigger_delay_seconds": _tong_hop_so(ds_trigger_delay),
        "execution_duration_seconds": _tong_hop_so(ds_duration),
        "end_to_end_latency_seconds": _tong_hop_so(ds_e2e_latency),
        "schedule_interval_seconds": {
            "intervals": intervals,
            "jitters_from_3600s": jitters,
            "mean": round(mean(intervals), 3) if intervals else None,
        },
        "data_freshness_minutes": {
            **_tong_hop_so(ds_freshness_phut),
            "stale_count": so_nguon_stale,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Tính toán chỉ số SLA từ dữ liệu execution thực tế.")
    parser.add_argument("--input", type=Path, default=Path("docs/metrics/week4-sla-results.json"))
    args = parser.parse_args()

    du_lieu = json.loads(args.input.read_text(encoding="utf-8"))
    kq = tinh_chi_so_sla(du_lieu.get("executions", []))
    print(json.dumps(kq, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

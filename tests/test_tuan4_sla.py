"""Kiểm thử công cụ đánh giá SLA Tuần 4 (scripts/danh_gia_sla.py)."""

import json
from pathlib import Path

from scripts.danh_gia_sla import chuan_hoa_moc_utc, tinh_chi_so_sla


def _mau_3_chu_ky() -> list[dict]:
    return [
        {
            "event_id": "ev-1",
            "execution_id": "ex-1",
            "trigger_source": "aws.events",
            "event_time_utc": "2026-12-27T07:15:12Z",
            "start_time": "2026-12-27T14:15:20.462000+07:00",
            "end_time": "2026-12-27T14:15:28.656000+07:00",
            "status": "SUCCEEDED",
            "pipeline_status": "thanh_cong_toan_phan",
            "api_sources_succeeded": 3,
            "records_collected": 4,
            "records_valid": 4,
            "records_quarantine": 0,
            "observation_timestamps_utc": ["2026-12-27T07:15:00Z", "2026-12-27T06:30:00Z"],
        },
        {
            "event_id": "ev-2",
            "execution_id": "ex-2",
            "trigger_source": "aws.events",
            "event_time_utc": "2026-12-27T08:15:12Z",
            "start_time": "2026-12-27T15:15:20.536000+07:00",
            "end_time": "2026-12-27T15:15:28.950000+07:00",
            "status": "SUCCEEDED",
            "pipeline_status": "thanh_cong_toan_phan",
            "api_sources_succeeded": 3,
            "records_collected": 4,
            "records_valid": 4,
            "records_quarantine": 0,
            "observation_timestamps_utc": ["2026-12-27T08:15:00Z", "2026-12-27T07:30:00Z"],
        },
        {
            "event_id": "ev-3",
            "execution_id": "ex-3",
            "trigger_source": "aws.events",
            "event_time_utc": "2026-12-27T09:15:12Z",
            "start_time": "2026-12-27T16:15:20.537000+07:00",
            "end_time": "2026-12-27T16:15:28.837000+07:00",
            "status": "SUCCEEDED",
            "pipeline_status": "thanh_cong_toan_phan",
            "api_sources_succeeded": 3,
            "records_collected": 4,
            "records_valid": 4,
            "records_quarantine": 0,
            "observation_timestamps_utc": ["2026-12-27T09:15:00Z", "2026-12-27T08:30:00Z"],
        },
    ]


def test_tuan4_sla_01_tinh_toan_day_du_3_chu_ky():
    """Kiểm tra toàn bộ công thức SLA với dữ liệu 3 chu kỳ chuẩn hóa UTC và UTC+7."""
    kq = tinh_chi_so_sla(_mau_3_chu_ky())
    assert kq["sample_size"] == 3
    assert kq["execution_success_rate_pct"] == 100.0
    assert kq["full_pipeline_success_rate_pct"] == 100.0
    assert kq["api_source_success_rate_pct"] == 100.0
    assert kq["data_completeness_rate_pct"] == 100.0
    assert kq["data_quality_rate_pct"] == 100.0
    assert kq["trigger_delay_seconds"] == {"min": 8.462, "max": 8.537, "mean": 8.512, "median": 8.536}
    assert kq["execution_duration_seconds"] == {"min": 8.194, "max": 8.414, "mean": 8.303, "median": 8.3}
    assert kq["end_to_end_latency_seconds"] == {"min": 16.656, "max": 16.95, "mean": 16.814, "median": 16.837}
    assert kq["schedule_interval_seconds"] == {"intervals": [3600.0, 3600.0], "jitters_from_3600s": [0.0, 0.0], "mean": 3600.0}
    assert kq["data_freshness_minutes"]["stale_count"] == 0


def test_tuan4_sla_02_failed_mot_phan_trung_lap_va_thu_cong():
    """Kiểm tra loại execution thủ công, khử trùng Event ID, xử lý FAILED và thành công một phần."""
    ds = [
        {"event_id": "manual-1", "trigger_source": "manual", "status": "SUCCEEDED"},
        *_mau_3_chu_ky()[:1],
        *_mau_3_chu_ky()[:1],  # Trùng event_id ev-1
        {
            "event_id": "ev-fail",
            "execution_id": "ex-fail",
            "trigger_source": "aws.events",
            "event_time_utc": "2026-12-27T10:15:12Z",
            "start_time": "2026-12-27T10:15:20Z",
            "end_time": "2026-12-27T10:15:30Z",
            "status": "FAILED",
            "pipeline_status": "that_bai",
            "api_sources_succeeded": 0,
            "records_collected": 0,
            "records_valid": 0,
            "records_quarantine": 0,
        },
        {
            "event_id": "ev-partial",
            "execution_id": "ex-partial",
            "trigger_source": "aws.events",
            "event_time_utc": "2026-12-27T11:15:12Z",
            "start_time": "2026-12-27T11:15:20Z",
            "end_time": "2026-12-27T11:15:29Z",
            "status": "SUCCEEDED",
            "pipeline_status": "thanh_cong_mot_phan",
            "api_sources_succeeded": 2,
            "records_collected": 3,
            "records_valid": 2,
            "records_quarantine": 1,
        },
    ]
    kq = tinh_chi_so_sla(ds)
    assert kq["sample_size"] == 3
    assert kq["manual_executions_excluded"] == 1
    assert kq["duplicate_executions_excluded"] == 1
    assert kq["execution_success_rate_pct"] == 66.67
    assert kq["full_pipeline_success_rate_pct"] == 33.33
    assert kq["api_source_success_rate_pct"] == 55.56
    assert kq["data_completeness_rate_pct"] == 58.33
    assert kq["data_quality_rate_pct"] == 85.71


def test_tuan4_sla_03_du_lieu_rong_va_timestamp_loi():
    """Kiểm tra mẫu rỗng (mẫu số 0) và timestamp không hợp lệ."""
    rong = tinh_chi_so_sla([])
    assert rong["sample_size"] == 0
    assert rong["execution_success_rate_pct"] is None
    assert rong["data_quality_rate_pct"] is None

    assert chuan_hoa_moc_utc("khong-hop-le") is None
    assert chuan_hoa_moc_utc(None) is None
    kq_bad = tinh_chi_so_sla(
        [
            {"event_id": "x", "trigger_source": "aws.events", "event_time_utc": "bad", "status": "TIMED_OUT"},
            {
                "event_id": "x-stale",
                "trigger_source": "aws.events",
                "event_time_utc": "2026-12-27T10:15:12Z",
                "start_time": "2026-12-27T10:15:20Z",
                "end_time": "2026-12-27T10:15:28Z",
                "status": "ABORTED",
                "observation_timestamps_utc": ["2026-12-27T08:00:00Z"],
            },
        ]
    )
    assert kq_bad["sample_size"] == 2
    assert kq_bad["execution_success_rate_pct"] == 0.0
    assert kq_bad["data_freshness_minutes"]["stale_count"] == 1

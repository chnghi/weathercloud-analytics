"""Kiểm thử đơn vị cho module Benchmark Athena (tính median, giảm byte, parity và giới hạn ngân sách)."""

import json
import sys

import pytest

from scripts import benchmark_athena as ba


def test_ty_le_giam_byte_va_latency_va_baseline_0() -> None:
    assert ba.tinh_ty_le_giam_byte(0, 100) is None
    assert ba.tinh_ty_le_giam_byte(1000, 250) == 75.0
    assert ba.tinh_ty_le_cai_thien_latency(0, 500) is None
    # Trường hợp biến thể chậm hơn baseline -> âm
    assert ba.tinh_ty_le_cai_thien_latency(1000, 1200) == -20.0


def test_chi_phi_athena_va_ngan_sach() -> None:
    # Dưới 10 MB vẫn tính mức tối thiểu 10 MB khi SUCCEEDED
    min_cost = ba.uoc_tinh_chi_phi_athena_usd(500, "SUCCEEDED")
    assert min_cost == pytest.approx((10 * 1024 * 1024 / (1024**4)) * 5.0)
    assert ba.uoc_tinh_chi_phi_athena_usd(500, "FAILED") == 0.0

    ba.kiem_tra_ngan_sach(18, ngan_sach_toi_da_usd=0.10, gioi_han_select=30)
    with pytest.raises(ValueError):
        ba.kiem_tra_ngan_sach(31, ngan_sach_toi_da_usd=0.10, gioi_han_select=30)
    with pytest.raises(ValueError):
        ba.kiem_tra_ngan_sach(18, ngan_sach_toi_da_usd=0.0001, gioi_han_select=30)


def test_kiem_tra_parity_va_tong_hop_luot_do_co_loi() -> None:
    rows_a = [{"id_ban_ghi": "1"}, {"id_ban_ghi": "2"}]
    rows_b = [{"id_ban_ghi": "1"}, {"id_ban_ghi": "3"}]
    p_ok = ba.kiem_tra_parity(rows_a, [{"id_ban_ghi": "2"}, {"id_ban_ghi": "1"}])
    assert p_ok["is_parity_ok"] is True

    p_bad = ba.kiem_tra_parity(rows_a, rows_b)
    assert p_bad["is_parity_ok"] is False
    assert p_bad["missing_ids_count"] == 1
    assert p_bad["extra_ids_count"] == 1

    q1 = ba.trich_xuat_thong_so_query(
        {
            "QueryExecutionId": "q-1",
            "Status": {"State": "SUCCEEDED"},
            "Statistics": {
                "DataScannedInBytes": 1000,
                "EngineExecutionTimeInMillis": 400,
                "TotalExecutionTimeInMillis": 500,
                "ResultReuseInformation": {"ReusedPreviousResult": False},
            },
            "WorkGroup": "weathercloud-workgroup",
        }
    )
    q2 = ba.trich_xuat_thong_so_query(
        {
            "QueryExecutionId": "q-2",
            "Status": {"State": "SUCCEEDED"},
            "Statistics": {"DataScannedInBytes": 1200, "EngineExecutionTimeInMillis": 600, "TotalExecutionTimeInMillis": 700},
        }
    )
    q3_fail = ba.trich_xuat_thong_so_query({"QueryExecutionId": "q-3", "Status": {"State": "FAILED", "StateChangeReason": "Syntax"}})

    tong = ba.tong_hop_luot_do([q1, q2, q3_fail])
    assert tong["valid_runs"] == 2
    assert tong["failed_or_cancelled_runs"] == 1
    assert tong["data_scanned_bytes"]["median"] == 1100.0
    assert tong["engine_execution_time_ms"]["median"] == 500.0


def test_benchmark_athena_cli_plan_only(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["benchmark_athena.py", "--select-count", "18", "--max-budget-usd", "0.10"])
    assert ba.main() == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "PLAN_ONLY_READY"
    assert out["query_result_reuse_enabled"] is False


def test_chay_benchmark_live_mock_boto3(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    from unittest.mock import MagicMock
    import boto3

    mock_athena = MagicMock()
    mock_athena.start_query_execution.return_value = {"QueryExecutionId": "qid-mock"}
    mock_athena.get_query_execution.return_value = {
        "QueryExecution": {
            "QueryExecutionId": "qid-mock",
            "Status": {"State": "SUCCEEDED"},
            "Statistics": {
                "DataScannedInBytes": 6015,
                "EngineExecutionTimeInMillis": 500,
                "TotalExecutionTimeInMillis": 650,
                "ResultReuseInformation": {"ReusedPreviousResult": False},
            },
            "WorkGroup": "weathercloud-workgroup",
            "EngineVersion": {"EffectiveEngineVersion": "Athena engine version 3"},
        }
    }
    mock_sess = MagicMock()
    mock_sess.client.return_value = mock_athena
    monkeypatch.setattr(boto3, "Session", lambda **kw: mock_sess)

    kq = ba.chay_benchmark_live(results_dir=tmp_path)
    assert kq["total_runs"] == 18
    assert (tmp_path / "athena_benchmark_runs.csv").exists()
    assert mock_athena.start_query_execution.call_count == 18

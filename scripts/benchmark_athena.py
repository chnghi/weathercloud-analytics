"""Module thiết kế, tính toán thống kê, kiểm tra parity và chạy benchmark Amazon Athena có kiểm soát ngân sách."""

import argparse
import json
import math
import statistics
from pathlib import Path
from typing import Any, Optional

ATHENA_GIA_MOI_TB_USD = 5.0
ATHENA_MIN_BYTES_MOI_QUERY = 10 * 1024 * 1024  # 10 MB


def tinh_ty_le_giam_byte(baseline_bytes: float, variant_bytes: float) -> Optional[float]:
    """Tính % giảm dung lượng quét; trả về None nếu baseline bằng 0."""
    if baseline_bytes <= 0:
        return None
    return round(((baseline_bytes - variant_bytes) / baseline_bytes) * 100.0, 2)


def tinh_ty_le_cai_thien_latency(baseline_median_ms: float, variant_median_ms: float) -> Optional[float]:
    """Tính % thay đổi thời gian thực thi (âm nếu chậm hơn); trả về None nếu baseline <= 0."""
    if baseline_median_ms <= 0:
        return None
    return round(((baseline_median_ms - variant_median_ms) / baseline_median_ms) * 100.0, 2)


def uoc_tinh_chi_phi_athena_usd(data_scanned_bytes: int, trang_thai: str = "SUCCEEDED") -> float:
    """Ước tính chi phí một truy vấn Athena (us-east-1: $5/TB, tối thiểu 10 MB khi SUCCEEDED)."""
    if trang_thai != "SUCCEEDED":
        return 0.0
    billed_bytes = max(data_scanned_bytes, ATHENA_MIN_BYTES_MOI_QUERY)
    return (billed_bytes / (1024**4)) * ATHENA_GIA_MOI_TB_USD


def kiem_tra_parity(
    rows_a: list[dict[str, Any]],
    rows_b: list[dict[str, Any]],
    id_col: str = "id_ban_ghi",
) -> dict[str, Any]:
    """Kiểm tra tính tương đương dữ liệu (COUNT, COUNT DISTINCT, missing/extra IDs) giữa 2 tập kết quả."""
    ids_a = [r.get(id_col) for r in rows_a if r.get(id_col) is not None]
    ids_b = [r.get(id_col) for r in rows_b if r.get(id_col) is not None]
    set_a, set_b = set(ids_a), set(ids_b)
    missing = sorted(set_a - set_b)
    extra = sorted(set_b - set_a)
    return {
        "count_a": len(rows_a),
        "count_b": len(rows_b),
        "distinct_a": len(set_a),
        "distinct_b": len(set_b),
        "missing_ids_count": len(missing),
        "extra_ids_count": len(extra),
        "missing_ids_sample": missing[:10],
        "extra_ids_sample": extra[:10],
        "is_parity_ok": len(rows_a) == len(rows_b) and len(missing) == 0 and len(extra) == 0,
    }


def trich_xuat_thong_so_query(query_exec: dict[str, Any]) -> dict[str, Any]:
    """Trích xuất chỉ số chuẩn từ phản hồi GetQueryExecution (không tự suy ra 0 khi thiếu)."""
    status_obj = query_exec.get("Status", {})
    stats = query_exec.get("Statistics", {})
    reuse = stats.get("ResultReuseInformation", {})
    return {
        "query_execution_id": query_exec.get("QueryExecutionId"),
        "state": status_obj.get("State"),
        "reason": status_obj.get("StateChangeReason"),
        "data_scanned_bytes": stats.get("DataScannedInBytes"),
        "engine_execution_time_ms": stats.get("EngineExecutionTimeInMillis"),
        "total_execution_time_ms": stats.get("TotalExecutionTimeInMillis"),
        "query_queue_time_ms": stats.get("QueryQueueTimeInMillis"),
        "query_planning_time_ms": stats.get("QueryPlanningTimeInMillis"),
        "service_processing_time_ms": stats.get("ServiceProcessingTimeInMillis"),
        "reused_previous_result": reuse.get("ReusedPreviousResult"),
        "workgroup": query_exec.get("WorkGroup"),
    }


def tong_hop_luot_do(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Tổng hợp thống kê Min/Max/Mean/Median/Std cho các lượt chạy SUCCEEDED; ghi nhận lượt lỗi/hủy."""
    hop_le = [r for r in runs if r.get("state") == "SUCCEEDED"]
    loi = [r for r in runs if r.get("state") != "SUCCEEDED"]

    def _tom_tat(vals: list[float]) -> dict[str, Any]:
        if not vals:
            return {"min": None, "max": None, "mean": None, "median": None, "std": None}
        return {
            "min": round(min(vals), 3),
            "max": round(max(vals), 3),
            "mean": round(statistics.mean(vals), 3),
            "median": round(statistics.median(vals), 3),
            "std": round(statistics.stdev(vals), 3) if len(vals) >= 2 else 0.0,
        }

    bytes_vals = [float(r["data_scanned_bytes"]) for r in hop_le if r.get("data_scanned_bytes") is not None]
    eng_vals = [float(r["engine_execution_time_ms"]) for r in hop_le if r.get("engine_execution_time_ms") is not None]
    tot_vals = [float(r["total_execution_time_ms"]) for r in hop_le if r.get("total_execution_time_ms") is not None]

    return {
        "valid_runs": len(hop_le),
        "failed_or_cancelled_runs": len(loi),
        "data_scanned_bytes": _tom_tat(bytes_vals),
        "engine_execution_time_ms": _tom_tat(eng_vals),
        "total_execution_time_ms": _tom_tat(tot_vals),
    }


def kiem_tra_ngan_sach(so_luot_select: int, ngan_sach_toi_da_usd: float = 0.10, gioi_han_select: int = 30) -> None:
    """Chặn thực thi nếu vượt giới hạn số lượt SELECT hoặc ngân sách tối đa."""
    if so_luot_select > gioi_han_select:
        raise ValueError(f"Vượt giới hạn số lượt SELECT ({so_luot_select} > {gioi_han_select}).")
    chi_phi_toi_thieu = so_luot_select * uoc_tinh_chi_phi_athena_usd(0, "SUCCEEDED")
    if chi_phi_toi_thieu > ngan_sach_toi_da_usd:
        raise ValueError(f"Chi phí tối thiểu ước tính (${chi_phi_toi_thieu:.4f}) vượt ngân sách (${ngan_sach_toi_da_usd:.2f}).")


def chay_benchmark_live(
    profile_name: str = "learnerlab",
    region_name: str = "us-east-1",
    workgroup: str = "weathercloud-workgroup",
    output_location: str = "s3://weathercloud-analytics-hcm-20261210/athena-results/benchmark/",
    sql_dir: Path = Path("docs/analytics/sql"),
    results_dir: Path = Path("docs/analytics/results"),
    max_budget_usd: float = 0.10,
) -> dict[str, Any]:
    """Thực thi 18 lượt Benchmark Athena (3 phương án x 2 workload x 3 lần) với QueryResultReuse=OFF."""
    import boto3
    import csv
    import time

    kiem_tra_ngan_sach(18, ngan_sach_toi_da_usd=max_budget_usd, gioi_han_select=30)
    session = boto3.Session(profile_name=profile_name, region_name=region_name)
    athena = session.client("athena")

    def _run_q(sql: str) -> dict[str, Any]:
        qid = athena.start_query_execution(
            QueryString=sql,
            WorkGroup=workgroup,
            ResultConfiguration={"OutputLocation": output_location},
            ResultReuseConfiguration={"ResultReuseByAgeConfiguration": {"Enabled": False}},
        )["QueryExecutionId"]
        while True:
            qe = athena.get_query_execution(QueryExecutionId=qid)["QueryExecution"]
            if qe["Status"]["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
                return qe
            time.sleep(0.5)

    tables = {
        "A_json_hive": "a_json_hive_khong_khi",
        "B_json_projection": "b_json_proj_khong_khi",
        "C_parquet_projection": "c_parquet_proj_khong_khi",
    }
    q1_tpl = (sql_dir / "q1_time_range_air_quality.sql").read_text(encoding="utf-8")
    q2_tpl = (sql_dir / "q2_air_quality_agg.sql").read_text(encoding="utf-8")
    workloads = {"Q1_time_range": q1_tpl, "Q2_air_quality_agg": q2_tpl}
    order_reps = [
        ["A_json_hive", "B_json_projection", "C_parquet_projection"],
        ["B_json_projection", "C_parquet_projection", "A_json_hive"],
        ["C_parquet_projection", "A_json_hive", "B_json_projection"],
    ]

    raw_runs: list[dict[str, Any]] = []
    for w_name, tpl in workloads.items():
        for rep_idx, m_order in enumerate(order_reps, 1):
            for m in m_order:
                sql = "\n".join(ln for ln in tpl.splitlines() if not ln.strip().startswith("--")).replace("<TABLE_NAME>", tables[m]).strip()
                qe = _run_q(sql)
                info = trich_xuat_thong_so_query(qe)
                info["method"] = m
                info["workload"] = w_name
                info["repetition"] = rep_idx
                info["engine_version"] = qe.get("EngineVersion", {}).get("EffectiveEngineVersion")
                info["estimated_cost_usd"] = round(uoc_tinh_chi_phi_athena_usd(info["data_scanned_bytes"] or 0, info["state"] or ""), 8)
                raw_runs.append(info)

    results_dir.mkdir(parents=True, exist_ok=True)
    with (results_dir / "athena_benchmark_runs.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(raw_runs[0].keys()))
        w.writeheader()
        w.writerows(raw_runs)
    return {"total_runs": len(raw_runs), "runs": raw_runs}


def main() -> int:
    parser = argparse.ArgumentParser(description="Kế hoạch & thực thi Benchmark Athena (an toàn mặc định).")
    parser.add_argument("--select-count", type=int, default=18, help="Số lượt SELECT dự kiến (3 phương án x 2 workload x 3 lần).")
    parser.add_argument("--max-budget-usd", type=float, default=0.10)
    parser.add_argument("--execute-live", action="store_true", help="Chỉ chạy truy vấn AWS thật khi được truyền rõ ràng.")
    args = parser.parse_args()

    kiem_tra_ngan_sach(args.select_count, ngan_sach_toi_da_usd=args.max_budget_usd)
    if args.execute_live:
        kq = chay_benchmark_live(max_budget_usd=args.max_budget_usd)
        print(json.dumps({"status": "EXECUTED_LIVE", "total_runs": kq["total_runs"]}, ensure_ascii=False))
        return 0

    ke_hoach = {
        "status": "PLAN_ONLY_READY",
        "select_count": args.select_count,
        "min_estimated_athena_usd": round(args.select_count * uoc_tinh_chi_phi_athena_usd(0, "SUCCEEDED"), 6),
        "max_budget_usd": args.max_budget_usd,
        "query_result_reuse_enabled": False,
        "methods": ["A_json_hive", "B_json_projection", "C_parquet_projection"],
    }
    print(json.dumps(ke_hoach, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

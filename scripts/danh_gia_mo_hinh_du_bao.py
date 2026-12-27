"""Danh gia da mo hinh, Rolling-Origin Backtest va kiem dinh chong ro ri (Phien 8E)."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

THU_MUC_GOC = Path(__file__).resolve().parent.parent
if str(THU_MUC_GOC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_GOC))

from scripts.du_bao_chat_luong_khong_khi import (  # noqa: E402
    CAC_BIEN_MUC_TIEU,
    CAC_HORIZON,
    doc_chuoi_da_chuan_bi,
    du_bao_theo_ten,
    tao_du_bao_24h_tai_cutoff,
    tinh_chi_so,
    tinh_phan_vi,
)

THU_MUC_KET_QUA_MAC_DINH = Path("docs/forecasting/results")
PROTOCOL_MAC_DINH = Path("docs/forecasting/protocol.json")
CAC_COT_MUC_TIEU = ("pm2_5", "pm10", "aqi")
CAC_COT_THOI_TIET = ("nhiet_do_c", "do_am_phan_tram", "toc_do_gio_kmh")


def _tao_ban_sao_gay_nhieu(
    ban_ghi: list[dict[str, Any]],
    origin_idx: int,
    che_do: str,
    delta: float,
) -> list[dict[str, Any]]:
    """Tao ban sao va chi gay nhieu du lieu tuong lai (> origin_idx) theo che do."""
    ban_sao = [dict(r) for r in ban_ghi]
    if che_do == "target_only":
        cols = CAC_COT_MUC_TIEU
    elif che_do == "weather_only":
        cols = CAC_COT_THOI_TIET
    elif che_do == "both":
        cols = CAC_COT_MUC_TIEU + CAC_COT_THOI_TIET
    else:
        raise ValueError(f"Che do gay nhieu khong hop le: {che_do}")

    for i in range(origin_idx + 1, len(ban_sao)):
        for col in cols:
            if ban_sao[i].get(col) is not None:
                ban_sao[i][col] = float(ban_sao[i][col]) + delta
    return ban_sao


def chay_kiem_dinh_chong_ro_ri(
    ban_ghi: list[dict[str, Any]],
    protocol: dict[str, Any],
    origin_indices: list[int] | None = None,
    perturbation_delta: float = 500.0,
) -> dict[str, Any]:
    """Chung minh du bao bat bien khi gay nhieu rieng/dong thoi du lieu tuong lai."""
    if origin_indices is None:
        origin_indices = [479]
    tol = float(protocol.get("leakage_invariance_audit", {}).get("required_max_abs_diff", 1e-12))
    che_do_kiem_tra = ("target_only", "weather_only", "both")

    ket_qua_chi_tiet: list[dict[str, Any]] = []
    max_diff_toan_cuc = 0.0

    for origin_idx in origin_indices:
        for che_do in che_do_kiem_tra:
            ban_ghi_nhieu = _tao_ban_sao_gay_nhieu(ban_ghi, origin_idx, che_do, perturbation_delta)
            for m_cfg in protocol["models"]:
                model_id = m_cfg["id"]
                grid = m_cfg.get("hyperparameter_grid") or [{}]
                params = grid[-1]
                for target in CAC_BIEN_MUC_TIEU:
                    for h in CAC_HORIZON:
                        y_orig = du_bao_theo_ten(ban_ghi, target, origin_idx, h, model_id, params)
                        y_pert = du_bao_theo_ten(ban_ghi_nhieu, target, origin_idx, h, model_id, params)
                        diff = abs(y_orig - y_pert)
                        if diff > max_diff_toan_cuc:
                            max_diff_toan_cuc = diff
                        ket_qua_chi_tiet.append(
                            {
                                "origin_idx": origin_idx,
                                "mode": che_do,
                                "model_id": model_id,
                                "target": target,
                                "horizon": h,
                                "max_abs_diff": diff,
                                "passed": diff <= tol,
                            }
                        )

    return {
        "audit_name": "future_perturbation_leakage_invariance_multi_mode",
        "origin_indices": origin_indices,
        "modes_tested": list(che_do_kiem_tra),
        "weather_features_used_at_origin_only": list(CAC_COT_THOI_TIET),
        "perturbation_delta": perturbation_delta,
        "tolerance": tol,
        "total_checks": len(ket_qua_chi_tiet),
        "passed_checks": sum(1 for c in ket_qua_chi_tiet if c["passed"]),
        "max_abs_diff": max_diff_toan_cuc,
        "all_passed": all(c["passed"] for c in ket_qua_chi_tiet),
        "details": ket_qua_chi_tiet,
    }


def _chay_danh_gia_tren_origins(
    ban_ghi: list[dict[str, Any]],
    protocol: dict[str, Any],
    tuned_params: dict[str, dict[str, dict[str, Any]]],
    overall_best: dict[str, dict[str, Any]],
    residual_quantiles: dict[str, dict[str, dict[int, dict[str, float]]]],
    origins: list[int],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Chay backtest tren tap origins cho truoc (dung cho ca 6h rolling va 24h non-overlapping)."""
    pred_rows: list[dict[str, Any]] = []
    metric_rows: list[dict[str, Any]] = []
    horizon_rows: list[dict[str, Any]] = []
    pi_rows: list[dict[str, Any]] = []

    for target in CAC_BIEN_MUC_TIEU:
        for m_cfg in protocol["models"]:
            model_id = m_cfg["id"]
            model_name = m_cfg["name"]
            params = tuned_params[target][model_id]["params"]

            all_y_true: list[float] = []
            all_y_pred: list[float] = []
            all_y_pers: list[float] = []
            all_covered: list[int] = []
            all_widths: list[float] = []

            for h in CAC_HORIZON:
                h_true: list[float] = []
                h_pred: list[float] = []
                h_pers: list[float] = []
                h_cov: list[int] = []
                h_widths: list[float] = []
                q_info = residual_quantiles[target][model_id][h]

                for o_idx in origins:
                    y_t = float(ban_ghi[o_idx + h][target])
                    y_p = du_bao_theo_ten(ban_ghi, target, o_idx, h, model_id, params)
                    y_ps = du_bao_theo_ten(ban_ghi, target, o_idx, h, "persistence", {})
                    lo = max(0.0, y_p + q_info["q05"])
                    hi = max(lo, y_p + q_info["q95"])
                    covered = 1 if (lo <= y_t <= hi) else 0
                    width = hi - lo

                    h_true.append(y_t)
                    h_pred.append(y_p)
                    h_pers.append(y_ps)
                    h_cov.append(covered)
                    h_widths.append(width)

                    all_y_true.append(y_t)
                    all_y_pred.append(y_p)
                    all_y_pers.append(y_ps)
                    all_covered.append(covered)
                    all_widths.append(width)

                    pred_rows.append(
                        {
                            "target": target,
                            "model_id": model_id,
                            "origin_idx": o_idx,
                            "origin_utc": ban_ghi[o_idx]["thoi_gian_utc"],
                            "horizon_hours": h,
                            "target_utc": ban_ghi[o_idx + h]["thoi_gian_utc"],
                            "y_true": round(y_t, 4),
                            "y_pred": round(y_p, 4),
                            "lower_90": round(lo, 4),
                            "upper_90": round(hi, 4),
                            "covered_90": covered,
                            "abs_error": round(abs(y_t - y_p), 4),
                        }
                    )

                hm = tinh_chi_so(h_true, h_pred, h_pers)
                cov_pct = round(100.0 * sum(h_cov) / len(h_cov), 2)
                mean_w = round(sum(h_widths) / len(h_widths), 4)
                horizon_rows.append(
                    {
                        "target": target,
                        "model_id": model_id,
                        "model_name": model_name,
                        "horizon_hours": h,
                        "test_n": hm["n"],
                        "mae": hm["mae"],
                        "rmse": hm["rmse"],
                        "bias": hm["bias"],
                        "skill_vs_persistence_pct": hm["skill_vs_persistence_pct"],
                        "coverage_90_pct": cov_pct,
                    }
                )
                pi_rows.append(
                    {
                        "target": target,
                        "model_id": model_id,
                        "model_name": model_name,
                        "horizon_hours": h,
                        "nominal_coverage_pct": 90.0,
                        "empirical_coverage_pct": cov_pct,
                        "mean_interval_width": mean_w,
                        "sample_count": hm["n"],
                        "calibration_source": "validation_residuals_only",
                    }
                )

            om = tinh_chi_so(all_y_true, all_y_pred, all_y_pers)
            overall_cov = round(100.0 * sum(all_covered) / len(all_covered), 2)
            metric_rows.append(
                {
                    "target": target,
                    "model_id": model_id,
                    "model_name": model_name,
                    "params_json": json.dumps(params, sort_keys=True),
                    "test_n": om["n"],
                    "mae": om["mae"],
                    "rmse": om["rmse"],
                    "bias": om["bias"],
                    "skill_vs_persistence_pct": om["skill_vs_persistence_pct"],
                    "coverage_90_pct": overall_cov,
                    "mean_interval_width": round(sum(all_widths) / len(all_widths), 4),
                    "is_val_selected": 1 if overall_best[target]["model_id"] == model_id else 0,
                }
            )

    return pred_rows, metric_rows, horizon_rows, pi_rows


def danh_gia_toan_bo(
    prepared_path: Path,
    manifest_path: Path,
    protocol_path: Path,
    output_dir: Path,
) -> dict[str, Any]:
    """Chay validation tuning, held-out backtest (6h + 24h non-overlapping), leakage audit va sinh ket qua."""
    ban_ghi = doc_chuoi_da_chuan_bi(prepared_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))

    val_origins: list[int] = manifest["validation"]["origin_indices"]
    test_origins: list[int] = manifest["test"]["origin_indices"]
    non_overlapping_origins = [
        o for o in range(test_origins[0], test_origins[-1] + 1, 24)
    ]

    validation_rows: list[dict[str, Any]] = []
    tuned_params: dict[str, dict[str, dict[str, Any]]] = {t: {} for t in CAC_BIEN_MUC_TIEU}
    overall_best: dict[str, dict[str, Any]] = {}

    # 1. Validation tuning (khong cham tap test)
    for target in CAC_BIEN_MUC_TIEU:
        best_overall_score = (float("inf"), float("inf"))
        for m_cfg in protocol["models"]:
            model_id = m_cfg["id"]
            model_name = m_cfg["name"]
            grid = m_cfg.get("hyperparameter_grid") or [{}]

            best_model_score = (float("inf"), float("inf"))
            best_model_params: dict[str, Any] = {}

            for params in grid:
                y_true_all: list[float] = []
                y_pred_all: list[float] = []
                y_pers_all: list[float] = []
                for o_idx in val_origins:
                    for h in CAC_HORIZON:
                        y_true_all.append(float(ban_ghi[o_idx + h][target]))
                        y_pred_all.append(du_bao_theo_ten(ban_ghi, target, o_idx, h, model_id, params))
                        y_pers_all.append(du_bao_theo_ten(ban_ghi, target, o_idx, h, "persistence", {}))

                metrics = tinh_chi_so(y_true_all, y_pred_all, y_pers_all)
                score = (metrics["mae"], metrics["rmse"])
                validation_rows.append(
                    {
                        "target": target,
                        "model_id": model_id,
                        "model_name": model_name,
                        "params_json": json.dumps(params, sort_keys=True),
                        "val_n": metrics["n"],
                        "val_mae": metrics["mae"],
                        "val_rmse": metrics["rmse"],
                        "val_bias": metrics["bias"],
                        "val_skill_pct": metrics["skill_vs_persistence_pct"],
                    }
                )
                if score < best_model_score:
                    best_model_score = score
                    best_model_params = dict(params)

            tuned_params[target][model_id] = {
                "model_id": model_id,
                "model_name": model_name,
                "params": best_model_params,
                "val_mae": best_model_score[0],
                "val_rmse": best_model_score[1],
            }
            if best_model_score < best_overall_score:
                best_overall_score = best_model_score
                overall_best[target] = dict(tuned_params[target][model_id])

    # 2. Uoc luong quantile sai so 90% tren Validation cho tung (target, model_id, horizon)
    residual_quantiles: dict[str, dict[str, dict[int, dict[str, float]]]] = {t: {} for t in CAC_BIEN_MUC_TIEU}
    for target in CAC_BIEN_MUC_TIEU:
        for m_cfg in protocol["models"]:
            model_id = m_cfg["id"]
            params = tuned_params[target][model_id]["params"]
            residual_quantiles[target][model_id] = {}
            for h in CAC_HORIZON:
                residuals = [
                    float(ban_ghi[o_idx + h][target]) - du_bao_theo_ten(ban_ghi, target, o_idx, h, model_id, params)
                    for o_idx in val_origins
                ]
                residual_quantiles[target][model_id][h] = {
                    "q05": round(tinh_phan_vi(residuals, 0.05), 4),
                    "q95": round(tinh_phan_vi(residuals, 0.95), 4),
                }

    # 3. Held-Out Test (6h rolling + 24h non-overlapping sensitivity)
    pred_rows, backtest_metric_rows, horizon_metric_rows, pi_rows = _chay_danh_gia_tren_origins(
        ban_ghi, protocol, tuned_params, overall_best, residual_quantiles, test_origins
    )
    _, non_ov_metric_rows, non_ov_horizon_rows, _ = _chay_danh_gia_tren_origins(
        ban_ghi, protocol, tuned_params, overall_best, residual_quantiles, non_overlapping_origins
    )

    # 4. Leakage Invariance Audit (da che do, da goc thoi gian)
    audit_origins = sorted({val_origins[0], test_origins[0], test_origins[len(test_origins) // 2]})
    leakage_audit = chay_kiem_dinh_chong_ro_ri(ban_ghi, protocol, origin_indices=audit_origins)

    # 5. Forecast 24h tai cutoff cuoi cung (dung dung mo hinh Validation da chon)
    best_quantiles_for_cutoff = {
        target: residual_quantiles[target][overall_best[target]["model_id"]]
        for target in CAC_BIEN_MUC_TIEU
    }
    forecast_24h = tao_du_bao_24h_tai_cutoff(ban_ghi, overall_best, best_quantiles_for_cutoff)

    # 6. Ghi cac tep ket qua
    output_dir.mkdir(parents=True, exist_ok=True)
    _ghi_csv(output_dir / "validation_results.csv", validation_rows)
    _ghi_csv(output_dir / "backtest_predictions.csv", pred_rows)
    _ghi_csv(output_dir / "backtest_metrics.csv", backtest_metric_rows)
    _ghi_csv(output_dir / "horizon_metrics.csv", horizon_metric_rows)
    _ghi_csv(output_dir / "prediction_interval_metrics.csv", pi_rows)
    _ghi_csv(output_dir / "non_overlapping_backtest_metrics.csv", non_ov_metric_rows)
    _ghi_csv(output_dir / "non_overlapping_horizon_metrics.csv", non_ov_horizon_rows)

    val_selected_test_rows = [r for r in backtest_metric_rows if r["is_val_selected"] == 1]
    comparison = {
        "protocol_version": protocol["protocol_version"],
        "source": protocol["source"],
        "selected_models_by_validation": overall_best,
        "validation_selected_test_rows": val_selected_test_rows,
        "test_summary_rows": backtest_metric_rows,
        "horizon_summary_rows": horizon_metric_rows,
        "non_overlapping_sensitivity": {
            "num_windows": len(non_overlapping_origins),
            "origin_step_hours": 24,
            "origin_indices": non_overlapping_origins,
            "summary_rows": non_ov_metric_rows,
        },
        "leakage_audit_passed": leakage_audit["all_passed"],
        "leakage_total_checks": leakage_audit["total_checks"],
        "leakage_max_abs_diff": leakage_audit["max_abs_diff"],
    }
    _ghi_text_lf(
        output_dir / "model_comparison.json",
        json.dumps(comparison, indent=2, ensure_ascii=False) + "\n",
    )
    _ghi_text_lf(
        output_dir / "leakage_audit.json",
        json.dumps(leakage_audit, indent=2, ensure_ascii=False) + "\n",
    )
    _ghi_text_lf(
        output_dir / "forecast_24h.json",
        json.dumps(forecast_24h, indent=2, ensure_ascii=False) + "\n",
    )

    _ghi_sha256_manifest(output_dir)
    return comparison


def _ghi_text_lf(duong_dan: Path, noi_dung: str) -> None:
    """Ghi van ban UTF-8 voi line ending LF (\\n) nhat quan da nen tang."""
    with duong_dan.open("w", encoding="utf-8", newline="\n") as f:
        f.write(noi_dung)


def _ghi_csv(duong_dan: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with duong_dan.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _ghi_sha256_manifest(output_dir: Path) -> None:
    manifest_lines: list[str] = []
    for p in sorted(output_dir.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            manifest_lines.append(f"{digest}  {p.name}")
    _ghi_text_lf(output_dir / "SHA256SUMS.txt", "\n".join(manifest_lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Chay danh gia da mo hinh va backtest (offline).")
    parser.add_argument("--output-dir", type=Path, default=THU_MUC_KET_QUA_MAC_DINH)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL_MAC_DINH)
    args = parser.parse_args()

    res = danh_gia_toan_bo(
        args.output_dir / "prepared_series.json",
        args.output_dir / "window_manifest.json",
        args.protocol,
        args.output_dir,
    )
    print(
        json.dumps(
            {
                "status": "OK",
                "leakage_audit_passed": res["leakage_audit_passed"],
                "leakage_total_checks": res["leakage_total_checks"],
                "leakage_max_abs_diff": res["leakage_max_abs_diff"],
                "non_overlapping_windows": res["non_overlapping_sensitivity"]["num_windows"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()

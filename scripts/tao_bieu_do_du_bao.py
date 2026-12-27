"""Tao 4 bieu do SVG tuong phan cao cho ket qua du bao (Phien 8E - offline)."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

THU_MUC_KET_QUA_MAC_DINH = Path("docs/forecasting/results")
THU_MUC_BIEU_DO_MAC_DINH = Path("docs/forecasting/charts")

MAU_MO_HINH = {
    "persistence": "#94a3b8",
    "seasonal_naive_24h": "#f59e0b",
    "moving_average": "#38bdf8",
    "ses": "#a78bfa",
    "ridge_ar": "#10b981",
}


def _svg_header(width: int, height: int, title: str, subtitle: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{title}">\n'
        f'  <rect width="{width}" height="{height}" rx="12" fill="#0f172a"/>\n'
        f'  <text x="28" y="34" fill="#f8fafc" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="18" font-weight="700">{title}</text>\n'
        f'  <text x="28" y="56" fill="#94a3b8" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="12">{subtitle}</text>\n'
    )


def ve_bieu_do_so_sanh_mae(metrics_rows: list[dict[str, Any]], out_path: Path) -> None:
    """Bieu do 1: So sanh MAE Test tren 3 bien muc tieu cho 5 mo hinh."""
    w, h = 880, 420
    svg = [_svg_header(w, h, "Held-Out Test MAE Comparison (5 Models x 3 Targets)", "Lower MAE is better | Rolling-origin test: 240h (37 origins x 4 horizons = 148 evals/target)")]

    targets = [("pm2_5", "PM2.5 (ug/m3)"), ("pm10", "PM10 (ug/m3)"), ("aqi", "European AQI")]
    model_order = ["persistence", "seasonal_naive_24h", "moving_average", "ses", "ridge_ar"]
    model_labels = {
        "persistence": "Persistence",
        "seasonal_naive_24h": "Seasonal 24h",
        "moving_average": "Moving Avg",
        "ses": "SES",
        "ridge_ar": "Ridge AR",
    }

    lookup = {(r["target"], r["model_id"]): float(r["mae"]) for r in metrics_rows}
    max_mae = max(lookup.values(), default=16.0)
    y_max = max(16.0, float(int(max_mae) + 2))

    plot_x0, plot_y0, plot_w, plot_h = 70, 95, 770, 250
    for tick in range(0, int(y_max) + 1, 4):
        y = plot_y0 + plot_h - (tick / y_max) * plot_h
        svg.append(f'  <line x1="{plot_x0}" y1="{y:.1f}" x2="{plot_x0 + plot_w}" y2="{y:.1f}" stroke="#1e293b" stroke-width="1"/>')
        svg.append(f'  <text x="{plot_x0 - 10}" y="{y + 4:.1f}" text-anchor="end" fill="#94a3b8" font-family="Segoe UI, Arial, sans-serif" font-size="11">{tick}</text>')

    group_w = plot_w / len(targets)
    bar_w = 34
    gap = 8

    for g_idx, (t_key, t_label) in enumerate(targets):
        gx = plot_x0 + g_idx * group_w + 35
        svg.append(f'  <text x="{gx + 95}" y="{plot_y0 + plot_h + 24}" text-anchor="middle" fill="#e2e8f0" font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="600">{t_label}</text>')
        for m_idx, m_id in enumerate(model_order):
            val = lookup[(t_key, m_id)]
            bh = (val / y_max) * plot_h
            bx = gx + m_idx * (bar_w + gap)
            by = plot_y0 + plot_h - bh
            color = MAU_MO_HINH[m_id]
            svg.append(f'  <rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" rx="4" fill="{color}"/>')
            svg.append(f'  <text x="{bx + bar_w / 2:.1f}" y="{by - 6:.1f}" text-anchor="middle" fill="#f8fafc" font-family="Segoe UI, Arial, sans-serif" font-size="10" font-weight="600">{val:.2f}</text>')

    # Legend
    lx = 70
    for m_id in model_order:
        svg.append(f'  <rect x="{lx}" y="385" width="12" height="12" rx="3" fill="{MAU_MO_HINH[m_id]}"/>')
        svg.append(f'  <text x="{lx + 18}" y="395" fill="#cbd5e1" font-family="Segoe UI, Arial, sans-serif" font-size="12">{model_labels[m_id]}</text>')
        lx += 145

    svg.append("</svg>\n")
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(svg))


def ve_bieu_do_horizon_pm25(horizon_rows: list[dict[str, Any]], out_path: Path) -> None:
    """Bieu do 2: MAE theo horizon 1h, 6h, 12h, 24h cho PM2.5."""
    w, h = 880, 420
    svg = [_svg_header(w, h, "PM2.5 Error Profile by Forecast Horizon (Held-Out Test)", "MAE (ug/m3) across horizons 1h, 6h, 12h, 24h | Ridge AR beats all baselines at every horizon")]

    models = [
        ("persistence", "Persistence"),
        ("seasonal_naive_24h", "Seasonal Naive 24h"),
        ("moving_average", "Moving Average"),
        ("ses", "SES"),
        ("ridge_ar", "Ridge AR (Selected)"),
    ]
    horizons = [1, 6, 12, 24]
    lookup = {(r["model_id"], int(r["horizon_hours"])): float(r["mae"]) for r in horizon_rows if r["target"] == "pm2_5"}

    plot_x0, plot_y0, plot_w, plot_h = 75, 95, 760, 245
    y_max = 20.0

    for tick in range(0, 21, 5):
        y = plot_y0 + plot_h - (tick / y_max) * plot_h
        svg.append(f'  <line x1="{plot_x0}" y1="{y:.1f}" x2="{plot_x0 + plot_w}" y2="{y:.1f}" stroke="#1e293b" stroke-width="1"/>')
        svg.append(f'  <text x="{plot_x0 - 10}" y="{y + 4:.1f}" text-anchor="end" fill="#94a3b8" font-family="Segoe UI, Arial, sans-serif" font-size="11">{tick}</text>')

    x_pos = {hz: plot_x0 + i * (plot_w / (len(horizons) - 1)) for i, hz in enumerate(horizons)}
    for hz in horizons:
        svg.append(f'  <text x="{x_pos[hz]:.1f}" y="{plot_y0 + plot_h + 24}" text-anchor="middle" fill="#e2e8f0" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600">{hz}h</text>')

    for m_id, _ in models:
        pts = []
        for hz in horizons:
            val = lookup[(m_id, hz)]
            px = x_pos[hz]
            py = plot_y0 + plot_h - (val / y_max) * plot_h
            pts.append((px, py, val))
        poly = " ".join(f"{px:.1f},{py:.1f}" for px, py, _ in pts)
        stroke_w = "3.5" if m_id == "ridge_ar" else "2"
        svg.append(f'  <polyline fill="none" stroke="{MAU_MO_HINH[m_id]}" stroke-width="{stroke_w}" points="{poly}"/>')
        for px, py, val in pts:
            svg.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{MAU_MO_HINH[m_id]}" stroke="#0f172a" stroke-width="1.5"/>')
            if m_id in ("ridge_ar", "persistence"):
                dy = 16 if m_id == "ridge_ar" else -10
                svg.append(f'  <text x="{px:.1f}" y="{py + dy:.1f}" text-anchor="middle" fill="{MAU_MO_HINH[m_id]}" font-family="Segoe UI, Arial, sans-serif" font-size="10" font-weight="700">{val:.2f}</text>')

    lx = 70
    for m_id, label in models:
        svg.append(f'  <rect x="{lx}" y="385" width="12" height="12" rx="3" fill="{MAU_MO_HINH[m_id]}"/>')
        svg.append(f'  <text x="{lx + 18}" y="395" fill="#cbd5e1" font-family="Segoe UI, Arial, sans-serif" font-size="11.5">{label}</text>')
        lx += 155

    svg.append("</svg>\n")
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(svg))


def ve_bieu_do_du_bao_24h(forecast_data: dict[str, Any], out_path: Path) -> None:
    """Bieu do 3: Du bao PM2.5 24h tai cutoff 2026-12-08T23:00Z kem khoang tin cay 90%."""
    w, h = 880, 420
    pm25 = forecast_data["targets"]["pm2_5"]
    pts_data = pm25["forecast_points"]
    cutoff = forecast_data["cutoff_utc"]
    svg = [_svg_header(w, h, "24-Hour PM2.5 Forecast with 90% Prediction Interval", f"Model: {pm25['selected_model_name']} | Snapshot Cutoff: {cutoff} | Current: {pm25['current_value_at_cutoff']} ug/m3")]

    plot_x0, plot_y0, plot_w, plot_h = 75, 95, 760, 245
    max_u = max(p["upper_90"] for p in pts_data)
    y_max = max(50.0, float(int(max_u // 10 + 1) * 10))

    for tick in range(0, int(y_max) + 1, 20):
        y = plot_y0 + plot_h - (tick / y_max) * plot_h
        svg.append(f'  <line x1="{plot_x0}" y1="{y:.1f}" x2="{plot_x0 + plot_w}" y2="{y:.1f}" stroke="#1e293b" stroke-width="1"/>')
        svg.append(f'  <text x="{plot_x0 - 10}" y="{y + 4:.1f}" text-anchor="end" fill="#94a3b8" font-family="Segoe UI, Arial, sans-serif" font-size="11">{tick}</text>')

    def px(idx: int) -> float:
        return plot_x0 + (idx / (len(pts_data) - 1)) * plot_w

    def py(val: float) -> float:
        return plot_y0 + plot_h - (val / y_max) * plot_h

    upper_pts = [(px(i), py(p["upper_90"])) for i, p in enumerate(pts_data)]
    lower_pts = [(px(i), py(p["lower_90"])) for i, p in enumerate(pts_data)]
    poly_band = " ".join(f"{x:.1f},{y:.1f}" for x, y in upper_pts + list(reversed(lower_pts)))
    svg.append(f'  <polygon points="{poly_band}" fill="#10b981" fill-opacity="0.22"/>')

    pred_line = " ".join(f"{px(i):.1f},{py(p['predicted']):.1f}" for i, p in enumerate(pts_data))
    svg.append(f'  <polyline fill="none" stroke="#10b981" stroke-width="3" points="{pred_line}"/>')

    for i, p in enumerate(pts_data):
        if p["horizon_hours"] in (1, 6, 12, 18, 24):
            cx, cy = px(i), py(p["predicted"])
            svg.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.5" fill="#10b981" stroke="#0f172a" stroke-width="1.5"/>')
            svg.append(f'  <text x="{cx:.1f}" y="{cy - 10:.1f}" text-anchor="middle" fill="#f8fafc" font-family="Segoe UI, Arial, sans-serif" font-size="10.5" font-weight="600">{p["predicted"]:.1f}</text>')
            svg.append(f'  <text x="{cx:.1f}" y="{plot_y0 + plot_h + 22}" text-anchor="middle" fill="#e2e8f0" font-family="Segoe UI, Arial, sans-serif" font-size="11">+{p["horizon_hours"]}h</text>')

    svg.append('  <rect x="75" y="382" width="14" height="14" rx="3" fill="#10b981" fill-opacity="0.35"/>')
    svg.append('  <text x="95" y="393" fill="#cbd5e1" font-family="Segoe UI, Arial, sans-serif" font-size="12">90% Empirical Prediction Interval (Validation Residuals)</text>')
    svg.append('  <line x1="470" y1="389" x2="495" y2="389" stroke="#10b981" stroke-width="3"/>')
    svg.append('  <text x="503" y="393" fill="#cbd5e1" font-family="Segoe UI, Arial, sans-serif" font-size="12">Point Forecast (Ridge AR)</text>')

    svg.append("</svg>\n")
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(svg))


def ve_bieu_do_actual_vs_pred(pred_rows: list[dict[str, Any]], out_path: Path) -> None:
    """Bieu do 4: PM2.5 Thuc te vs Du bao Ridge AR (horizon 6h) tren tap Held-Out Test."""
    w, h = 880, 420
    rows = [r for r in pred_rows if r["target"] == "pm2_5" and r["model_id"] == "ridge_ar" and int(r["horizon_hours"]) == 6]
    svg = [_svg_header(w, h, "PM2.5 Held-Out Test: Actual vs Ridge AR Predicted (6h Horizon)", f"37 rolling origins across 10 held-out test days | Shaded band = 90% Prediction Interval")]

    plot_x0, plot_y0, plot_w, plot_h = 75, 95, 760, 245
    max_v = max(max(float(r["y_true"]), float(r["upper_90"])) for r in rows)
    y_max = max(60.0, float(int(max_v // 10 + 1) * 10))

    for tick in range(0, int(y_max) + 1, 20):
        y = plot_y0 + plot_h - (tick / y_max) * plot_h
        svg.append(f'  <line x1="{plot_x0}" y1="{y:.1f}" x2="{plot_x0 + plot_w}" y2="{y:.1f}" stroke="#1e293b" stroke-width="1"/>')
        svg.append(f'  <text x="{plot_x0 - 10}" y="{y + 4:.1f}" text-anchor="end" fill="#94a3b8" font-family="Segoe UI, Arial, sans-serif" font-size="11">{tick}</text>')

    def px(idx: int) -> float:
        return plot_x0 + (idx / max(1, len(rows) - 1)) * plot_w

    def py(val: float) -> float:
        return plot_y0 + plot_h - (val / y_max) * plot_h

    upper_pts = [(px(i), py(float(r["upper_90"]))) for i, r in enumerate(rows)]
    lower_pts = [(px(i), py(float(r["lower_90"]))) for i, r in enumerate(rows)]
    poly_band = " ".join(f"{x:.1f},{y:.1f}" for x, y in upper_pts + list(reversed(lower_pts)))
    svg.append(f'  <polygon points="{poly_band}" fill="#38bdf8" fill-opacity="0.16"/>')

    actual_line = " ".join(f"{px(i):.1f},{py(float(r['y_true'])):.1f}" for i, r in enumerate(rows))
    pred_line = " ".join(f"{px(i):.1f},{py(float(r['y_pred'])):.1f}" for i, r in enumerate(rows))
    svg.append(f'  <polyline fill="none" stroke="#f8fafc" stroke-width="2.2" points="{actual_line}"/>')
    svg.append(f'  <polyline fill="none" stroke="#10b981" stroke-width="2.5" stroke-dasharray="6,3" points="{pred_line}"/>')

    for idx in (0, 12, 24, len(rows) - 1):
        lbl = rows[idx]["target_utc"][5:16].replace("T", " ")
        svg.append(f'  <text x="{px(idx):.1f}" y="{plot_y0 + plot_h + 22}" text-anchor="middle" fill="#94a3b8" font-family="Segoe UI, Arial, sans-serif" font-size="10.5">{lbl}</text>')

    svg.append('  <line x1="75" y1="389" x2="100" y2="389" stroke="#f8fafc" stroke-width="2.5"/>')
    svg.append('  <text x="108" y="393" fill="#cbd5e1" font-family="Segoe UI, Arial, sans-serif" font-size="12">Actual PM2.5</text>')
    svg.append('  <line x1="230" y1="389" x2="255" y2="389" stroke="#10b981" stroke-width="2.5" stroke-dasharray="6,3"/>')
    svg.append('  <text x="263" y="393" fill="#cbd5e1" font-family="Segoe UI, Arial, sans-serif" font-size="12">Ridge AR Forecast (6h)</text>')
    svg.append('  <rect x="445" y="382" width="14" height="14" rx="3" fill="#38bdf8" fill-opacity="0.25"/>')
    svg.append('  <text x="465" y="393" fill="#cbd5e1" font-family="Segoe UI, Arial, sans-serif" font-size="12">90% Empirical PI</text>')

    svg.append("</svg>\n")
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(svg))


def tao_tat_ca_bieu_do(results_dir: Path, charts_dir: Path) -> list[Path]:
    """Doc ket qua CSV/JSON va tao 4 bieu do SVG."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    with (results_dir / "backtest_metrics.csv").open("r", encoding="utf-8") as f:
        metrics_rows = list(csv.DictReader(f))
    with (results_dir / "horizon_metrics.csv").open("r", encoding="utf-8") as f:
        horizon_rows = list(csv.DictReader(f))
    with (results_dir / "backtest_predictions.csv").open("r", encoding="utf-8") as f:
        pred_rows = list(csv.DictReader(f))
    forecast_data = json.loads((results_dir / "forecast_24h.json").read_text(encoding="utf-8"))

    paths = [
        charts_dir / "01-pm25-backtest-mae-comparison.svg",
        charts_dir / "02-horizon-error-profile.svg",
        charts_dir / "03-forecast-24h-with-pi.svg",
        charts_dir / "04-ridge-actual-vs-predicted-test.svg",
    ]
    ve_bieu_do_so_sanh_mae(metrics_rows, paths[0])
    ve_bieu_do_horizon_pm25(horizon_rows, paths[1])
    ve_bieu_do_du_bao_24h(forecast_data, paths[2])
    ve_bieu_do_actual_vs_pred(pred_rows, paths[3])
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Tao bieu do SVG du bao chat luong khong khi.")
    parser.add_argument("--results-dir", type=Path, default=THU_MUC_KET_QUA_MAC_DINH)
    parser.add_argument("--charts-dir", type=Path, default=THU_MUC_BIEU_DO_MAC_DINH)
    args = parser.parse_args()
    paths = tao_tat_ca_bieu_do(args.results_dir, args.charts_dir)
    print(json.dumps({"status": "OK", "charts_created": [str(p).replace("\\", "/") for p in paths]}))


if __name__ == "__main__":
    main()

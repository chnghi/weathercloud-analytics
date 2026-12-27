"""Sinh biểu đồ SVG độ tương phản cao từ kết quả phân tích offline trong docs/analytics/results/."""

import csv
import json
from pathlib import Path


def _svg_wrap(width: int, height: int, title: str, subtitle: str, footer: str, body: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="background:#FFFFFF;font-family:Segoe UI,Arial,sans-serif;">
  <rect width="{width}" height="{height}" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1"/>
  <text x="32" y="38" font-size="20" font-weight="700" fill="#0F172A">{title}</text>
  <text x="32" y="60" font-size="13" fill="#334155">{subtitle}</text>
  {body}
  <text x="32" y="{height - 16}" font-size="11" fill="#475569">{footer}</text>
</svg>
"""


def tao_tat_ca_bieu_do(results_dir: Path, charts_dir: Path) -> list[Path]:
    charts_dir.mkdir(parents=True, exist_ok=True)
    dq = json.loads((results_dir / "data_quality_summary.json").read_text(encoding="utf-8"))
    corr = json.loads((results_dir / "correlation_results.json").read_text(encoding="utf-8"))
    comp = json.loads((results_dir / "api_comparison_results.json").read_text(encoding="utf-8"))
    anl = json.loads((results_dir / "analytics_summary.json").read_text(encoding="utf-8"))
    with (results_dir / "diurnal_cycle_vn.csv").open("r", encoding="utf-8") as f:
        diurnal = list(csv.DictReader(f))

    created: list[Path] = []

    # 1. Records by source & quality
    bars = []
    max_v = 800
    for idx, row in enumerate(dq["ma_tran_nguon"]):
        y = 100 + idx * 68
        val = row["so_ban_ghi"]
        w = int((val / max_v) * 480)
        label = f"{row['nguon']} ({row['loai_du_lieu']})"
        bars.append(f'<text x="32" y="{y + 22}" font-size="13" font-weight="600" fill="#0F172A">{label}</text>')
        bars.append(f'<rect x="280" y="{y + 4}" width="{w}" height="26" rx="4" fill="#1D4ED8"/>')
        bars.append(f'<text x="{290 + w}" y="{y + 22}" font-size="13" font-weight="700" fill="#0F172A">{val} bản ghi ({row["so_ngay_co_du_lieu"]} ngày)</text>')
    p1 = charts_dir / "01-records-by-source-and-quality.svg"
    p1.write_text(_svg_wrap(920, 400, "Phân bố Bản ghi Hợp lệ theo Nguồn API & Loại Dữ liệu", "Tổng: 2.872 bản ghi hợp lệ (0 trùng lặp) + 96 quarantine (24/luồng) | 2026-11-09 -> 2026-12-27 UTC", "Nguồn: docs/analytics/results/data_quality_summary.json", "\n  ".join(bars)), encoding="utf-8")
    created.append(p1)

    # 2. Diurnal Temp & PM2.5 (UTC+7)
    pts_t, pts_p, labels_h = [], [], []
    for i, r in enumerate(diurnal):
        x = 70 + i * 33
        t_val = float(r["mean_temp_c"])
        p_val = float(r["mean_pm25"])
        yt = 310 - int(((t_val - 24.0) / 11.0) * 190)
        yp = 310 - int(((p_val - 10.0) / 35.0) * 190)
        pts_t.append(f"{x},{yt}")
        pts_p.append(f"{x},{yp}")
        if i % 3 == 0:
            labels_h.append(f'<text x="{x - 8}" y="335" font-size="11" fill="#334155">{int(r["gio_vn"]):02d}h</text>')
    body2 = (
        '<line x1="65" y1="310" x2="860" y2="310" stroke="#64748B" stroke-width="1"/>'
        f'<polyline fill="none" stroke="#DC2626" stroke-width="3" points="{" ".join(pts_t)}"/>'
        f'<polyline fill="none" stroke="#0284C7" stroke-width="3" points="{" ".join(pts_p)}"/>'
        '<rect x="65" y="78" width="14" height="14" fill="#DC2626"/><text x="85" y="90" font-size="12" font-weight="600" fill="#0F172A">Nhiệt độ TB (°C, 24–35°C)</text>'
        '<rect x="280" y="78" width="14" height="14" fill="#0284C7"/><text x="300" y="90" font-size="12" font-weight="600" fill="#0F172A">PM2.5 TB (µg/m³, 10–45 µg/m³)</text>'
        + "\n".join(labels_h)
    )
    p2 = charts_dir / "02-diurnal-temp-pm25-vn.svg"
    p2.write_text(_svg_wrap(900, 380, "Chu kỳ Ngày (UTC+7): Nhiệt độ & PM2.5 (Open-Meteo, n=730)", "Trung bình theo từng khung giờ địa phương Asia/Ho_Chi_Minh (00h–23h)", "Nguồn: docs/analytics/results/diurnal_cycle_vn.csv", body2), encoding="utf-8")
    created.append(p2)

    # 3. Correlation chart (Pearson vs Spearman)
    corr_bars = []
    for idx, (k, v) in enumerate(corr.items()):
        y = 105 + idx * 54
        p_val = v["pearson"] or 0.0
        s_val = v["spearman"] or 0.0
        cx = 480
        pw = int(abs(p_val) * 240)
        px = cx if p_val >= 0 else cx - pw
        color = "#15803D" if p_val >= 0 else "#B91C1C"
        corr_bars.append(f'<text x="32" y="{y + 18}" font-size="13" font-weight="600" fill="#0F172A">{k} (n={v["n"]})</text>')
        corr_bars.append(f'<rect x="{px}" y="{y + 2}" width="{pw}" height="22" rx="3" fill="{color}"/>')
        corr_bars.append(f'<text x="740" y="{y + 18}" font-size="12" font-weight="700" fill="#0F172A">r={p_val:+.4f} | rho={s_val:+.4f}</text>')
    corr_bars.append('<line x1="480" y1="95" x2="480" y2="375" stroke="#475569" stroke-width="1.5"/>')
    p3 = charts_dir / "03-correlation-summary.svg"
    p3.write_text(_svg_wrap(920, 415, "Tương quan Khí tượng & Bụi mịn (Open-Meteo, n=730)", "Hệ số Pearson (r) và Spearman (rho) trên cặp giờ UTC đồng bộ; không suy diễn nhân quả", "Nguồn: docs/analytics/results/correlation_results.json", "\n  ".join(corr_bars)), encoding="utf-8")
    created.append(p3)

    # 4. API Source Comparison (Pearson)
    comp_items = [
        ("Thời tiết: Nhiệt độ (OM vs VC)", comp["thoi_tiet_open_meteo_vs_visual_crossing"][0]),
        ("Thời tiết: Độ ẩm (OM vs VC)", comp["thoi_tiet_open_meteo_vs_visual_crossing"][1]),
        ("Thời tiết: Tốc độ gió (OM vs VC)", comp["thoi_tiet_open_meteo_vs_visual_crossing"][2]),
        ("Không khí: PM2.5 (OM vs OW)", comp["khong_khi_open_meteo_vs_openweather"][0]),
        ("Không khí: PM10 (OM vs OW)", comp["khong_khi_open_meteo_vs_openweather"][1]),
    ]
    comp_bars = []
    for idx, (lbl, m) in enumerate(comp_items):
        y = 105 + idx * 54
        w = int((m["pearson"] or 0.0) * 320)
        comp_bars.append(f'<text x="32" y="{y + 18}" font-size="13" font-weight="600" fill="#0F172A">{lbl} (n={m["n"]})</text>')
        comp_bars.append(f'<rect x="330" y="{y + 2}" width="{w}" height="22" rx="3" fill="#0F766E"/>')
        comp_bars.append(f'<text x="{340 + w}" y="{y + 18}" font-size="12" font-weight="700" fill="#0F172A">r={m["pearson"]} | MAE={m["mae"]}</text>')
    p4 = charts_dir / "04-api-source-comparison.svg"
    p4.write_text(_svg_wrap(920, 410, "So sánh Độ tương đồng & Sai lệch giữa Các Nguồn API", "Ghép cặp theo giờ UTC cùng đơn vị đo; chỉ phản ánh mức chênh lệch giữa nguồn", "Nguồn: docs/analytics/results/api_comparison_results.json", "\n  ".join(comp_bars)), encoding="utf-8")
    created.append(p4)

    # 5. PM2.5 Distribution Open-Meteo vs OpenWeather
    pm_rows = [
        ("Open-Meteo PM2.5 (n=730)", anl["thong_ke_khong_khi"]["open_meteo"]["pm2_5"], "#1D4ED8"),
        ("OpenWeather PM2.5 (n=681)", anl["thong_ke_khong_khi"]["openweather"]["pm2_5"], "#7C3AED"),
    ]
    pm_body = []
    for idx, (lbl, st, col) in enumerate(pm_rows):
        y = 120 + idx * 95
        x_q1 = 260 + int((st["q1"] / 110.0) * 560)
        x_med = 260 + int((st["median"] / 110.0) * 560)
        x_q3 = 260 + int((st["q3"] / 110.0) * 560)
        x_p95 = 260 + int((st["p95"] / 110.0) * 560)
        pm_body.append(f'<text x="32" y="{y + 20}" font-size="13" font-weight="700" fill="#0F172A">{lbl}</text>')
        pm_body.append(f'<line x1="260" y1="{y + 16}" x2="{x_p95}" y2="{y + 16}" stroke="{col}" stroke-width="3"/>')
        pm_body.append(f'<rect x="{x_q1}" y="{y + 2}" width="{max(4, x_q3 - x_q1)}" height="28" rx="3" fill="{col}" fill-opacity="0.25" stroke="{col}" stroke-width="2"/>')
        pm_body.append(f'<line x1="{x_med}" y1="{y}" x2="{x_med}" y2="{y + 32}" stroke="#0F172A" stroke-width="3"/>')
        pm_body.append(f'<text x="260" y="{y + 52}" font-size="12" fill="#334155">Min={st["min"]} | Q1={st["q1"]} | Median={st["median"]} | Mean={st["mean"]} | Q3={st["q3"]} | P95={st["p95"]} | Max={st["max"]} µg/m³</text>')
    p5 = charts_dir / "05-pm25-distribution-by-source.svg"
    p5.write_text(_svg_wrap(920, 340, "Phân phối Nồng độ Bụi mịn PM2.5 (µg/m³) theo Nguồn", "Hiển thị Q1–Q3 (hộp), Median (vạch đậm) và P95; tách biệt hoàn toàn với thang AQI", "Nguồn: docs/analytics/results/analytics_summary.json", "\n  ".join(pm_body)), encoding="utf-8")
    created.append(p5)

    bench_path = results_dir / "athena_benchmark_summary.json"
    if bench_path.exists():
        bench = json.loads(bench_path.read_text(encoding="utf-8"))
        # 6. Athena Bytes Scanned (Q1 & Q2)
        b_bars = []
        row_idx = 0
        for w_lbl, w_key in [("Q1 (Partition 8d)", "Q1_time_range"), ("Q2 (Full Agg 2m)", "Q2_air_quality_agg")]:
            for m_lbl, m_key, col in [
                ("A: JSON Hive", "A_json_hive", "#64748B"),
                ("B: JSON Proj", "B_json_projection", "#0284C7"),
                ("C: Parquet Proj", "C_parquet_projection", "#15803D"),
            ]:
                y = 100 + row_idx * 44
                val = bench[w_key][m_key]["data_scanned_bytes"]["median"]
                red = bench[w_key][m_key]["byte_reduction_vs_A_pct"]
                w_px = max(6, int((val / 700000.0) * 420))
                b_bars.append(f'<text x="32" y="{y + 18}" font-size="12" font-weight="600" fill="#0F172A">{w_lbl} — {m_lbl}</text>')
                b_bars.append(f'<rect x="300" y="{y + 3}" width="{w_px}" height="22" rx="3" fill="{col}"/>')
                b_bars.append(f'<text x="{310 + w_px}" y="{y + 18}" font-size="12" font-weight="700" fill="#0F172A">{int(val):,} B ({red:+.2f}% vs A)</text>')
                row_idx += 1
        p6 = charts_dir / "06-athena-bytes-scanned.svg"
        p6.write_text(_svg_wrap(920, 410, "Athena Benchmark: Dung lượng Dữ liệu Quét (DataScannedInBytes)", "So sánh A (JSON Hive), B (JSON Projection) và C (Parquet Projection) — 3 lượt/phương án, Reuse=OFF", "Nguồn: docs/analytics/results/athena_benchmark_summary.json", "\n  ".join(b_bars)), encoding="utf-8")
        created.append(p6)

        # 7. Athena Median Engine & Total Time (ms)
        t_bars = []
        row_idx = 0
        for w_lbl, w_key in [("Q1", "Q1_time_range"), ("Q2", "Q2_air_quality_agg")]:
            for m_lbl, m_key in [("A: JSON Hive", "A_json_hive"), ("B: JSON Proj", "B_json_projection"), ("C: Parquet Proj", "C_parquet_projection")]:
                y = 100 + row_idx * 44
                eng = bench[w_key][m_key]["engine_execution_time_ms"]["median"]
                tot = bench[w_key][m_key]["total_execution_time_ms"]["median"]
                w_e = int((eng / 1100.0) * 380)
                w_t = int((tot / 1100.0) * 380)
                t_bars.append(f'<text x="32" y="{y + 18}" font-size="12" font-weight="600" fill="#0F172A">{w_lbl} — {m_lbl}</text>')
                t_bars.append(f'<rect x="260" y="{y + 1}" width="{w_t}" height="12" rx="2" fill="#94A3B8"/>')
                t_bars.append(f'<rect x="260" y="{y + 15}" width="{w_e}" height="12" rx="2" fill="#1D4ED8"/>')
                t_bars.append(f'<text x="{270 + max(w_t, w_e)}" y="{y + 18}" font-size="12" font-weight="700" fill="#0F172A">Engine={eng:.0f} ms | Total={tot:.0f} ms</text>')
                row_idx += 1
        t_bars.append('<rect x="260" y="72" width="12" height="12" fill="#1D4ED8"/><text x="278" y="82" font-size="11" fill="#0F172A">Median Engine Time (ms)</text>')
        t_bars.append('<rect x="450" y="72" width="12" height="12" fill="#94A3B8"/><text x="468" y="82" font-size="11" fill="#0F172A">Median Total Time (ms)</text>')
        p7 = charts_dir / "07-athena-latency-comparison.svg"
        p7.write_text(_svg_wrap(920, 410, "Athena Benchmark: Median Engine Time & Total Execution Time (ms)", "Thực nghiệm trực tiếp trên AWS Athena us-east-1 (weathercloud-workgroup, n=3 lượt/nhóm)", "Nguồn: docs/analytics/results/athena_benchmark_summary.json", "\n  ".join(t_bars)), encoding="utf-8")
        created.append(p7)

    return created


if __name__ == "__main__":
    paths = tao_tat_ca_bieu_do(Path("docs/analytics/results"), Path("docs/analytics/charts"))
    print("CHARTS_CREATED:", [p.name for p in paths])

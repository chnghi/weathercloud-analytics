const DUONG_DAN_DU_LIEU = "data/latest.json";
const NGUONG_DU_LIEU_CU_PHUT = 90;
const bieuDoHienTai = {};
let duLieuGoc = null;

function dinhDangGioVN(isoUtc) {
  if (!isoUtc) return "--";
  const d = new Date(isoUtc);
  if (Number.isNaN(d.getTime())) return "--";
  return new Intl.DateTimeFormat("vi-VN", {
    timeZone: "Asia/Ho_Chi_Minh",
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(d);
}

function locTheoThoiGian(ds, khoang) {
  if (!ds || ds.length === 0 || khoang === "all") return ds || [];
  const soGioMap = { "24h": 24, "7d": 24 * 7, "30d": 24 * 30 };
  const soGio = soGioMap[khoang] || 24 * 30;
  const mocMoiNhat = Math.max(...ds.map((item) => new Date(item.thoi_gian_utc).getTime()));
  const mocGioiHan = mocMoiNhat - soGio * 3600 * 1000;
  return ds.filter((item) => new Date(item.thoi_gian_utc).getTime() >= mocGioiHan);
}

function locTheoNguon(ds, nguonChon) {
  if (!ds || nguonChon === "all") return ds || [];
  return ds.filter((item) => item.nguon === nguonChon);
}

function dinhDangSo(val, soLe = 1) {
  return val === null || val === undefined ? "Chưa có dữ liệu" : Number(val).toFixed(soLe);
}

function kiemTraDuLieuCu(isoUtc) {
  if (!isoUtc) return true;
  const diffPhut = (Date.now() - new Date(isoUtc).getTime()) / 60000;
  return Number.isNaN(diffPhut) || diffPhut > NGUONG_DU_LIEU_CU_PHUT;
}

function capNhatKpi(dsThoiTiet, dsKhongKhi) {
  const ttMoi = dsThoiTiet.length > 0 ? dsThoiTiet[dsThoiTiet.length - 1] : null;
  const kkMoi = dsKhongKhi.length > 0 ? dsKhongKhi[dsKhongKhi.length - 1] : null;

  const nguonHienCo = [...new Set([...dsThoiTiet, ...dsKhongKhi].map((x) => x.nguon))];
  document.getElementById("kpi-dia-diem").textContent = (duLieuGoc && duLieuGoc.dia_diem) || "TP. Hồ Chí Minh";
  document.getElementById("kpi-nguon-du-lieu").textContent =
    nguonHienCo.length > 0 ? `Nguồn: ${nguonHienCo.join(", ")}` : "Nguồn: --";

  const mocMoiNhat = [ttMoi && ttMoi.thoi_gian_utc, kkMoi && kkMoi.thoi_gian_utc]
    .filter(Boolean)
    .sort()
    .pop();
  document.getElementById("kpi-quan-sat-luc").textContent = mocMoiNhat ? dinhDangGioVN(mocMoiNhat) : "--";
  document.getElementById("kpi-trang-thai-du-lieu").textContent = mocMoiNhat
    ? kiemTraDuLieuCu(mocMoiNhat)
      ? "Snapshot cũ (> 90 phút)"
      : "Dữ liệu mới"
    : "Chưa có dữ liệu";

  document.getElementById("kpi-nhiet-do").textContent = ttMoi ? dinhDangSo(ttMoi.nhiet_do_c) : "Chưa có dữ liệu";
  document.getElementById("kpi-do-am").textContent = ttMoi ? dinhDangSo(ttMoi.do_am_phan_tram, 0) : "Chưa có dữ liệu";
  document.getElementById("kpi-toc-do-gio").textContent = ttMoi ? dinhDangSo(ttMoi.toc_do_gio_kmh) : "Chưa có dữ liệu";

  if (kkMoi) {
    document.getElementById("kpi-aqi").textContent = kkMoi.aqi !== null && kkMoi.aqi !== undefined ? kkMoi.aqi : "Chưa có dữ liệu";
    document.getElementById("kpi-aqi-chuan").textContent = `${kkMoi.tieu_chuan_aqi} (${kkMoi.thang_aqi})`;
    const pm25 = kkMoi.pm2_5 !== null && kkMoi.pm2_5 !== undefined ? Number(kkMoi.pm2_5).toFixed(1) : "--";
    const pm10 = kkMoi.pm10 !== null && kkMoi.pm10 !== undefined ? Number(kkMoi.pm10).toFixed(1) : "--";
    document.getElementById("kpi-pm").textContent = `${pm25} / ${pm10}`;
  } else {
    document.getElementById("kpi-aqi").textContent = "Chưa có dữ liệu";
    document.getElementById("kpi-aqi-chuan").textContent = "Chưa có tiêu chuẩn";
    document.getElementById("kpi-pm").textContent = "Chưa có dữ liệu";
  }
}

function tinhThongKe(ds, truong, soLe = 1) {
  const giaTri = ds.map((x) => x[truong]).filter((v) => v !== null && v !== undefined && !Number.isNaN(Number(v)));
  if (giaTri.length === 0) return { tb: "--", max: "--", min: "--" };
  const tong = giaTri.reduce((a, b) => a + Number(b), 0);
  return {
    tb: (tong / giaTri.length).toFixed(soLe),
    max: Math.max(...giaTri).toFixed(soLe),
    min: Math.min(...giaTri).toFixed(soLe),
  };
}

function thoatHtml(chuoi) {
  return String(chuoi)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function capNhatBangThongKe(dsTT, dsKK) {
  const tbody = document.getElementById("bang-thong-ke-chi-so");
  if (dsTT.length === 0 && dsKK.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5">Chưa có dữ liệu để thống kê.</td></tr>';
    return;
  }
  const cacChiSo = [
    ["Nhiệt độ", "°C", tinhThongKe(dsTT, "nhiet_do_c", 1)],
    ["Độ ẩm", "%", tinhThongKe(dsTT, "do_am_phan_tram", 1)],
    ["Lượng mưa", "mm", tinhThongKe(dsTT, "luong_mua_mm", 2)],
    ["Tốc độ gió", "km/h", tinhThongKe(dsTT, "toc_do_gio_kmh", 1)],
    ["PM2.5", "µg/m³", tinhThongKe(dsKK, "pm2_5", 1)],
    ["PM10", "µg/m³", tinhThongKe(dsKK, "pm10", 1)],
  ];
  tbody.innerHTML = cacChiSo
    .map(([ten, dv, tk]) => `<tr><td>${thoatHtml(ten)}</td><td>${thoatHtml(dv)}</td><td>${thoatHtml(tk.tb)}</td><td>${thoatHtml(tk.max)}</td><td>${thoatHtml(tk.min)}</td></tr>`)
    .join("");
}

function veBieuDo(canvasId, nhan, dsSeries, tuyChonThem = {}) {
  if (bieuDoHienTai[canvasId]) {
    bieuDoHienTai[canvasId].destroy();
  }
  if (typeof Chart === "undefined") return;
  const ctx = document.getElementById(canvasId).getContext("2d");
  bieuDoHienTai[canvasId] = new Chart(ctx, {
    type: "line",
    data: { labels: nhan, datasets: dsSeries },
    options: {
      responsive: true,
      spanGaps: false,
      interaction: { mode: "index", intersect: false },
      scales: tuyChonThem.scales || { y: { beginAtZero: false } },
    },
  });
}

function layChuoiTheoMoc(ds, nguon, cacMocUtc, truong) {
  const banDo = new Map();
  for (const item of ds) {
    if (item.nguon === nguon) {
      banDo.set(item.thoi_gian_utc, item[truong]);
    }
  }
  return cacMocUtc.map((moc) => (banDo.has(moc) ? banDo.get(moc) : null));
}

function capNhatDoDayDu(dsTT, dsKK, cacMocTT, cacMocKK) {
  const tbody = document.getElementById("bang-do-day-du");
  const qMap = (duLieuGoc && duLieuGoc.thong_ke_quarantine) || {};
  const kyVongTT = cacMocTT.length;
  const kyVongKK = cacMocKK.length;

  const dem = (ds, nguon) => new Set(ds.filter((x) => x.nguon === nguon).map((x) => x.thoi_gian_utc.slice(0, 13))).size;
  const dong = (ten, soCo, kyVong, soQ) => {
    const tyLe = kyVong > 0 ? ((soCo / kyVong) * 100).toFixed(2) : "0.00";
    const thieu = Math.max(0, kyVong - soCo);
    return `<tr><td>${ten}</td><td>${kyVong}</td><td>${soCo}</td><td>${soQ}</td><td>${thieu}</td><td>${tyLe}%</td></tr>`;
  };

  if (kyVongTT === 0 && kyVongKK === 0) {
    tbody.innerHTML = '<tr><td colspan="6">Chưa có dữ liệu để thống kê.</td></tr>';
    return;
  }

  tbody.innerHTML = [
    dong("Open-Meteo (Thời tiết)", dem(dsTT, "open_meteo"), kyVongTT, qMap.open_meteo_thoi_tiet || 0),
    dong("Visual Crossing (Thời tiết)", dem(dsTT, "visual_crossing"), kyVongTT, qMap.visual_crossing_thoi_tiet || 0),
    dong("Open-Meteo (Không khí)", dem(dsKK, "open_meteo"), kyVongKK, qMap.open_meteo_chat_luong_khong_khi || 0),
    dong("OpenWeather (Không khí)", dem(dsKK, "openweather"), kyVongKK, qMap.openweather_chat_luong_khong_khi || 0),
  ].join("");
}

function hienThiDashboard() {
  if (!duLieuGoc) return;
  const khoang = document.getElementById("bo-loc-thoi-gian").value;
  const nguonChon = document.getElementById("bo-loc-nguon").value;

  const dsTTFull = locTheoThoiGian(duLieuGoc.thoi_tiet, khoang);
  const dsKKFull = locTheoThoiGian(duLieuGoc.chat_luong_khong_khi, khoang);
  const dsTT = locTheoNguon(dsTTFull, nguonChon);
  const dsKK = locTheoNguon(dsKKFull, nguonChon);

  capNhatKpi(dsTT, dsKK);
  capNhatBangThongKe(dsTT, dsKK);

  const cacMocTT = [...new Set(dsTTFull.map((x) => x.thoi_gian_utc))].sort();
  const nhanTT = cacMocTT.map((moc) => dinhDangGioVN(moc));

  const cacMocKK = [...new Set(dsKKFull.map((x) => x.thoi_gian_utc))].sort();
  const nhanKK = cacMocKK.map((moc) => dinhDangGioVN(moc));

  capNhatDoDayDu(dsTTFull, dsKKFull, cacMocTT, cacMocKK);

  const seriesNhiet = [];
  if (nguonChon === "all" || nguonChon === "open_meteo") {
    seriesNhiet.push({ label: "Open-Meteo (°C)", data: layChuoiTheoMoc(dsTT, "open_meteo", cacMocTT, "nhiet_do_c"), borderColor: "#1d6fd6", tension: 0.25 });
  }
  if (nguonChon === "all" || nguonChon === "visual_crossing") {
    seriesNhiet.push({ label: "Visual Crossing (°C)", data: layChuoiTheoMoc(dsTT, "visual_crossing", cacMocTT, "nhiet_do_c"), borderColor: "#0ea5e9", tension: 0.25 });
  }
  veBieuDo("bieu-do-nhiet-do", nhanTT, seriesNhiet);

  const nguonDoAm = nguonChon === "visual_crossing" ? "visual_crossing" : "open_meteo";
  const tenDoAm = nguonDoAm === "visual_crossing" ? "Visual Crossing" : "Open-Meteo";
  veBieuDo("bieu-do-do-am-gio", nhanTT, [
    { label: `Độ ẩm ${tenDoAm} (%)`, data: layChuoiTheoMoc(dsTT, nguonDoAm, cacMocTT, "do_am_phan_tram"), borderColor: "#2563eb", tension: 0.25 },
    { label: `Tốc độ gió ${tenDoAm} (km/h)`, data: layChuoiTheoMoc(dsTT, nguonDoAm, cacMocTT, "toc_do_gio_kmh"), borderColor: "#0284c7", tension: 0.25 },
  ]);

  const seriesBui = [];
  if (nguonChon === "all" || nguonChon === "open_meteo") {
    seriesBui.push({ label: "PM2.5 Open-Meteo (µg/m³)", data: layChuoiTheoMoc(dsKK, "open_meteo", cacMocKK, "pm2_5"), borderColor: "#1d6fd6", tension: 0.25 });
    seriesBui.push({ label: "PM10 Open-Meteo (µg/m³)", data: layChuoiTheoMoc(dsKK, "open_meteo", cacMocKK, "pm10"), borderColor: "#60a5fa", borderDash: [4, 4], tension: 0.25 });
  }
  if (nguonChon === "all" || nguonChon === "openweather") {
    seriesBui.push({ label: "PM2.5 OpenWeather (µg/m³)", data: layChuoiTheoMoc(dsKK, "openweather", cacMocKK, "pm2_5"), borderColor: "#0284c7", tension: 0.25 });
  }
  veBieuDo("bieu-do-bui-min", nhanKK, seriesBui);

  const seriesAqi = [];
  if (nguonChon === "all" || nguonChon === "open_meteo") {
    seriesAqi.push({ label: "Open-Meteo (European AQI)", data: layChuoiTheoMoc(dsKK, "open_meteo", cacMocKK, "aqi"), borderColor: "#1e40af", yAxisID: "y", tension: 0.25 });
  }
  if (nguonChon === "all" || nguonChon === "openweather") {
    seriesAqi.push({ label: "OpenWeather (Thang 1-5)", data: layChuoiTheoMoc(dsKK, "openweather", cacMocKK, "aqi"), borderColor: "#06b6d4", yAxisID: "y1", tension: 0.25 });
  }
  veBieuDo("bieu-do-aqi", nhanKK, seriesAqi, {
    scales: {
      y: { type: "linear", position: "left", title: { display: true, text: "European AQI (0–500)" } },
      y1: { type: "linear", position: "right", min: 1, max: 5, grid: { drawOnChartArea: false }, title: { display: true, text: "OpenWeather AQI (1–5)" } },
    },
  });
}

async function taiDuLieu() {
  const khungTT = document.getElementById("trang-thai-he-thong");
  const nhanTT = document.getElementById("nhan-trang-thai");
  const tgCapNhat = document.getElementById("thoi-gian-cap-nhat");
  const ghiChu = document.getElementById("ghi-chu-snapshot");

  khungTT.className = "thanh-trang-thai";
  nhanTT.textContent = "Đang tải snapshot dữ liệu...";

  try {
    const ph = await fetch(DUONG_DAN_DU_LIEU, { cache: "no-store" });
    if (!ph.ok) throw new Error(`HTTP ${ph.status}: Không tìm thấy tệp dữ liệu.`);
    duLieuGoc = await ph.json();

    const dsTT = Array.isArray(duLieuGoc.thoi_tiet) ? duLieuGoc.thoi_tiet : [];
    const dsKK = Array.isArray(duLieuGoc.chat_luong_khong_khi) ? duLieuGoc.chat_luong_khong_khi : [];
    if (dsTT.length === 0 && dsKK.length === 0) {
      khungTT.classList.add("trang-thai-cu");
      nhanTT.textContent = "Trạng thái: Snapshot hiện chưa có bản ghi thu thập thực tế.";
      tgCapNhat.textContent = "Xuất snapshot lúc: Chưa có";
      capNhatKpi([], []);
      capNhatBangThongKe([], []);
      capNhatDoDayDu([], [], [], []);
      return;
    }

    const meta = duLieuGoc.metadata || {};
    const mocCapNhat = meta.generated_at || duLieuGoc.cap_nhat_luc_utc;
    if (kiemTraDuLieuCu(mocCapNhat)) {
      khungTT.classList.add("trang-thai-cu");
    }

    nhanTT.textContent = `Snapshot S3: ${dsTT.length} bản ghi thời tiết, ${dsKK.length} bản ghi không khí (${meta.so_object_da_doc || "--"} objects).`;
    tgCapNhat.textContent = `Xuất snapshot lúc (giờ VN): ${dinhDangGioVN(mocCapNhat)}`;
    if (ghiChu && meta.source_bucket) {
      ghiChu.textContent = `Nguồn: S3 ${meta.source_bucket} (${(meta.source_prefixes || []).join(", ")}) — Khoảng dữ liệu UTC: ${meta.thoi_diem_quan_sat_som_nhat_utc || "--"} → ${meta.thoi_diem_quan_sat_gan_nhat_utc || "--"}. Lưu ý: Chỉ sử dụng bản ghi hợp lệ từ processed/, không suy ra tỷ lệ Data Quality 100% toàn pipeline.`;
    }
    hienThiDashboard();
  } catch (err) {
    khungTT.classList.add("trang-thai-loi");
    nhanTT.textContent = `Lỗi tải dữ liệu snapshot (${err.message}). Vui lòng chạy scripts/xuat_dashboard_tu_aws.py.`;
    tgCapNhat.textContent = "Xuất snapshot lúc: Lỗi";
    capNhatKpi([], []);
    capNhatBangThongKe([], []);
    capNhatDoDayDu([], [], [], []);
  }
}

document.getElementById("bo-loc-thoi-gian").addEventListener("change", hienThiDashboard);
document.getElementById("bo-loc-nguon").addEventListener("change", hienThiDashboard);
document.getElementById("nut-tai-lai").addEventListener("click", taiDuLieu);

async function taiMucAnalyticsVaBenchmark() {
  const tbBench = document.getElementById("bang-athena-benchmark");
  const tbCorr = document.getElementById("bang-tuong-quan-analytics");
  if (!tbBench || !tbCorr) return;
  try {
    const [resB, resC] = await Promise.all([
      fetch("../docs/analytics/results/athena_benchmark_summary.json", { cache: "no-store" }),
      fetch("../docs/analytics/results/correlation_results.json", { cache: "no-store" }),
    ]);
    if (resB.ok) {
      const bench = await resB.json();
      const rows = [];
      for (const [wKey, wTen] of [["Q1_time_range", "Q1 (Partition 8d)"], ["Q2_air_quality_agg", "Q2 (Full Agg 2m)"]]) {
        const wObj = bench[wKey] || {};
        for (const [mKey, mTen] of [["A_json_hive", "A: JSON Hive"], ["B_json_projection", "B: JSON Projection"], ["C_parquet_projection", "C: Parquet Projection"]]) {
          const item = wObj[mKey];
          if (!item) continue;
          rows.push(`<tr><td>${thoatHtml(wTen + " — " + mTen)}</td><td>${thoatHtml(Number(item.data_scanned_bytes.median).toLocaleString("en-US"))} B</td><td>${thoatHtml(item.byte_reduction_vs_A_pct)}%</td><td>${thoatHtml(item.engine_execution_time_ms.median)}</td><td>${thoatHtml(item.total_execution_time_ms.median)}</td><td>${thoatHtml(item.valid_runs)}/3</td></tr>`);
        }
      }
      tbBench.innerHTML = rows.join("") || '<tr><td colspan="6">Chưa có dữ liệu benchmark.</td></tr>';
    } else {
      tbBench.innerHTML = '<tr><td colspan="6">Chạy HTTP server ở thư mục gốc repo để xem kết quả Athena Benchmark.</td></tr>';
    }
    if (resC.ok) {
      const corr = await resC.json();
      tbCorr.innerHTML = Object.entries(corr)
        .map(([k, v]) => `<tr><td>${thoatHtml(k)}</td><td>${thoatHtml(v.n)}</td><td>${thoatHtml(v.pearson)}</td><td>${thoatHtml(v.spearman)}</td><td>${thoatHtml(v.ghi_chu || "")}</td></tr>`)
        .join("");
    }
  } catch (_err) {
    tbBench.innerHTML = '<tr><td colspan="6">Không tải được tệp kết quả benchmark cục bộ.</td></tr>';
  }
}

taiDuLieu();
taiMucAnalyticsVaBenchmark();
taiMucDuBaoChatLuongKhongKhi();

async function taiMucDuBaoChatLuongKhongKhi() {
  const bangVal = document.getElementById("bang-val-selected");
  const bangSoSanh = document.getElementById("bang-so-sanh-du-bao");
  const bangDuBao24h = document.getElementById("bang-du-bao-24h");
  if (!bangVal || !bangSoSanh || !bangDuBao24h) return;

  const renderRow = (r, badgeText) => `<tr>
    <td><code>${thoatHtml(r.target)}</code></td>
    <td>${thoatHtml(r.model_name)}${badgeText}</td>
    <td><code>${thoatHtml(r.params_json || "{}")}</code></td>
    <td>${Number(r.mae).toFixed(2)}</td>
    <td>${Number(r.rmse).toFixed(2)}</td>
    <td>${Number(r.skill_vs_persistence_pct).toFixed(2)}%</td>
    <td>${Number(r.coverage_90_pct).toFixed(2)}%</td>
  </tr>`;

  try {
    const [compResp, fcResp] = await Promise.all([
      fetch("../docs/forecasting/results/model_comparison.json", { cache: "no-store" }),
      fetch("../docs/forecasting/results/forecast_24h.json", { cache: "no-store" }),
    ]);
    if (compResp.ok) {
      const comp = await compResp.json();
      const valRows = comp.validation_selected_test_rows || [];
      bangVal.innerHTML = valRows.map((r) => renderRow(r, " <strong>(Val Selected)</strong>")).join("");
      const allRows = comp.test_summary_rows || [];
      bangSoSanh.innerHTML = allRows
        .map((r) => renderRow(r, r.is_val_selected ? " <strong>(Val Selected)</strong>" : ""))
        .join("");
    }
    if (fcResp.ok) {
      const fc = await fcResp.json();
      const targets = fc.targets || {};
      const order = ["pm2_5", "pm10", "aqi"];
      bangDuBao24h.innerHTML = order
        .filter((t) => targets[t])
        .map((t) => {
          const info = targets[t];
          const byH = {};
          (info.forecast_points || []).forEach((pt) => {
            byH[pt.horizon_hours] = pt;
          });
          const fmt = (h) => {
            const p = byH[h];
            if (!p) return "—";
            return `${Number(p.predicted).toFixed(1)} [${Number(p.lower_90).toFixed(1)}–${Number(p.upper_90).toFixed(1)}]`;
          };
          return `<tr>
            <td><code>${thoatHtml(t)}</code></td>
            <td>${thoatHtml(info.selected_model_name)}</td>
            <td>${Number(info.current_value_at_cutoff).toFixed(1)}</td>
            <td>${fmt(1)}</td>
            <td>${fmt(6)}</td>
            <td>${fmt(12)}</td>
            <td>${fmt(24)}</td>
          </tr>`;
        })
        .join("");
    }
  } catch (_err) {
    bangSoSanh.innerHTML = '<tr><td colspan="7">Không tải được dữ liệu đánh giá dự báo.</td></tr>';
    bangDuBao24h.innerHTML = '<tr><td colspan="7">Không tải được dữ liệu dự báo 24h.</td></tr>';
  }
}

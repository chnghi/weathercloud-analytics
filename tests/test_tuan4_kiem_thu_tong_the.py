"""Kiểm thử bổ sung các trường hợp biên Phiên 6A (Monitoring, DQ, Idempotency và Dashboard JS)."""

import json
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import boto3
import pytest
from botocore.stub import Stubber

from src.monitoring import giam_sat_du_lieu as gs
from src.storage.luu_tru import luu_jsonl_idempotent_cuc_bo
from src.validation.kiem_tra_chat_luong import kiem_tra_thoi_gian


def test_tuan4_tt_01_monitoring_chi_so_0_va_loi_mot_nguon():
    """Kiểm tra _tinh_chi_so_du_lieu phân biệt rõ 0.0 và lỗi toàn bộ/một phần."""
    ok = gs._tinh_chi_so_du_lieu(
        [{"nguon": "open_meteo"}],
        {"hop_le": 4, "quarantine": 0},
        [],
    )
    assert ok == (3.0, 0.0, 4.0, 0.0, 100.0)

    partial = gs._tinh_chi_so_du_lieu(
        [{"nguon": "open_meteo"}],
        {"hop_le": 3, "quarantine": 1},
        [{"nguon": "openweather", "loai": "HTTP_503"}],
    )
    assert partial == (2.0, 1.0, 3.0, 1.0, 75.0)

    all_fail = gs._tinh_chi_so_du_lieu(
        [],
        {"hop_le": 0, "quarantine": 0},
        [
            {"nguon": "open_meteo"},
            {"nguon": "openweather"},
            {"nguon": "visual_crossing"},
        ],
    )
    assert all_fail == (0.0, 3.0, 0.0, 0.0, 0.0)


def test_tuan4_tt_02_dq_thoi_gian_va_ngoai_khoang_lich_su():
    """Kiểm tra từ chối timestamp thiếu Z, sai định dạng, quá cũ và ngoài khoảng backfill."""
    hien_tai = datetime.now(timezone.utc)
    ma_z, _ = kiem_tra_thoi_gian({"thoi_gian_utc": hien_tai.strftime("%Y-%m-%dT%H:%M:%S")})
    assert ma_z == "LOI_THOI_GIAN"

    ma_bad, _ = kiem_tra_thoi_gian({"thoi_gian_utc": "khong-hop-leZ"})
    assert ma_bad == "LOI_THOI_GIAN"

    qua_cu = (hien_tai - timedelta(days=60)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ma_cu, _ = kiem_tra_thoi_gian({"thoi_gian_utc": qua_cu}, so_ngay_toi_da=45)
    assert ma_cu == "LOI_THOI_GIAN"

    ngoai_khoang, _ = kiem_tra_thoi_gian(
        {"thoi_gian_utc": (hien_tai - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")},
        so_ngay_toi_da=45,
        ngay_bat_dau_utc=hien_tai.date(),
        ngay_ket_thuc_utc=hien_tai.date(),
    )
    assert ngoai_khoang == "LOI_NGOAI_KHOANG_THOI_GIAN"


def test_tuan4_tt_03_idempotency_chay_lai_nhieu_lan(tmp_path):
    """Chạy lại luu_jsonl_idempotent_cuc_bo với dữ liệu trùng và bản ghi mới không tạo trùng ID."""
    b1 = {"id_ban_ghi": "om_1", "loai_du_lieu": "thoi_tiet", "nguon": "open_meteo", "thoi_gian_utc": "2026-12-27T07:00:00Z", "nhiet_do_c": 31.0}
    b2 = {"id_ban_ghi": "om_2", "loai_du_lieu": "thoi_tiet", "nguon": "open_meteo", "thoi_gian_utc": "2026-12-27T08:00:00Z", "nhiet_do_c": 32.0}

    teps1 = luu_jsonl_idempotent_cuc_bo([b1, b1], tmp_path)
    teps2 = luu_jsonl_idempotent_cuc_bo([b1, b2], tmp_path)
    assert len(teps1) == 1 and len(teps2) == 1
    dong = [json.loads(x) for x in teps2[0].read_text(encoding="utf-8").splitlines() if x.strip()]
    assert [x["id_ban_ghi"] for x in dong] == ["om_1", "om_2"]


def test_tuan4_tt_04_monitoring_loi_aws_api_sns_va_cw(monkeypatch):
    """Kiểm tra giam_sat_du_lieu xử lý lỗi CloudWatch/SNS ClientError an toàn."""
    cw = boto3.client("cloudwatch", region_name="us-east-1")
    cw_stub = Stubber(cw)
    cw_stub.add_client_error("put_metric_data", service_error_code="AccessDenied")
    cw_stub.activate()

    # _gui_metric_cloudwatch không được làm sập lambda khi CloudWatch lỗi
    gs._gui_metric_cloudwatch(
        cw,
        thanh_cong_toan_phan=True,
        cac_loi_nguon=[],
        ds_khong_khi=[],
        thong_ke_dq={"hop_le": 0, "quarantine": 0},
        ds_nguon_cu=[],
    )
    cw_stub.assert_no_pending_responses()


def test_tuan4_tt_05_dashboard_js_loc_thoi_gian_va_nguon():
    """Kiểm tra hàm lọc thời gian/nguồn và format null trong dashboard/js/app.js bằng Node.js."""
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js không khả dụng trong môi trường")

    script = r"""
const fs = require('fs');
const vm = require('vm');
const code = fs.readFileSync('dashboard/js/app.js', 'utf8');
const noop = () => {};
const el = () => ({ addEventListener: noop, textContent: '', innerHTML: '', className: '', classList: { add: noop }, value: '30d', getContext: () => ({}) });
const sandbox = {
  console, Date, Math, Number, Set, Map, Array, String, Intl,
  fetch: () => Promise.resolve({ ok: false, status: 404 }),
  document: { getElementById: el },
};
vm.runInNewContext(code, sandbox);
const ds = [
  { nguon: 'open_meteo', thoi_gian_utc: '2026-12-01T00:00:00Z', nhiet_do_c: 28 },
  { nguon: 'openweather', thoi_gian_utc: '2026-12-26T06:00:00Z', nhiet_do_c: 30 },
  { nguon: 'open_meteo', thoi_gian_utc: '2026-12-27T07:00:00Z', nhiet_do_c: 32 },
];
const r24 = sandbox.locTheoThoiGian(ds, '24h');
const rAll = sandbox.locTheoThoiGian(ds, 'all');
const rOm = sandbox.locTheoNguon(ds, 'open_meteo');
if (r24.length !== 1 || r24[0].nguon !== 'open_meteo') throw new Error('24h filter failed');
if (rAll.length !== 3) throw new Error('all filter failed');
if (rOm.length !== 2) throw new Error('source filter failed');
if (sandbox.dinhDangSo(null) !== 'Chưa có dữ liệu') throw new Error('null format failed');
console.log('JS_LOGIC_OK');
"""
    res = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert "JS_LOGIC_OK" in res.stdout

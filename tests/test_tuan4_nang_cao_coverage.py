"""Kiểm thử bổ sung Phiên 8: nâng cao độ bao phủ API Adapters, Lambda, Storage, Scripts và Dashboard JS."""

import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from src.ingestion import open_meteo, openweather, visual_crossing
from src.ingestion.base_adapter import LoiAPI, LoiGioiHanAPI, LoiThieuAPIKey
from src.lambda_handlers import lambda_chuan_hoa
from src.storage import luu_tru
from scripts import cau_hinh_s3_lifecycle, danh_gia_sla, xuat_dashboard_tu_aws


# ==============================================================================
# 1. API ADAPTERS (OPEN-METEO, OPENWEATHER, VISUAL CROSSING)
# ==============================================================================


def test_open_meteo_thoi_tiet_va_khong_khi_hien_tai_va_lich_su(monkeypatch: pytest.MonkeyPatch) -> None:
    cac_lan_goi: list[tuple[str, dict]] = []

    def gia_goi_get(url: str, tham_so: dict, **kwargs) -> dict:
        cac_lan_goi.append((url, tham_so))
        return {"ok": True, "url": url}

    monkeypatch.setattr(open_meteo, "goi_get_json", gia_goi_get)

    kq_tt_ht = open_meteo.lay_thoi_tiet_hien_tai(10.8231, 106.6297)
    kq_tt_ls_co_ngay = open_meteo.lay_thoi_tiet_lich_su(10.8231, 106.6297, "2026-12-01", "2026-12-05")
    kq_tt_ls_mac_dinh = open_meteo.lay_thoi_tiet_lich_su(10.8231, 106.6297, so_ngay=7)
    kq_kk_ht = open_meteo.lay_khong_khi_hien_tai(10.8231, 106.6297)
    kq_kk_ls_co_ngay = open_meteo.lay_khong_khi_lich_su(10.8231, 106.6297, "2026-12-01", "2026-12-05")
    kq_kk_ls_mac_dinh = open_meteo.lay_khong_khi_lich_su(10.8231, 106.6297, so_ngay=14)

    assert kq_tt_ht["ok"] is True
    assert kq_tt_ls_co_ngay["url"] == open_meteo.URL_THOI_TIET
    assert kq_tt_ls_mac_dinh["ok"] is True
    assert kq_kk_ht["url"] == open_meteo.URL_KHONG_KHI
    assert kq_kk_ls_co_ngay["ok"] is True
    assert kq_kk_ls_mac_dinh["ok"] is True
    assert len(cac_lan_goi) == 6
    assert cac_lan_goi[0][1]["timezone"] == "UTC"
    assert cac_lan_goi[0][1]["temperature_unit"] == "celsius"
    assert cac_lan_goi[1][1]["start_date"] == "2026-12-01"
    assert cac_lan_goi[3][1]["current"].startswith("european_aqi,us_aqi")
    assert cac_lan_goi[4][1]["end_date"] == "2026-12-05"


def test_openweather_hien_tai_va_lich_su_va_loi(monkeypatch: pytest.MonkeyPatch) -> None:
    cac_lan_goi: list[tuple[str, dict]] = []

    def gia_goi_get(url: str, tham_so: dict, **kwargs) -> dict:
        cac_lan_goi.append((url, tham_so))
        return {"list": [{"main": {"aqi": 2}, "components": {"pm2_5": 18.5, "pm10": 32.0}, "dt": 1766810000}]}

    monkeypatch.setattr(openweather, "goi_get_json", gia_goi_get)

    kq_ht = openweather.lay_khong_khi_hien_tai(10.8231, 106.6297, "fake-ow-key")
    kq_ls_co_moc = openweather.lay_khong_khi_lich_su(10.8231, 106.6297, "fake-ow-key", 1766000000, 1766800000)
    kq_ls_mac_dinh = openweather.lay_khong_khi_lich_su(10.8231, 106.6297, "fake-ow-key", so_ngay=5)

    assert kq_ht["list"][0]["main"]["aqi"] == 2
    assert kq_ls_co_moc["list"][0]["components"]["pm2_5"] == 18.5
    assert kq_ls_mac_dinh["list"][0]["components"]["pm10"] == 32.0
    assert cac_lan_goi[0][0] == openweather.URL_HIEN_TAI
    assert cac_lan_goi[1][0] == openweather.URL_LICH_SU
    assert cac_lan_goi[1][1]["start"] == 1766000000
    assert cac_lan_goi[2][1]["end"] > cac_lan_goi[2][1]["start"]

    with pytest.raises(LoiThieuAPIKey):
        openweather.lay_khong_khi_lich_su(10.8231, 106.6297, "")


def test_visual_crossing_hien_tai_va_lich_su_va_loi(monkeypatch: pytest.MonkeyPatch) -> None:
    cac_lan_goi: list[tuple[str, dict]] = []

    def gia_goi_get(url: str, tham_so: dict, **kwargs) -> dict:
        cac_lan_goi.append((url, tham_so))
        return {"currentConditions": {"temp": 31.2, "humidity": 68.0}}

    monkeypatch.setattr(visual_crossing, "goi_get_json", gia_goi_get)

    kq_ht = visual_crossing.lay_thoi_tiet_hien_tai(10.8231, 106.6297, "fake-vc-key")
    kq_ls_co_ngay = visual_crossing.lay_thoi_tiet_lich_su(10.8231, 106.6297, "fake-vc-key", "2026-12-01", "2026-12-03")
    kq_ls_mac_dinh = visual_crossing.lay_thoi_tiet_lich_su(10.8231, 106.6297, "fake-vc-key", so_ngay=3)

    assert kq_ht["currentConditions"]["temp"] == 31.2
    assert kq_ls_co_ngay["currentConditions"]["humidity"] == 68.0
    assert kq_ls_mac_dinh["currentConditions"]["temp"] == 31.2
    assert cac_lan_goi[0][0].endswith("/10.8231,106.6297/today")
    assert cac_lan_goi[0][1]["unitGroup"] == "metric"
    assert cac_lan_goi[1][0].endswith("/2026-12-01/2026-12-03")

    with pytest.raises(LoiThieuAPIKey):
        visual_crossing.lay_thoi_tiet_lich_su(10.8231, 106.6297, "")


def test_adapter_truyen_loi_timeout_va_api_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def gia_timeout(*args, **kwargs):
        raise LoiGioiHanAPI("Rate limit / Timeout")

    def gia_api_err(*args, **kwargs):
        raise LoiAPI("HTTP 500")

    monkeypatch.setattr(open_meteo, "goi_get_json", gia_timeout)
    with pytest.raises(LoiGioiHanAPI):
        open_meteo.lay_thoi_tiet_hien_tai(10.8231, 106.6297)

    monkeypatch.setattr(openweather, "goi_get_json", gia_api_err)
    with pytest.raises(LoiAPI):
        openweather.lay_khong_khi_hien_tai(10.8231, 106.6297, "k")

    monkeypatch.setattr(visual_crossing, "goi_get_json", gia_timeout)
    with pytest.raises(LoiGioiHanAPI):
        visual_crossing.lay_thoi_tiet_hien_tai(10.8231, 106.6297, "k")


# ==============================================================================
# 2. LAMBDA CHUAN HOA & STORAGE LUU TRU
# ==============================================================================


def test_luu_tru_json_quarantine_va_s3_helpers(tmp_path: Path) -> None:
    duong_dan_json = tmp_path / "sub" / "sample.json"
    luu_tru.luu_json_cuc_bo({"a": 1}, duong_dan_json)
    assert json.loads(duong_dan_json.read_text(encoding="utf-8")) == {"a": 1}

    ds_loi = [
        {"nguon": "open_meteo", "thoi_gian_kiem_tra_utc": "2026-12-27T10:00:00Z", "ly_do_loi": "LOI_NGUONG"},
        {"nguon": "open_meteo", "thoi_gian_kiem_tra_utc": "2026-12-27T10:00:00Z", "ly_do_loi": "LOI_SCHEMA"},
    ]
    cac_file = luu_tru.luu_quarantine_cuc_bo(ds_loi, tmp_path)
    assert len(cac_file) == 1
    assert len(cac_file[0].read_text(encoding="utf-8").strip().splitlines()) == 2

    mock_s3 = MagicMock()
    luu_tru.tai_len_s3_json(mock_s3, "bkt", "raw/a.json", {"x": 1})
    mock_s3.put_object.assert_called_once()

    mock_s3.put_object.side_effect = ClientError({"Error": {"Code": "AccessDenied", "Message": "Denied"}}, "PutObject")
    with pytest.raises(ClientError):
        luu_tru.tai_len_s3_jsonl(mock_s3, "bkt", "processed/a.jsonl", [{"x": 1}])


def test_lambda_chuan_hoa_da_nguon_quarantine_va_rong(monkeypatch: pytest.MonkeyPatch) -> None:
    raw_map = {
        "raw/om_tt.json": {
            "current": {
                "time": "2026-12-27T10:00",
                "temperature_2m": 30.0,
                "relative_humidity_2m": 70.0,
                "precipitation": 0.0,
                "wind_speed_10m": 10.0,
            }
        },
        "raw/om_kk.json": {
            "current": {
                "time": "2026-12-27T10:00",
                "european_aqi": 45,
                "us_aqi": 55,
                "pm2_5": 12.0,
                "pm10": 20.0,
            }
        },
        "raw/ow_kk_bad.json": {
            "list": [{"dt": 1798365600, "main": {"aqi": 99}, "components": {"pm2_5": -5.0, "pm10": 10.0}}]
        },
        "raw/vc_tt.json": {
            "currentConditions": {
                "datetimeEpoch": 1798365600,
                "temp": 31.0,
                "humidity": 65.0,
                "precip": 0.0,
                "windspeed": 12.0,
            }
        },
    }

    mock_s3 = MagicMock()

    def gia_get_object(Bucket: str, Key: str) -> dict:
        body = MagicMock()
        body.read.return_value = json.dumps(raw_map[Key]).encode("utf-8")
        return {"Body": body}

    mock_s3.get_object.side_effect = gia_get_object
    monkeypatch.setattr(lambda_chuan_hoa.boto3, "client", lambda *args, **kwargs: mock_s3)

    event = {
        "s3_bucket": "weathercloud-test",
        "cac_tep_raw": [
            {"nguon": "open_meteo", "loai_du_lieu": "thoi_tiet", "s3_key": "raw/om_tt.json"},
            {"nguon": "open_meteo", "loai_du_lieu": "chat_luong_khong_khi", "s3_key": "raw/om_kk.json"},
            {"nguon": "openweather", "loai_du_lieu": "chat_luong_khong_khi", "s3_key": "raw/ow_kk_bad.json"},
            {"nguon": "visual_crossing", "loai_du_lieu": "thoi_tiet", "s3_key": "raw/vc_tt.json"},
        ],
    }
    kq = lambda_chuan_hoa.lambda_handler(event, None)
    assert kq["thong_ke_dq"]["tong_so"] == 4
    assert kq["thong_ke_dq"]["hop_le"] == 3
    assert kq["thong_ke_dq"]["quarantine"] == 1
    assert mock_s3.put_object.call_count == 4

    kq_rong = lambda_chuan_hoa.lambda_handler({"s3_bucket": "weathercloud-test", "cac_tep_raw": []}, None)
    assert kq_rong["thong_ke_dq"]["tong_so"] == 0
    assert kq_rong["thong_ke_dq"]["canh_bao_batch"] is True


# ==============================================================================
# 3. SCRIPTS CLI (S3 LIFECYCLE, SLA, XUAT DASHBOARD)
# ==============================================================================


def test_scripts_cli_main_va_xu_ly_loi(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    # 3.1 cau_hinh_s3_lifecycle main --dry-run
    mock_s3_lc = MagicMock()
    mock_s3_lc.get_bucket_lifecycle_configuration.return_value = {"Rules": []}
    mock_sess_lc = MagicMock()
    mock_sess_lc.client.return_value = mock_s3_lc
    monkeypatch.setattr(cau_hinh_s3_lifecycle.boto3, "Session", lambda **kwargs: mock_sess_lc)
    monkeypatch.setattr(sys, "argv", ["cau_hinh_s3_lifecycle.py", "--dry-run", "--bucket", "test-bkt"])
    cau_hinh_s3_lifecycle.main()
    mock_s3_lc.put_bucket_lifecycle_configuration.assert_not_called()
    capsys.readouterr()

    # 3.2 danh_gia_sla main
    sla_in = tmp_path / "sla_in.json"
    sla_in.write_text(
        json.dumps(
            {
                "executions": [
                    {
                        "cycle": 1,
                        "event_id": "ev-1",
                        "execution_id": "eb-1",
                        "trigger_source": "aws.events",
                        "status": "SUCCEEDED",
                        "scheduled_time_utc": "2026-12-27T07:15:00Z",
                        "start_date_utc": "2026-12-27T07:15:08Z",
                        "stop_date_utc": "2026-12-27T07:15:16Z",
                        "api_sources_succeeded": 3,
                        "api_sources_total": 3,
                        "valid_records": 4,
                        "expected_records": 4,
                        "quarantine_records": 0,
                        "duplicate_records": 0,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["danh_gia_sla.py", "--input", str(sla_in)])
    assert danh_gia_sla.main() == 0
    out_sla = json.loads(capsys.readouterr().out)
    assert out_sla["sample_size"] == 1

    # 3.3 xuat_dashboard_tu_aws main
    mock_s3_dash = MagicMock()
    paginator = MagicMock()
    paginator.paginate.return_value = [{"Contents": []}]
    mock_s3_dash.get_paginator.return_value = paginator
    mock_sess_dash = MagicMock()
    mock_sess_dash.client.return_value = mock_s3_dash
    monkeypatch.setattr(xuat_dashboard_tu_aws.boto3, "Session", lambda **kwargs: mock_sess_dash)
    dash_out = tmp_path / "latest.json"
    monkeypatch.setattr(sys, "argv", ["xuat_dashboard_tu_aws.py", "--bucket", "test-bkt", "--output", str(dash_out)])
    xuat_dashboard_tu_aws.main()
    assert json.loads(dash_out.read_text(encoding="utf-8"))["metadata"]["so_ban_ghi_thoi_tiet"] == 0

    # 3.4 thu_thap_hien_tai helpers
    from scripts import thu_thap_hien_tai

    tt_dir = tmp_path / "processed" / "thoi_tiet" / "nguon=open_meteo"
    kk_dir = tmp_path / "processed" / "chat_luong_khong_khi" / "nguon=openweather"
    q_dir = tmp_path / "quarantine" / "nguon=open_meteo"
    tt_dir.mkdir(parents=True)
    kk_dir.mkdir(parents=True)
    q_dir.mkdir(parents=True)
    (tt_dir / "a.jsonl").write_text('{"id_ban_ghi":"1"}\n', encoding="utf-8")
    (kk_dir / "b.jsonl").write_text('{"id_ban_ghi":"2"}\n', encoding="utf-8")
    (q_dir / "q.jsonl").write_text('{"nguon":"open_meteo","loai_du_lieu":"thoi_tiet"}\n', encoding="utf-8")

    ds_tt, ds_kk = thu_thap_hien_tai.doc_tat_ca_processed(tmp_path)
    assert len(ds_tt) == 1 and len(ds_kk) == 1
    assert thu_thap_hien_tai._dem_quarantine_theo_nguon(tmp_path) == {"open_meteo_thoi_tiet": 1}


# ==============================================================================
# 4. DASHBOARD JAVASCRIPT PURE FUNCTIONS (NODE VM TEST)
# ==============================================================================


def test_dashboard_js_cac_ham_thuan() -> None:
    js_path = Path("dashboard/js/app.js").resolve()
    node_script = f"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const code = fs.readFileSync({json.dumps(str(js_path))}, 'utf8');
const sandbox = {{
  Intl, Date, Math, Number, String, Array, Map, Set, Object,
  console,
  document: {{
    addEventListener: () => {{}},
    getElementById: () => ({{ addEventListener: () => {{}}, classList: {{ add: () => {{}}, remove: () => {{}} }}, textContent: '' }})
  }},
  fetch: async () => ({{ ok: false }})
}};
vm.createContext(sandbox);
vm.runInContext(code, sandbox);

assert.strictEqual(sandbox.dinhDangGioVN(null), '--');
assert.strictEqual(sandbox.dinhDangGioVN('invalid-date'), '--');
assert.ok(sandbox.dinhDangGioVN('2026-12-27T10:00:00Z').includes('17:00'));

assert.strictEqual(sandbox.dinhDangSo(null), 'Chưa có dữ liệu');
assert.strictEqual(sandbox.dinhDangSo(31.24, 1), '31.2');

const ds = [
  {{ nguon: 'open_meteo', thoi_gian_utc: '2026-12-26T00:00:00Z', nhiet_do_c: 28 }},
  {{ nguon: 'open_meteo', thoi_gian_utc: '2026-12-27T10:00:00Z', nhiet_do_c: 32 }},
  {{ nguon: 'visual_crossing', thoi_gian_utc: '2026-12-27T10:00:00Z', nhiet_do_c: null }}
];
assert.strictEqual(sandbox.locTheoNguon(ds, 'open_meteo').length, 2);
assert.strictEqual(sandbox.locTheoThoiGian(ds, '24h').length, 2);
assert.strictEqual(sandbox.kiemTraDuLieuCu('2020-01-01T00:00:00Z'), true);

const tk = sandbox.tinhThongKe(ds, 'nhiet_do_c', 1);
assert.deepStrictEqual({{ tb: tk.tb, max: tk.max, min: tk.min }}, {{ tb: '30.0', max: '32.0', min: '28.0' }});
assert.strictEqual(sandbox.thoatHtml('<script>\"&'), '&lt;script&gt;&quot;&amp;');
console.log('JS_PURE_TESTS_OK');
"""
    proc = subprocess.run(["node", "-e", node_script], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    assert "JS_PURE_TESTS_OK" in proc.stdout

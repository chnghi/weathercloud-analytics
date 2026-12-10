# Thiết kế Data Schema và Cấu trúc S3 Partition

## 1. Nguyên tắc chuẩn hóa dữ liệu

1. **Múi giờ**: Mọi trường thời gian lưu trữ (`thoi_gian_utc`, `thoi_gian_thu_thap_utc`) đều chuẩn hóa về **UTC** theo định dạng ISO 8601 (`YYYY-MM-DDTHH:MM:SSZ`). Giao diện hiển thị sẽ chuyển đổi sang `Asia/Ho_Chi_Minh` (UTC+7).
2. **Tách dữ liệu**: Dữ liệu **Thời tiết** (`thoi_tiet`) và **Chất lượng không khí** (`chat_luong_khong_khi`) được tách thành 2 schema độc lập.
3. **Giá trị thiếu (`null`)**: Tuyệt đối **không dùng `0`** để thay thế cho dữ liệu bị thiếu từ API. Nếu API không trả về trường nào, giá trị phải là `null`.
4. **Đơn vị đo thống nhất**:
   - Nhiệt độ: `°C` (`C`)
   - Độ ẩm: `%`
   - Lượng mưa: `mm`
   - Tốc độ gió: `km/h`
   - Nồng độ bụi và khí (`PM2.5`, `PM10`, `CO`, `NO2`, `SO2`, `O3`): `µg/m³` (`ug/m3`)
5. **Không so sánh trực tiếp thang AQI khác nhau**:
   - **OpenWeather** sử dụng thang AQI nội bộ từ `1` đến `5` (`1=Good, 2=Fair, 3=Moderate, 4=Poor, 5=Very Poor`).
   - **Open-Meteo** cung cấp `european_aqi` (thang CAQI Châu Âu, thường `0-100+`) và `us_aqi` (thang US EPA `0-500`).
   - Do đó mỗi bản ghi chất lượng không khí bắt buộc phải lưu rõ `tieu_chuan_aqi` và `thang_aqi` để tránh so sánh sai lệch.

---

## 2. Data Schema Thời tiết (`thoi_tiet`)

### 2.1. Bảng mô tả trường dữ liệu

| Tên trường | Kiểu dữ liệu | Bắt buộc | Đơn vị | Mô tả / Ràng buộc |
|---|---|---|---|---|
| `id_ban_ghi` | `string` | Có | - | Khóa định danh duy nhất: `<nguon>_thoi_tiet_<YYYYMMDDTHHMMSSZ>` |
| `nguon` | `string` | Có | - | Nguồn dữ liệu: `open_meteo` \| `visual_crossing` |
| `loai_du_lieu` | `string` | Có | - | Cố định: `thoi_tiet` |
| `dia_diem` | `string` | Có | - | Tên địa điểm (VD: `Ho Chi Minh City`) |
| `vi_do` | `number` | Có | độ | Vĩ độ WGS84 (`10.8231`) |
| `kinh_do` | `number` | Có | độ | Kinh độ WGS84 (`106.6297`) |
| `thoi_gian_utc` | `string` | Có | UTC | Thời điểm đo/dự báo chuẩn ISO 8601 (`YYYY-MM-DDTHH:MM:SSZ`) |
| `thoi_gian_thu_thap_utc` | `string` | Có | UTC | Thời điểm hệ thống gọi API thu thập |
| `nhiet_do_c` | `number \| null` | Có (có thể null) | `°C` | Khoảng hợp lệ: `[-10.0, 55.0]` |
| `do_am_phan_tram` | `number \| null` | Có (có thể null) | `%` | Khoảng hợp lệ: `[0.0, 100.0]` |
| `luong_mua_mm` | `number \| null` | Có (có thể null) | `mm` | Khoảng hợp lệ: `[0.0, 500.0]` |
| `toc_do_gio_kmh` | `number \| null` | Có (có thể null) | `km/h` | Khoảng hợp lệ: `[0.0, 250.0]` |
| `don_vi_do` | `object` | Có | - | Ghi rõ đơn vị từng chỉ số (`nhiet_do`, `do_am`, `luong_mua`, `toc_do_gio`) |
| `che_do_thu_thap` | `string` | Có | - | `hien_tai` \| `lich_su` |

### 2.2. Ví dụ bản ghi JSON Thời tiết

```json
{
  "id_ban_ghi": "open_meteo_thoi_tiet_20261210T000000Z",
  "nguon": "open_meteo",
  "loai_du_lieu": "thoi_tiet",
  "dia_diem": "Ho Chi Minh City",
  "vi_do": 10.8231,
  "kinh_do": 106.6297,
  "thoi_gian_utc": "2026-12-10T00:00:00Z",
  "thoi_gian_thu_thap_utc": "2026-12-10T00:05:12Z",
  "nhiet_do_c": 26.5,
  "do_am_phan_tram": 78.0,
  "luong_mua_mm": 0.0,
  "toc_do_gio_kmh": 9.4,
  "don_vi_do": {
    "nhiet_do": "C",
    "do_am": "%",
    "luong_mua": "mm",
    "toc_do_gio": "km/h"
  },
  "che_do_thu_thap": "hien_tai"
}
```

---

## 3. Data Schema Chất lượng không khí (`chat_luong_khong_khi`)

### 3.1. Bảng mô tả trường dữ liệu

| Tên trường | Kiểu dữ liệu | Bắt buộc | Đơn vị | Mô tả / Ràng buộc |
|---|---|---|---|---|
| `id_ban_ghi` | `string` | Có | - | Khóa định danh duy nhất: `<nguon>_khong_khi_<YYYYMMDDTHHMMSSZ>` |
| `nguon` | `string` | Có | - | Nguồn dữ liệu: `open_meteo` \| `openweather` |
| `loai_du_lieu` | `string` | Có | - | Cố định: `chat_luong_khong_khi` |
| `dia_diem` | `string` | Có | - | Tên địa điểm (`Ho Chi Minh City`) |
| `vi_do` | `number` | Có | độ | Vĩ độ WGS84 |
| `kinh_do` | `number` | Có | độ | Kinh độ WGS84 |
| `thoi_gian_utc` | `string` | Có | UTC | Thời điểm đo chuẩn ISO 8601 (`YYYY-MM-DDTHH:MM:SSZ`) |
| `thoi_gian_thu_thap_utc` | `string` | Có | UTC | Thời điểm hệ thống gọi API thu thập |
| `aqi` | `number \| null` | Có (có thể null) | điểm | Giá trị AQI theo tiêu chuẩn của nguồn |
| `tieu_chuan_aqi` | `string` | Có | - | `openweather_1_5` \| `european_aqi` \| `us_aqi` |
| `thang_aqi` | `string` | Có | - | Mô tả khoảng thang đo (VD: `1-5`, `0-500`) |
| `pm2_5` | `number \| null` | Có (có thể null) | `µg/m³` | Khoảng hợp lệ: `[0.0, 2000.0]` |
| `pm10` | `number \| null` | Có (có thể null) | `µg/m³` | Khoảng hợp lệ: `[0.0, 2000.0]` |
| `co` | `number \| null` | Có (có thể null) | `µg/m³` | Khoảng hợp lệ: `[0.0, 100000.0]` |
| `no2` | `number \| null` | Có (có thể null) | `µg/m³` | Khoảng hợp lệ: `[0.0, 5000.0]` |
| `so2` | `number \| null` | Có (có thể null) | `µg/m³` | Khoảng hợp lệ: `[0.0, 5000.0]` |
| `o3` | `number \| null` | Có (có thể null) | `µg/m³` | Khoảng hợp lệ: `[0.0, 5000.0]` |
| `don_vi_do` | `string` | Có | - | Cố định: `ug/m3` cho các chất ô nhiễm |
| `che_do_thu_thap` | `string` | Có | - | `hien_tai` \| `lich_su` |

### 3.2. Ví dụ bản ghi JSON Chất lượng không khí

```json
{
  "id_ban_ghi": "openweather_khong_khi_20261210T000000Z",
  "nguon": "openweather",
  "loai_du_lieu": "chat_luong_khong_khi",
  "dia_diem": "Ho Chi Minh City",
  "vi_do": 10.8231,
  "kinh_do": 106.6297,
  "thoi_gian_utc": "2026-12-10T00:00:00Z",
  "thoi_gian_thu_thap_utc": "2026-12-10T00:05:14Z",
  "aqi": 3,
  "tieu_chuan_aqi": "openweather_1_5",
  "thang_aqi": "1-5",
  "pm2_5": 28.4,
  "pm10": 41.2,
  "co": 520.7,
  "no2": 18.5,
  "so2": 6.1,
  "o3": 45.0,
  "don_vi_do": "ug/m3",
  "che_do_thu_thap": "hien_tai"
}
```

---

## 4. Data Schema Quarantine (`quarantine`)

Mỗi bản ghi không đạt Data Quality sẽ được bọc trong cấu trúc sau:

```json
{
  "id_kiem_tra": "openweather_20261210T000514Z_001",
  "nguon": "openweather",
  "loai_du_lieu": "chat_luong_khong_khi",
  "thoi_gian_kiem_tra_utc": "2026-12-10T00:05:15Z",
  "ly_do_loi": "LOI_NGOAI_NGUONG",
  "chi_tiet_loi": [
    "Gia tri pm2_5 (-5.0) nam ngoai khoang hop le [0.0, 2000.0]"
  ],
  "du_lieu_goc": {
    "pm2_5": -5.0
  }
}
```

---

## 5. Cấu trúc S3 Partition

Hệ thống sử dụng **Hive-style Partitioning** để AWS Glue Crawler và Amazon Athena quét dữ liệu hiệu quả theo ngày và loại dữ liệu, giảm chi phí quét (Athena tính phí theo dung lượng dữ liệu quét $5/TB):

```text
s3://<S3_BUCKET_NAME>/
├── raw/
│   └── nguon=<open_meteo|openweather|visual_crossing>/
│       └── nam=YYYY/
│           └── thang=MM/
│               └── ngay=DD/
│                   └── <loai_du_lieu>_<HHMMSS>.json
├── processed/
│   ├── thoi_tiet/
│   │   └── nguon=<open_meteo|visual_crossing>/
│   │       └── nam=YYYY/
│   │           └── thang=MM/
│   │               └── ngay=DD/
│   │                   └── thoi_tiet_<YYYYMMDD>.jsonl
│   └── chat_luong_khong_khi/
│       └── nguon=<open_meteo|openweather>/
│           └── nam=YYYY/
│               └── thang=MM/
│                   └── ngay=DD/
│                       └── khong_khi_<YYYYMMDD>.jsonl
├── quarantine/
│   └── nguon=<nguon>/
│       └── nam=YYYY/
│           └── thang=MM/
│               └── ngay=DD/
│                   └── loi_<HHMMSS>.jsonl
├── scripts/
│   └── glue/
│       └── glue_etl_tong_hop.py
└── athena-results/
    └── <Athena Query Output Files>
```

> **Lưu ý kỹ thuật**: Các file trong `processed/` lưu theo định dạng **JSON Lines (`.jsonl` - mỗi dòng 1 JSON object)** để tương thích hoàn toàn với `org.openx.data.jsonserde.JsonSerDe` của Amazon Athena và AWS Glue.

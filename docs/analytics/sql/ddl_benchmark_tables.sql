-- Database & 3 bảng đối chứng cô lập cho Benchmark Athena (CHƯA TỰ Ý CHẠY KHI CHƯA ĐƯỢC DUYỆT)
CREATE DATABASE IF NOT EXISTS weathercloud_benchmark;

-- Phương án A: JSONL + Hive-style Partition thông thường
CREATE EXTERNAL TABLE IF NOT EXISTS weathercloud_benchmark.a_json_hive_khong_khi (
  id_ban_ghi string,
  thoi_gian_utc string,
  aqi double,
  tieu_chuan_aqi string,
  pm2_5 double,
  pm10 double
)
PARTITIONED BY (nguon string, nam string, thang string, ngay string)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://weathercloud-analytics-hcm-20261210/processed/chat_luong_khong_khi/';

-- Phương án B: JSONL + Partition Projection
CREATE EXTERNAL TABLE IF NOT EXISTS weathercloud_benchmark.b_json_proj_khong_khi (
  id_ban_ghi string,
  thoi_gian_utc string,
  aqi double,
  tieu_chuan_aqi string,
  pm2_5 double,
  pm10 double
)
PARTITIONED BY (nguon string, nam string, thang string, ngay string)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://weathercloud-analytics-hcm-20261210/processed/chat_luong_khong_khi/'
TBLPROPERTIES (
  'projection.enabled' = 'true',
  'projection.nguon.type' = 'enum',
  'projection.nguon.values' = 'open_meteo,openweather',
  'projection.nam.type' = 'integer',
  'projection.nam.range' = '2026,2027',
  'projection.thang.type' = 'integer',
  'projection.thang.range' = '1,12',
  'projection.thang.digits' = '2',
  'projection.ngay.type' = 'integer',
  'projection.ngay.range' = '1,31',
  'projection.ngay.digits' = '2',
  'storage.location.template' = 's3://weathercloud-analytics-hcm-20261210/processed/chat_luong_khong_khi/nguon=${nguon}/nam=${nam}/thang=${thang}/ngay=${ngay}/'
);

-- Phương án C: Snappy Parquet + Partition Projection
CREATE EXTERNAL TABLE IF NOT EXISTS weathercloud_benchmark.c_parquet_proj_khong_khi (
  id_ban_ghi string,
  thoi_gian_utc string,
  aqi double,
  tieu_chuan_aqi string,
  pm2_5 double,
  pm10 double
)
PARTITIONED BY (nguon string, nam string, thang string, ngay string)
STORED AS PARQUET
LOCATION 's3://weathercloud-analytics-hcm-20261210/curated/chat_luong_khong_khi/'
TBLPROPERTIES (
  'projection.enabled' = 'true',
  'projection.nguon.type' = 'enum',
  'projection.nguon.values' = 'open_meteo,openweather',
  'projection.nam.type' = 'integer',
  'projection.nam.range' = '2026,2027',
  'projection.thang.type' = 'integer',
  'projection.thang.range' = '1,12',
  'projection.thang.digits' = '2',
  'projection.ngay.type' = 'integer',
  'projection.ngay.range' = '1,31',
  'projection.ngay.digits' = '2',
  'storage.location.template' = 's3://weathercloud-analytics-hcm-20261210/curated/chat_luong_khong_khi/nguon=${nguon}/nam=${nam}/thang=${thang}/ngay=${ngay}/'
);

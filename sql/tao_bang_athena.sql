-- Tạo cơ sở dữ liệu và bảng phân vùng trên Amazon Athena / AWS Glue Data Catalog
CREATE DATABASE IF NOT EXISTS weathercloud_db;

CREATE EXTERNAL TABLE IF NOT EXISTS weathercloud_db.thoi_tiet (
  id_ban_ghi string,
  loai_du_lieu string,
  dia_diem string,
  vi_do double,
  kinh_do double,
  thoi_gian_utc string,
  thoi_gian_thu_thap_utc string,
  nhiet_do_c double,
  do_am_phan_tram double,
  luong_mua_mm double,
  toc_do_gio_kmh double,
  che_do_thu_thap string
)
PARTITIONED BY (
  nguon string,
  nam string,
  thang string,
  ngay string
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://${S3_BUCKET_NAME}/processed/thoi_tiet/'
TBLPROPERTIES ('has_encrypted_data'='false');

CREATE EXTERNAL TABLE IF NOT EXISTS weathercloud_db.chat_luong_khong_khi (
  id_ban_ghi string,
  loai_du_lieu string,
  dia_diem string,
  vi_do double,
  kinh_do double,
  thoi_gian_utc string,
  thoi_gian_thu_thap_utc string,
  aqi double,
  tieu_chuan_aqi string,
  thang_aqi string,
  pm2_5 double,
  pm10 double,
  co double,
  no2 double,
  so2 double,
  o3 double,
  don_vi_do string,
  che_do_thu_thap string
)
PARTITIONED BY (
  nguon string,
  nam string,
  thang string,
  ngay string
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://${S3_BUCKET_NAME}/processed/chat_luong_khong_khi/'
TBLPROPERTIES ('has_encrypted_data'='false');

-- Cập nhật danh sách partition sau khi có dữ liệu mới
MSCK REPAIR TABLE weathercloud_db.thoi_tiet;
MSCK REPAIR TABLE weathercloud_db.chat_luong_khong_khi;

-- Bảng Parquet sau khi AWS Glue ETL Job (glue_etl_tong_hop.py) chạy tổng hợp vào curated/
CREATE EXTERNAL TABLE IF NOT EXISTS weathercloud_db.thoi_tiet_curated (
  id_ban_ghi string,
  loai_du_lieu string,
  dia_diem string,
  vi_do double,
  kinh_do double,
  thoi_gian_utc string,
  thoi_gian_thu_thap_utc string,
  nhiet_do_c double,
  do_am_phan_tram double,
  luong_mua_mm double,
  toc_do_gio_kmh double,
  che_do_thu_thap string
)
PARTITIONED BY (
  nguon string,
  nam string,
  thang string,
  ngay string
)
STORED AS PARQUET
LOCATION 's3://${S3_BUCKET_NAME}/curated/thoi_tiet/';

CREATE EXTERNAL TABLE IF NOT EXISTS weathercloud_db.chat_luong_khong_khi_curated (
  id_ban_ghi string,
  loai_du_lieu string,
  dia_diem string,
  vi_do double,
  kinh_do double,
  thoi_gian_utc string,
  thoi_gian_thu_thap_utc string,
  aqi double,
  tieu_chuan_aqi string,
  thang_aqi string,
  pm2_5 double,
  pm10 double,
  co double,
  no2 double,
  so2 double,
  o3 double,
  don_vi_do string,
  che_do_thu_thap string
)
PARTITIONED BY (
  nguon string,
  nam string,
  thang string,
  ngay string
)
STORED AS PARQUET
LOCATION 's3://${S3_BUCKET_NAME}/curated/chat_luong_khong_khi/';

MSCK REPAIR TABLE weathercloud_db.thoi_tiet_curated;
MSCK REPAIR TABLE weathercloud_db.chat_luong_khong_khi_curated;

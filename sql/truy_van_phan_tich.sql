-- 1. Trung bình nhiệt độ, độ ẩm, tốc độ gió theo ngày (hiển thị theo giờ Việt Nam UTC+7)
SELECT
  date_format(from_iso8601_timestamp(thoi_gian_utc) AT TIME ZONE 'Asia/Ho_Chi_Minh', '%Y-%m-%d') AS ngay_vn,
  nguon,
  COUNT(*) AS so_ban_ghi,
  ROUND(AVG(nhiet_do_c), 2) AS nhiet_do_tb_c,
  ROUND(AVG(do_am_phan_tram), 2) AS do_am_tb_phan_tram,
  ROUND(SUM(COALESCE(luong_mua_mm, 0)), 2) AS tong_luong_mua_mm,
  ROUND(AVG(toc_do_gio_kmh), 2) AS gio_tb_kmh
FROM weathercloud_db.thoi_tiet
GROUP BY 1, 2
ORDER BY 1 DESC, 2;

-- 2. So sánh PM2.5 và PM10 giữa Open-Meteo và OpenWeather theo ngày (không trộn thang AQI khác nhau)
SELECT
  date_format(from_iso8601_timestamp(thoi_gian_utc) AT TIME ZONE 'Asia/Ho_Chi_Minh', '%Y-%m-%d') AS ngay_vn,
  nguon,
  tieu_chuan_aqi,
  ROUND(AVG(aqi), 2) AS aqi_tb,
  ROUND(AVG(pm2_5), 2) AS pm25_tb_ug_m3,
  ROUND(AVG(pm10), 2) AS pm10_tb_ug_m3
FROM weathercloud_db.chat_luong_khong_khi
GROUP BY 1, 2, 3
ORDER BY 1 DESC, 2;

-- 3. Liệt kê các mốc thời gian có chỉ số AQI cao
SELECT
  from_iso8601_timestamp(thoi_gian_utc) AT TIME ZONE 'Asia/Ho_Chi_Minh' AS thoi_gian_vn,
  nguon,
  tieu_chuan_aqi,
  aqi,
  pm2_5,
  pm10
FROM weathercloud_db.chat_luong_khong_khi
WHERE (tieu_chuan_aqi = 'openweather_1_5' AND aqi >= 4)
   OR (tieu_chuan_aqi IN ('european_aqi', 'us_aqi') AND aqi >= 100)
ORDER BY thoi_gian_utc DESC
LIMIT 50;

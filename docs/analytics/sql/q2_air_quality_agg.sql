-- Q2: Tổng hợp phân tích PM2.5/PM10 & AQI tách biệt theo nguồn/thang đo
SELECT
  nguon,
  tieu_chuan_aqi,
  COUNT(*) AS so_ban_ghi,
  ROUND(AVG(pm2_5), 4) AS pm2_5_tb,
  ROUND(AVG(pm10), 4) AS pm10_tb,
  ROUND(AVG(aqi), 4) AS aqi_tb,
  MAX(aqi) AS aqi_max
FROM weathercloud_benchmark.<TABLE_NAME>
WHERE nam = '2026'
  AND thang IN ('11', '12')
GROUP BY nguon, tieu_chuan_aqi
ORDER BY nguon, tieu_chuan_aqi;

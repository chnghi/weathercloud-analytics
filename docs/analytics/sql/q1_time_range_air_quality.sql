-- Q1: Truy vấn dữ liệu chất lượng không khí theo phạm vi thời gian / partition (thay <TABLE_NAME> bằng 1 trong 3 bảng A/B/C)
SELECT
  nguon,
  nam,
  thang,
  ngay,
  COUNT(*) AS so_ban_ghi,
  COUNT(DISTINCT id_ban_ghi) AS so_id_duy_nhat,
  ROUND(AVG(pm2_5), 4) AS pm2_5_tb,
  ROUND(MAX(pm2_5), 4) AS pm2_5_max
FROM weathercloud_benchmark.<TABLE_NAME>
WHERE nguon IN ('open_meteo', 'openweather')
  AND nam = '2026'
  AND thang = '12'
  AND ngay BETWEEN '01' AND '08'
GROUP BY nguon, nam, thang, ngay
ORDER BY nguon, ngay;

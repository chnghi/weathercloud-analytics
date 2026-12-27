# Phuong phap luan Du bao Chat luong Khong khi (Phien 8E)

## 1. Pham vi va Tinh chat Du lieu
- **Nguon du lieu**: `open_meteo` trong snapshot ngoai tuyen [dashboard/data/latest.json](file:///d:/CloudComputing/WeatherCloud-Analytics/dashboard/data/latest.json) (SHA-256 `440dfef1ed30e486543ba56b9e2d5ba020e734e128d103dcb48b1e4e2aef689e`).
- **Doan lien tuc**: `720` gio lien tiep (`2026-11-09T00:00:00Z` den `2026-12-08T23:00:00Z`, `30` ngay, `0` gio thieu, khop `720/720` ban ghi thoi tiet cung nguon).
- **Luu y khoa hoc (Caveat)**: Du lieu lich su tu Open-Meteo Air Quality API la du lieu mo hinh/tai phan tich (*reanalysis/model history*), khong phai quan trac tram mat dat doc lap. Do do ket qua phan anh hieu nang *retrospective backtest* tren chuoi lich su da thu thap.

## 2. Phan chia Tap du lieu va Rolling-Origin Backtest
- **Train khoi tao**: `360` gio dau (`15` ngay: `2026-11-09T00:00:00Z` .. `2026-11-23T23:00:00Z`).
- **Validation**: `120` gio tiep theo (`5` ngay: `2026-11-24T00:00:00Z` .. `2026-11-28T23:00:00Z`), `97` goc thoi gian cuon (`buoc = 1 gio`).
- **Held-out Test**: `240` gio cuoi (`10` ngay: `2026-11-29T00:00:00Z` .. `2026-12-08T23:00:00Z`), `37` goc thoi gian cuon (`buoc = 6 gio`).
- **Cac buoc du bao (Horizons)**: `h in {1, 6, 12, 24}` gio.

## 3. Cac Mo hinh So sanh (Pure Python, Zero External ML Dependencies)
1. **Persistence**: $\hat{y}_{t+h|t} = y_t$.
2. **Seasonal Naive (24h)**: $\hat{y}_{t+h|t} = y_{t + h - 24 \cdot \lceil h/24 \rceil}$ (lay gia tri cung gio cua chu ky 24h truoc).
3. **Moving Average (MA)**: $\hat{y}_{t+h|t} = \frac{1}{W}\sum_{i=0}^{W-1} y_{t-i}$, chon $W \in \{3, 6, 12, 24\}$ tren tap Validation.
4. **Simple Exponential Smoothing (SES)**: Cap nhat muc $l_s = \alpha y_s + (1-\alpha) l_{s-1}$ den dung thoi diem goc $t$, du bao $\hat{y}_{t+h|t} = l_t$, chon $\alpha \in \{0.1, 0.2, 0.3, 0.5, 0.7, 0.9\}$ tren tap Validation.
5. **Ridge Autoregressive (Direct Multi-Horizon)**: Huan luyen mo hinh tuyen tinh rieng cho tung horizon $h$ bang phuong phap phuong trinh chuan $(X^T X + \lambda I) w = X^T y$ (giai bang khu Gauss co chon tru chinh) voi dac trung hoan toan nhan qua tai goc $t$:
   - Cac do tre: $y_t, y_{t-1}, y_{t-2}, y_{t-5}, y_{t-11}, y_{t-23}$.
   - Trung binh truot qua khu: 6h va 24h ket thuc tai $t$.
   - Dac trung chu ky ngay cua thoi diem dich $t+h$: $\sin(2\pi \text{hour}_{t+h}/24)$, $\cos(2\pi \text{hour}_{t+h}/24)$.
   - Tuy chon dac trung thoi tiet tai goc $t$ (`nhiet_do_c`, `do_am_phan_tram`, `toc_do_gio_kmh`; khong dung `luong_mua_mm` va khong dung du lieu tai $t+h$) — duoc chon loc tren Validation theo `use_weather in {false, true}` va $\lambda \in \{0.1, 1.0, 10.0, 50.0\}$.

## 4. Kiem dinh Chong ro ri (Leakage Invariance Audit)
- Chay tren 3 goc thoi gian dai dien (`359, 479, 599`) voi 3 che do gay nhieu $+500.0$ cho du lieu $> t$: chi target (`target_only`), chi thoi tiet (`weather_only`), va dong thoi ca hai (`both`).
- Tong cong `540` luot kiem tra (`3 goc * 3 che do * 5 mo hinh * 3 bien * 4 horizon`), yeu cau $\max |\hat{y}^{\text{nhieu}}_{t+h|t} - \hat{y}^{\text{goc}}_{t+h|t}| \le 10^{-12}$.

## 5. Do nhay Khong chong lan & Dinh luong Bat dinh
- **Phan tich do nhay 24h khong chong lan:** Chay bo sung tren `10` cua so 24h tach biet (`bước = 24h`) tren cung tap Test de doi chieu voi `37` cua so cuon buoc 6h (cac cua so buoc 6h chong lan khong phai mau doc lap).
- **Khoang tin cay 90% (`p05` .. `p95`):** Uoc luong tu phan vi thuc nghiem cua sai so du bao $e = y - \hat{y}$ tren tap Validation theo tung `(target, model, horizon)`, khong dung du lieu Test.

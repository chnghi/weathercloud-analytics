"""Lớp hỗ trợ gọi HTTP API với cơ chế retry và xử lý lỗi an toàn."""

import logging
import time
from typing import Any, Optional
import requests

logger = logging.getLogger(__name__)


class LoiAPI(Exception):
    """Lỗi chung khi gọi API bên ngoài."""


class LoiThieuAPIKey(LoiAPI):
    """Lỗi khi chưa cấu hình API Key."""


class LoiGioiHanAPI(LoiAPI):
    """Lỗi khi vượt giới hạn tần suất gọi API (HTTP 429)."""


def goi_get_json(
    url: str,
    tham_so: Optional[dict[str, Any]] = None,
    timeout_giay: int = 20,
    so_lan_thu_lai: int = 3,
    thoi_gian_cho_goc: float = 1.5,
) -> dict[str, Any]:
    """Gửi HTTP GET và trả về JSON, tự động thử lại khi gặp lỗi tạm thời."""
    loi_cuoi: Optional[Exception] = None

    for lan_thu in range(1, so_lan_thu_lai + 1):
        try:
            ph = requests.get(url, params=tham_so, timeout=timeout_giay)
            if ph.status_code == 429:
                raise LoiGioiHanAPI("API trả về mã 429 (vượt giới hạn truy vấn).")
            if ph.status_code in (401, 403):
                raise LoiAPI(f"Lỗi xác thực API (HTTP {ph.status_code}).")
            if ph.status_code >= 500:
                raise LoiAPI(f"Lỗi máy chủ API (HTTP {ph.status_code}).")
            ph.raise_for_status()
            return ph.json()
        except (requests.Timeout, requests.ConnectionError, LoiGioiHanAPI, LoiAPI) as err:
            loi_cuoi = err
            # Không thử lại nếu lỗi xác thực 401/403
            if isinstance(err, LoiAPI) and "xác thực" in str(err):
                raise
            if lan_thu < so_lan_thu_lai:
                cho = thoi_gian_cho_goc * (2 ** (lan_thu - 1))
                logger.warning("Gọi API thất bại lần %d/%d, thử lại sau %.1fs: %s", lan_thu, so_lan_thu_lai, cho, type(err).__name__)
                time.sleep(cho)
        except requests.RequestException as err:
            raise LoiAPI(f"Lỗi yêu cầu HTTP không thể thử lại: {type(err).__name__}") from err

    raise LoiAPI(f"Gọi API thất bại sau {so_lan_thu_lai} lần thử ({type(loi_cuoi).__name__}).")

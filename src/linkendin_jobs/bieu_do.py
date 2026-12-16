from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import colormaps
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter
from .cau_hinh import CauHinh
from .lop_co_so import DuLieuKhongHopLeError
from .phan_tich import CAP, LUONG, NGANH, PhanTichLinkedIn

XANH = "#215F96"
LUC = "#00796C"
CAM = "#BD542A"
MAU_CAP = {
    "Internship": "#65BEAD",
    "Entry level": XANH,
    "Associate": LUC,
    "Mid-Senior level": CAM,
    "Director": "#704C92",
    "Executive": "#9C4169",
    "Not specified": "#DBE2E9",
}

class BieuDo(ABC):
    """Cài đặt chung cho các biểu đồ."""

    @abstractmethod
    def ve(self, bang: dict) -> Figure:
        """
        Định nghĩa phương thức chung để vẽ biểu đồ từ bảng thống kê.
    
        Tham số:
            bang (dict): chứa các bảng thống kê và
                tham số phân tích cần thiết để tạo biểu đồ.
    
        Trả về:
            Figure: Đối tượng hình của Matplotlib để sử dụng và lưu thành tệp ảnh.
    
        Ngoại lệ:
            KeyError: Khi dict thiếu khóa dữ liệu cần thiết cho việc vẽ biểu đồ.
        """
        
    def _so(gia_tri: float) -> str:
        """Định dạng số với 0 chữ số thập phân và dấu chấm ngăn cách hàng nghìn."""
        return f"{gia_tri:,.0f}".replace(",", ".")
    
    
    def _ty_le(gia_tri: float) -> str:
        """Đổi tỷ lệ sang phần trăm với một chữ số thập phân và dấu phẩy."""
        return f"{gia_tri:.1%}".replace(".", ",")

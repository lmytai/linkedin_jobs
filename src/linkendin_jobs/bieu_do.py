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

def _tao_hinh(tieu_de: str, ghi_chu: str, so_cot: int = 1, cao: float = 6):
    """
    Tạo khung hình và thiết lập định dạng chung cho các biểu đồ.

    Tham số:
        tieu_de (str): Tiêu đề chính của hình.
        ghi_chu (str): Nội dung ghi chú hiển thị bên dưới hình.
        so_cot (int): Số cột biểu đồ cần tạo, mặc định là 1.
        cao (float): Chiều cao của hình tính bằng inch, mặc định là 6.

    Trả về:
        tuple: Gồm hai thành phần:
            - hinh (Figure): Đối tượng hình của Matplotlib.
            - cac_truc (np.ndarray): Mảng chứa các trục biểu đồ đã được định dạng.

    Ngoại lệ:
        ValueError: Khi số cột hoặc kích thước hình không hợp lệ.
    """
    hinh = Figure(figsize=(12, cao), layout="constrained")
    hinh.get_layout_engine().set(w_pad=0.12, h_pad=0.12)
    hinh.suptitle(tieu_de, fontsize=17, weight="bold", color="#15334B")
    hinh.supxlabel(ghi_chu, fontsize=10, color="#40576B")
    cac_truc = hinh.subplots(1, so_cot, squeeze=False)[0]
    for truc in cac_truc:
        truc.spines[:].set_visible(False)
        truc.set_axisbelow(True)
        truc.tick_params(labelsize=11, colors="#263F55", length=0, pad=6)
    return hinh, cac_truc

def _thieu_du_lieu(truc):
    """
    Hiển thị thông báo khi không đủ dữ liệu để vẽ biểu đồ.

    Tham số:
        truc (Axes): Đối tượng trục biểu đồ của Matplotlib cần hiển thị thông báo thiếu dữ liệu.

    Trả về:
        None: Không trả về giá trị, chỉ thay đổi nội dung hiển thị trên trục biểu đồ.

    Ngoại lệ:
        Không có ngoại lệ được xử lý riêng trong hàm.
    """
    truc.set_axis_off()
    truc.text(0.5, 0.5, "Chưa đủ dữ liệu để so sánh", transform=truc.transAxes, ha="center")

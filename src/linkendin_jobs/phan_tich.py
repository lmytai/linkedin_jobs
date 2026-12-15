import json
from numbers import Integral

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuKhongHopLeError, _kiem_tra_bang

CAP = "formatted_experience_level"
NGANH = "industry_name"
LUONG = "luong_trung_vi_usd_nam"
MUC_LUONG = ["min_salary", "med_salary", "max_salary"]


class PhanTichLinkedIn:
    """Tổng hợp số tin, độ phủ và lương theo cùng bộ quy tắc.

    Tham số:
        cau_hinh: cấu hình đã kiểm tra, mặc định đọc YAML dự án.
    Trả về:
        Bộ phân tích dùng chung cho bước xuất bảng và vẽ.
    Ngoại lệ:
        DuLieuKhongHopLeError nếu cấu hình mặc định không hợp lệ.
    """
    def __init__(self, cau_hinh: CauHinh | None = None):
        """
        Khởi tạo đối tượng phân tích với cấu hình của dự án.

        Tham số:
            cau_hinh (CauHinh | None): Đối tượng cấu hình được truyền vào.
            Nếu là None, tự động đọc cấu hình từ file YAML.

        Ngoại lệ:
            DuLieuKhongHopLeError: Nếu cấu hình YAML mặc định không hợp lệ.
        """
        if cau_hinh is None:
            self.cau_hinh = CauHinh.tu_yaml()
        else:
            self.cau_hinh = cau_hinh

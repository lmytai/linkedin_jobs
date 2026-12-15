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

    @staticmethod
    def _kiem_tra_nguong(n: int):
        """
        Kiểm tra ngưỡng số tin có lương tối thiểu trong phân tích.

        Tham số:
            n (int): Ngưỡng số tin có lương tối thiểu, phải là số nguyên dương và không phải kiểu bool.

        Ngoại lệ:
            DuLieuKhongHopLeError: Nếu n không phải số nguyên dương hoặc là giá trị bool.
        """
        if isinstance(n, bool) or not isinstance(n, Integral) or n < 1:
            raise DuLieuKhongHopLeError("Ngưỡng số tin phải là số nguyên dương")

    @staticmethod
    def _lay_ten_nganh(gia_tri: str | list[dict] | None) -> list[str]:
        """
        Trích xuất danh sách tên ngành từ dữ liệu industries.

        Tham số:
            gia_tri: Chuỗi JSON, danh sách các dictionary chứa industry_name hoặc giá trị thiếu.

        Trả về:
            list[str]: Danh sách tên ngành không trùng lặp, đã loại bỏ khoảng trắng ở hai đầu.
            Trả về danh sách rỗng nếu dữ liệu thiếu hoặc rỗng.

        Ngoại lệ:
            DuLieuKhongHopLeError: Khi JSON sai cú pháp,
            dữ liệu không phải danh sách hoặc phần tử
            trong danh sách không phải dictionary.
        """
        if isinstance(gia_tri, str):
            if not gia_tri.strip():
                return []
            try:
                gia_tri = json.loads(gia_tri)
            except json.JSONDecodeError as loi:
                raise DuLieuKhongHopLeError("Cột industries chứa JSON sai cú pháp.") from loi
        if not isinstance(gia_tri, list):
            if pd.api.types.is_scalar(gia_tri) and pd.isna(gia_tri):
                return []
            raise DuLieuKhongHopLeError("industries phải là danh sách JSON")
        ten = []
        for muc in gia_tri:
            if not isinstance(muc, dict):
                raise DuLieuKhongHopLeError("Mỗi ngành phải là một đối tượng JSON")
            nganh = muc.get(NGANH)
            if isinstance(nganh, str) and nganh.strip():
                ten.append(nganh.strip())

        ten_khong_trung = []
        set_ten_khong_trung = set()
        for nganh in ten:
            if nganh not in set_ten_khong_trung:
                ten_khong_trung.append(nganh)
                set_ten_khong_trung.add(nganh)

        return ten_khong_trung

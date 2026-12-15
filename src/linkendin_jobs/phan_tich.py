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

    def _chuan_bi(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Chuẩn bị bảng tin tuyển dụng để tính thống kê.

        Tham số:
            df: bảng tin tuyển dụng đã làm sạch.
        Trả về:
            Bản sao của bảng có cột lương dùng để tính thống kê và cột
            đánh dấu tin có thông tin lương.
        Ngoại lệ:
            DuLieuKhongHopLeError khi bảng rỗng, thiếu cột bắt buộc,
            có tên cột trùng hoặc có job_id bị thiếu hay trùng.
        """
        muc = self.cau_hinh["phan_tich"] 
        sach = self.cau_hinh["lam_sach"] 
        _kiem_tra_bang(df, ["job_id"])
        if "normalized_salary" in df:  
            _kiem_tra_bang(df, ["currency"]) 
        elif "annual_salary_usd" not in df: 
            raise DuLieuKhongHopLeError("Thiếu cột bắt buộc: normalized_salary")
        if df.job_id.isna().any() or not df.job_id.is_unique:
            raise DuLieuKhongHopLeError("Mỗi job_id phải có đúng một dòng và không được thiếu")

        tin = df.reset_index(drop=True).copy() 
        if "normalized_salary" in tin: 
            luong = pd.to_numeric(tin["normalized_salary"], errors="coerce").astype(float)
            usd = tin["currency"].astype("string").str.strip().str.upper().eq(sach["tien_te"])
            tin["_luong"] = luong.where(
                usd & luong.between(muc["luong_min"], muc["luong_max"])
            )
        else:
            luong = pd.to_numeric(tin["annual_salary_usd"], errors="coerce").astype(float)
            tin["_luong"] = luong.where(np.isfinite(luong) & luong.gt(0))
        cot = tin.columns.intersection(MUC_LUONG) 
        if len(cot):
            muc_luong = tin[cot].apply(pd.to_numeric, errors="coerce") 
            tin["_co_muc"] = np.isfinite(muc_luong).any(axis=1)
        else:
            tin["_co_muc"] = np.isfinite(luong)
        if CAP in tin:
            tin[CAP] = (
                tin[CAP]
                .astype("string")
                .str.strip()
                .replace("", sach["cap_khong_ro"])
                .fillna(sach["cap_khong_ro"])
            )
            tin["_cap_gop"] = tin[CAP].replace(
                dict.fromkeys(muc["cap_quan_ly"], muc["nhan_quan_ly"])
            )
        if "company_size" in tin:
            tin["company_size"] = pd.to_numeric(tin.company_size, errors="coerce")
            if "company_id" in tin and tin.company_id.notna().any():
                dem = (
                    tin.groupby(["company_id", "company_size"])
                    .size()
                    .rename("n")
                    .reset_index()
                )
                pho_bien = dem.sort_values(
                    ["n", "company_size"], ascending=[False, True]
                ).drop_duplicates("company_id")
                tin["company_size"] = tin.company_id.map(
                    pho_bien.set_index("company_id").company_size
                ).fillna(tin["company_size"])
        return tin

    @staticmethod
    def _tach_nganh(tin: pd.DataFrame) -> pd.DataFrame:
        """
        Tách danh sách ngành nghề của mỗi tin tuyển dụng thành các dòng riêng.

        Tham số:
            tin (pd.DataFrame): Bảng dữ liệu tin tuyển dụng chứa cột industries.

        Trả về:
            pd.DataFrame: Bảng dữ liệu sau khi tách ngành, mỗi dòng tương ứng với một ngành của tin tuyển dụng.

        Ngoại lệ:
            DuLieuKhongHopLeError: Khi thiếu cột industries
            hoặc dữ liệu ngành có cấu trúc không hợp lệ.
        """
        _kiem_tra_bang(tin, ["industries"])
        nhanh = tin.assign(industry_name=tin["industries"].map(PhanTichLinkedIn._lay_ten_nganh))
        return nhanh.explode(NGANH).dropna(subset=[NGANH]).reset_index(drop=True)

    @staticmethod
    def _tong_hop(tin: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """
        Tổng hợp số tin và thông tin lương theo các cột nhóm.

        Tham số:
            tin (pd.DataFrame): Bảng dữ liệu tin tuyển dụng chứa job_id, _luong và _co_muc.
            theo (list[str]): Danh sách tên các cột dùng để gom nhóm dữ liệu.

        Trả về:
            pd.DataFrame: Bảng thống kê theo từng nhóm, gồm:
                - so_tin: Tổng số tin tuyển dụng.
                - so_tin_co_luong: Số tin có lương hợp lệ.
                - luong_trung_vi_usd_nam: Lương trung vị.
                - so_tin_co_thong_tin_luong: Số tin có thông tin lương.
                - ty_le_co_luong: Tỷ lệ tin có lương hợp lệ.
                - do_phu: Tỷ lệ tin có thông tin lương.
        """

        bang = tin.groupby(theo, dropna=False, observed=True, as_index=False).agg(
            so_tin=("job_id", "size"),
            so_tin_co_luong=("_luong", "count"),
            luong_trung_vi_usd_nam=("_luong", "median"),
            so_tin_co_thong_tin_luong=("_co_muc", "sum"),
        )
        bang["ty_le_co_luong"] = bang.so_tin_co_luong / bang.so_tin
        bang["do_phu"] = bang.so_tin_co_thong_tin_luong / bang.so_tin
        return bang
        

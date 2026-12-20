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

    
    @staticmethod
    def _quy_mo(tin, nguong, cap_so_sanh):
        """
        Thống kê tin tuyển dụng, công ty và lương theo quy mô.
    
        Tham số:
            tin: bảng tin đã chuẩn bị để phân tích.
            nguong: số tin có lương tối thiểu của mỗi nhóm trong bảng lương.
            cap_so_sanh: các cấp kinh nghiệm cần so sánh lương.
        Trả về:
            Bảng số tin và số công ty theo quy mô, và bảng lương trung vị
            theo quy mô và cấp kinh nghiệm cho các nhóm đạt ngưỡng.
        Ngoại lệ:
            KeyError nếu thiếu cột cần dùng.
        """
        
        co_ma = tin.dropna(subset=["company_size", "company_id"])
        bang = co_ma.groupby("company_size").agg(
            so_tin=("job_id", "size"), so_cong_ty=("company_id", "nunique")
        )
        bang["ty_trong_tin"] = bang.so_tin / bang.so_tin.sum()
        bang["ty_trong_cong_ty"] = bang.so_cong_ty / bang.so_cong_ty.sum()
        bang["tin_moi_cong_ty"] = bang.so_tin / bang.so_cong_ty
        mau = co_ma.loc[co_ma[CAP].isin(cap_so_sanh)].dropna(subset=["_luong"])
        luong = mau.groupby(["company_size", CAP]).agg(
            so_tin_co_luong=("job_id", "size"),
            so_cong_ty=("company_id", "nunique"),
            luong_trung_vi_usd_nam=("_luong", "median"),
        ).reset_index()
        return bang, luong.loc[luong["so_tin_co_luong"].ge(nguong)].reset_index(drop=True)

    
    @staticmethod
    def _so_sanh(bang_quy_mo: pd.DataFrame, nguong_co_luong: int) -> pd.DataFrame:
        """
        Thống kê tin tuyển dụng, công ty và lương theo quy mô.
        
        Tham số:
            tin: bảng tin đã chuẩn bị để phân tích.
            nguong: số tin có lương tối thiểu của mỗi nhóm trong bảng lương.
            cap_so_sanh: các cấp kinh nghiệm cần so sánh lương.
        Trả về:
            Bảng số tin và số công ty theo quy mô, và bảng lương trung vị
            theo quy mô và cấp kinh nghiệm cho các nhóm đạt ngưỡng.
        Ngoại lệ:
            KeyError nếu thiếu cột cần dùng.
        """
        cot_nhom = [NGANH, CAP]
        dat_nguong = bang_quy_mo.loc[
            bang_quy_mo["company_size"].notna()
            & bang_quy_mo["so_tin_co_luong"].ge(nguong_co_luong)
        ]

        cac_so_sanh = []
        for (nganh, kinh_nghiem), nhom in dat_nguong.groupby(cot_nhom):
            if len(nhom) < 2:
                continue

            da_xep = nhom.sort_values(["luong_trung_vi_usd_nam", "company_size"])
            thap = da_xep.iloc[0]
            cao = da_xep.iloc[-1]
            trung_vi_thap = thap["luong_trung_vi_usd_nam"]
            trung_vi_cao = cao["luong_trung_vi_usd_nam"]

            cac_so_sanh.append(
                {
                    "industry_name": nganh,
                    "formatted_experience_level": kinh_nghiem,
                    "so_ma_quy_mo_dat_nguong": len(nhom),
                    "ma_quy_mo_trung_vi_thap": thap["company_size"],
                    "so_tin_co_luong_nhom_thap": thap["so_tin_co_luong"],
                    "trung_vi_thap_usd_nam": trung_vi_thap,
                    "ma_quy_mo_trung_vi_cao": cao["company_size"],
                    "so_tin_co_luong_nhom_cao": cao["so_tin_co_luong"],
                    "trung_vi_cao_usd_nam": trung_vi_cao,
                    "chenh_lech_usd_nam": trung_vi_cao - trung_vi_thap,
                }
            )

        return pd.DataFrame(
            cac_so_sanh,
            columns=[
                *cot_nhom,
                "so_ma_quy_mo_dat_nguong",
                "ma_quy_mo_trung_vi_thap",
                "so_tin_co_luong_nhom_thap",
                "trung_vi_thap_usd_nam",
                "ma_quy_mo_trung_vi_cao",
                "so_tin_co_luong_nhom_cao",
                "trung_vi_cao_usd_nam",
                "chenh_lech_usd_nam",
            ],
        )

    @staticmethod
    def _tom_tat(
        tin: pd.DataFrame, nganh: pd.DataFrame, bang_nhom: pd.DataFrame,
        bang_so_sanh: pd.DataFrame, nguong_co_luong: int
    ) -> dict[str, object]:
        """
        Tổng hợp các chỉ số thống kê và kết quả so sánh lương tuyển dụng.

        Tham số:
            tin (pd.DataFrame): Dữ liệu tin tuyển dụng
            nganh (pd.DataFrame): Dữ liệu tin tuyển dụng theo ngành
            bang_nhom (pd.DataFrame): Bảng thống kê theo ngành và cấp kinh nghiệm,
                gồm số tin, tỷ lệ có lương và lương trung vị.
            bang_so_sanh (pd.DataFrame): Bảng kết quả so sánh lương
                trung vị giữa các nhóm quy mô công ty.
            nguong_co_luong (int): Số tin có lương tối thiểu để
                kết quả trung vị được đưa vào báo cáo.

        Trả về:
            dict[str, object]: Dict chứa số lượng tin, tỷ lệ có thông tin lương,
            ngành và nhóm có nhiều tin nhất, chênh lệch lương giữa các quy mô
            công ty và lương trung vị (USD/năm).
        """
        cot_nhom = [NGANH, CAP]
        ket_qua = {
            "so_tin_toan_mau": len(tin),
            "so_tin_co_thong_tin_luong": int(tin["_co_muc"].sum()),
            "so_tin_co_luong_toan_mau": int(tin["_luong"].count()),
            "so_cap_nganh_kinh_nghiem_so_sanh_duoc": len(bang_so_sanh)
        }

        if not bang_nhom.empty:
            nhieu_tin = bang_nhom.sort_values(["so_tin", *cot_nhom], ascending=[False, True, True]).iloc[0]

            dau = nganh.groupby(NGANH).size().sort_values(ascending=False, kind="stable")
            ket_qua["nganh_nhieu_tin_nhat"] = str(dau.index[0])
            ket_qua["so_tin_nganh_nhieu_nhat"] = int(dau.iloc[0])
            ket_qua["nganh_cua_nhom_nhieu_tin_nhat"] = str(nhieu_tin[NGANH])
            ket_qua["kinh_nghiem_nhom_nhieu_tin_nhat"] = str(nhieu_tin[CAP]) 
            ket_qua["so_tin_nhom_nhieu_tin_nhat"] = int(nhieu_tin["so_tin"])
            ket_qua["so_tin_co_luong_nhom_nhieu_tin_nhat"] = int(nhieu_tin["so_tin_co_luong"])
            ket_qua["ty_le_co_luong_nhom_nhieu_tin_nhat"] = float(nhieu_tin["ty_le_co_luong"])
            trung_vi = nhieu_tin[LUONG]
            ket_qua["trung_vi_luong_nhom_nhieu_tin_nhat_usd_nam"] = float(trung_vi) if nhieu_tin["so_tin_co_luong"] >= nguong_co_luong else "Không đủ mẫu"

        if not bang_so_sanh.empty:
            chenh_lech_lon_nhat = bang_so_sanh.sort_values(["chenh_lech_usd_nam", *cot_nhom], ascending=[False, True, True]).iloc[0]

            for cot in ("ma_quy_mo_trung_vi_thap", "ma_quy_mo_trung_vi_cao", "so_tin_co_luong_nhom_thap", "so_tin_co_luong_nhom_cao"):
                ket_qua[cot] = int(chenh_lech_lon_nhat[cot])
            for cot in ("trung_vi_thap_usd_nam", "trung_vi_cao_usd_nam"):
                ket_qua[cot] = float(chenh_lech_lon_nhat[cot])
            ket_qua["nganh_chenh_lech_lon_nhat"] = chenh_lech_lon_nhat[NGANH] 
            ket_qua["kinh_nghiem_chenh_lech_lon_nhat"] = chenh_lech_lon_nhat[CAP] 
            ket_qua["chenh_lech_quy_mo_lon_nhat_usd_nam"] = float(chenh_lech_lon_nhat["chenh_lech_usd_nam"])

        if len(tin):
            ket_qua["ty_le_co_thong_tin_luong"] = float(tin["_co_muc"].mean())
        if tin["_luong"].count() >= nguong_co_luong:
            ket_qua["trung_vi_toan_mau_usd_nam"] = float(tin["_luong"].median())
        return ket_qua

    @staticmethod
    def _theo_nganh(
        nganh: pd.DataFrame, n: int,
        so_nhom: int, muc: dict
    ) -> dict[str, pd.DataFrame]:
        """
        Thống kê và xếp hạng các ngành theo số tin tuyển dụng và lương.

        Tham số:
            nganh (pd.DataFrame): Bảng tin tuyển dụng đã tách ngành.
            n (int): Số tin có lương tối thiểu để được phân tích lương.
            so_nhom (int): Số ngành đứng đầu cần lấy.
            muc (dict): Cấu hình phân tích, chứa cấp kinh nghiệm
                đầu vào trong khóa cap_dau_vao.

        Trả về:
            dict[str, pd.DataFrame]: Dictionary gồm 3 bảng:
                - top_nganh: Các ngành có nhiều tin tuyển dụng nhất.
                - nganh_du_mau: Các ngành có đủ số tin có lương.
                - top_entry: Các ngành có lương trung vị cao nhất
                  ở cấp kinh nghiệm entry.
        """
        tong = PhanTichLinkedIn._tong_hop(nganh, [NGANH]).sort_values("so_tin", ascending=False, kind="stable")
        top = tong.head(so_nhom).copy()
        top.loc[top["so_tin_co_luong"] < n, LUONG] = np.nan
        du = tong.loc[tong["so_tin_co_luong"] >= n].copy()
        tin_dau_vao = nganh[nganh[CAP] == muc["cap_dau_vao"]]
        dau_vao = PhanTichLinkedIn._tong_hop(tin_dau_vao, [NGANH])
        dau_vao = dau_vao[dau_vao["so_tin_co_luong"] >= n].sort_values([LUONG, "so_tin"], ascending=False)
        return {
            "top_nganh": top,
            "nganh_du_mau": du,
            "top_entry": dau_vao.head(so_nhom),
        }
        
    @staticmethod
    def _theo_cap(tin, nganh, top, n, cap_bac):
        """
        Thống kê cơ cấu kinh nghiệm và lương theo cấp.
    
        Tham số:
            tin: bảng tin đã chuẩn bị để phân tích.
            nganh: bảng tin đã tách theo ngành.
            top: bảng các ngành được chọn để tính cơ cấu.
            n: số tin có lương hợp lệ tối thiểu để hiển thị trung vị
                và giữ dữ liệu lương của một cấp.
            cap_bac: danh sách cấp kinh nghiệm theo thứ tự hiển thị.
        Trả về:
            Cơ cấu kinh nghiệm theo ngành và toàn mẫu, bảng thống kê
            theo cấp và dữ liệu lương dùng để vẽ phân bố.
        Ngoại lệ:
            KeyError nếu bảng thiếu cột cần dùng.
        """
        cap = tin.loc[tin[CAP].isin(cap_bac)]
        luong = cap.dropna(subset=["_luong"])
        co_cau = pd.crosstab(nganh[NGANH], nganh[CAP]).reindex(top[NGANH])
        co_cau = co_cau.reindex(columns=sorted(set(tin[CAP]) | set(cap_bac)), fill_value=0)
        co_cau.loc["Toàn mẫu"] = (
            tin[CAP].value_counts().reindex(co_cau.columns, fill_value=0)
        )
        co_cau = co_cau.div(co_cau.sum(axis=1), axis=0)
        co_cau = co_cau[cap_bac + [c for c in co_cau if c not in cap_bac]]
        theo_cap = PhanTichLinkedIn._tong_hop(tin, [CAP]).set_index(CAP)
        theo_cap = theo_cap.reindex(co_cau.columns.intersection(theo_cap.index))
        theo_cap.loc[theo_cap.so_tin_co_luong < n, LUONG] = np.nan
        return {
            "co_cau": co_cau,
            "theo_cap": theo_cap,
            "luong_theo_cap": luong.loc[
                luong[CAP].isin(theo_cap.index[theo_cap.so_tin_co_luong >= n]),
                ["job_id", CAP, "_luong"],
            ].rename(columns={"_luong": "normalized_salary"}),
        }
        
    @staticmethod
    def _bang_cheo(
        tin: pd.DataFrame, nganh: pd.DataFrame, top: pd.DataFrame,
        quy_mo: pd.DataFrame, n: int, cap_gop: list[str]
    ) -> dict[str, pd.DataFrame]:
        """
        Tạo các bảng chéo thống kê lương và độ phủ thông tin lương.

        Tham số:
            tin (pd.DataFrame): Bảng tin tuyển dụng.
            nganh (pd.DataFrame): Bảng tin đã tách theo ngành.
            top (pd.DataFrame): Bảng các ngành đứng đầu.
            quy_mo (pd.DataFrame): Bảng thống kê theo quy mô công ty.
            n (int): Ngưỡng số tin tối thiểu để hiển thị kết quả.
            cap_gop (list[str]): Danh sách các cấp kinh nghiệm
                sau khi gộp nhóm quản lý.

        Trả về:
            dict[str, pd.DataFrame]: Dictionary gồm 4 bảng:
                - luong_nganh_cap: Lương trung vị theo ngành và cấp.
                - so_mau_nganh_cap: Số tin có lương theo ngành và cấp.
                - do_phu_quy_mo_cap: Tỷ lệ có thông tin lương theo quy mô công ty và cấp kinh nghiệm.
                - so_mau_do_phu: Tổng số tin theo quy mô công ty và cấp kinh nghiệm.
        """
        giao = nganh.loc[nganh[NGANH].isin(top[NGANH]) & nganh["_cap_gop"].isin(cap_gop)]
        nhom_luong = giao.groupby([NGANH, "_cap_gop"])["_luong"]
        thu_tu = top.sort_values(LUONG, ascending=False)[NGANH]
        dem = (nhom_luong.count().unstack().reindex(index=thu_tu, columns=cap_gop).fillna(0).astype(int))
        nhiet = nhom_luong.median().unstack().reindex_like(dem).where(dem >= n)
        phu = tin[tin["_cap_gop"].isin(cap_gop)].groupby(["company_size", "_cap_gop"])["_co_muc"]
        dem_phu = (
            phu.size()
            .unstack()
            .reindex(index=quy_mo.index, columns=cap_gop)
            .fillna(0)
            .astype(int)
        )
        ty_le = phu.mean().unstack().reindex_like(dem_phu).where(dem_phu >= n)
        return {
            "luong_nganh_cap": nhiet,
            "so_mau_nganh_cap": dem,
            "do_phu_quy_mo_cap": ty_le,
            "so_mau_do_phu": dem_phu,
        }

    def _tong_hop_chinh(self, tin: pd.DataFrame, nganh: pd.DataFrame, nguong: int) -> dict:
        """
            Tổng hợp các bảng thống kê và kết quả so sánh lương chính.

            Tham số:
                tin (pd.DataFrame): Bảng dữ liệu tin tuyển dụng.
                nganh (pd.DataFrame): Bảng dữ liệu tin tuyển dụng đã tách theo ngành.
                nguong (int): Số tin có lương tối thiểu để một nhóm quy mô được tham gia so sánh.

            Trả về:
                dict: Dictionary gồm 4 thành phần:
                    - nganh_kinh_nghiem: Bảng thống kê theo ngành và cấp kinh nghiệm.
                    - theo_quy_mo: Bảng thống kê theo ngành, cấp kinh nghiệm và quy mô công ty.
                    - so_sanh_quy_mo: Bảng so sánh lương trung vị giữa các nhóm quy mô công ty.
                    - ket_qua: Các chỉ số thống kê tổng hợp và kết quả đối chiếu theo những ngưỡng khác nhau.

            Ngoại lệ:
                DuLieuKhongHopLeError: Khi dữ liệu đầu vào không đúng yêu cầu.
        """
        _kiem_tra_bang(tin, [CAP, "company_size"])
        nhom = self._tong_hop(nganh, [NGANH, CAP])
        quy_mo = self._tong_hop(nganh, [NGANH, CAP, "company_size"])
        so_sanh = self._so_sanh(quy_mo, nguong)
        ket_qua = self._tom_tat(tin, nganh, nhom, so_sanh, nguong)
        ket_qua["nguong_co_luong"] = int(nguong)
        for moc in self.cau_hinh["phan_tich"]["nguong_doi_chieu"]:
            doi_chieu = so_sanh if moc == nguong else self._so_sanh(quy_mo, moc)
            ket_qua[f"so_cap_nguong_{moc}"] = len(doi_chieu)
            if not doi_chieu.empty:
                cao = doi_chieu.loc[doi_chieu["chenh_lech_usd_nam"].idxmax()]
                ket_qua[f"chenh_lech_max_nguong_{moc}_usd_nam"] = float(cao["chenh_lech_usd_nam"])
                ket_qua[f"nganh_nguong_{moc}"] = str(cao[NGANH])
                ket_qua[f"cap_nguong_{moc}"] = str(cao[CAP])
        return {
            "nganh_kinh_nghiem": nhom,
            "theo_quy_mo": quy_mo,
            "so_sanh_quy_mo": so_sanh,
            "ket_qua": ket_qua,
        }

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tổng hợp số tin và lương theo các cột được chọn.

        Tham số:
            df: bảng tin tuyển dụng đã làm sạch.
            theo: danh sách tên cột dùng để gom nhóm, chẳng hạn
                cấp kinh nghiệm hoặc tên ngành.
        Trả về:
            Bảng thống kê của từng nhóm, gồm số tin, số tin có
            lương hợp lệ, lương trung vị và tỷ lệ tin có thông tin lương.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu danh sách cột hoặc dữ liệu
            đầu vào không hợp lệ.
        """
        if (
                not isinstance(theo, list)
                or not theo
                or not all(isinstance(cot, str) for cot in theo)
                or len(theo) != len(set(theo))
        ):
            raise DuLieuKhongHopLeError(
                "theo phải là danh sách tên cột khác nhau, không rỗng."
            )

        cot_can_co = ["industries" if cot == NGANH else cot for cot in theo]
        _kiem_tra_bang(df, cot_can_co)

        tin = self._chuan_bi(df)
        mau = self._tach_nganh(tin) if NGANH in theo else tin
        return self._tong_hop(mau, theo)

    def tra_loi_cau_hoi(
            self, df: pd.DataFrame, nguong_co_luong: int
    ) -> dict[str, object]:
        """Tóm tắt kết quả phân tích tin tuyển dụng.

        Tham số:
            df: bảng tin tuyển dụng đã làm sạch.
            nguong_co_luong: số tin có lương hợp lệ tối thiểu
                để tính hoặc so sánh lương trung vị.
        Trả về:
            Từ điển chứa số liệu toàn mẫu, ngành có nhiều tin nhất
            và kết quả so sánh lương theo quy mô khi đủ dữ liệu.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu dữ liệu đầu vào không hợp lệ
            hoặc nguong_co_luong không phải số nguyên dương.
        """
        self._kiem_tra_nguong(nguong_co_luong)
        tin = self._chuan_bi(df)
        nganh = self._tach_nganh(tin)
        return self._tong_hop_chinh(tin, nganh, nguong_co_luong)["ket_qua"]
    def lap_bang(self, df: pd.DataFrame, n: int | None = None) -> dict:
        """
        Tạo các bảng thống kê và kết quả phân tích tin tuyển dụng.
    
        Tham số:
            df (pd.DataFrame): Bảng dữ liệu tin tuyển dụng đã làm sạch.
            n (int | None): Ngưỡng số tin có lương tối thiểu.
                Nếu là None, lấy ngưỡng từ cấu hình.
    
        Trả về:
            dict[str, object]: Dictionary chứa các bảng thống kê
                theo ngành, cấp kinh nghiệm, quy mô công ty,
                kết quả so sánh lương và các tham số phân tích.
                Các bảng được sử dụng để xuất CSV, JSON và biểu đồ.
    
        Ngoại lệ:
            DuLieuKhongHopLeError: Khi dữ liệu không đúng lược đồ hoặc ngưỡng số tin không hợp lệ.
        """
        muc = self.cau_hinh["phan_tich"]
        if n is None:
            n = muc["nguong_co_luong"]
        self._kiem_tra_nguong(n)
        so_nhom = self.cau_hinh["bieu_do"]["so_nhom"]
        cap_bac = self.cau_hinh["lam_sach"]["cap_bac"]
        cap_gop = [*muc["cap_so_sanh"], muc["nhan_quan_ly"]]
        _kiem_tra_bang(df, [CAP, "company_size", "industries"])
        if "company_id" not in df:
            df = df.assign(company_id=None)
        tin = self._chuan_bi(df)
        nganh = self._tach_nganh(tin)
        xep_hang = self._theo_nganh(nganh, n, so_nhom, muc)
        top = xep_hang["top_nganh"]
        quy_mo, luong_quy_mo = self._quy_mo(tin, n, muc["cap_so_sanh"])
        return {
            **self._tong_hop_chinh(tin, nganh, n),
            **xep_hang,
            **self._theo_cap(tin, nganh, top, n, cap_bac),
            **self._bang_cheo(tin, nganh, top, quy_mo, n, cap_gop),
            "cap_bac": cap_bac,
            "tham_so": muc,
            "nguong": n,
            "quy_mo": quy_mo,
            "luong_quy_mo": luong_quy_mo,
        }


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """
    Tổng hợp số tin tuyển dụng và thông tin lương theo nhóm.

    Tham số:
        df (pd.DataFrame): Bảng dữ liệu tin tuyển dụng đã làm sạch.
        theo (list[str]): Danh sách các cột dùng để nhóm dữ liệu.

    Trả về:
        pd.DataFrame: Bảng thống kê gồm số tin tuyển dụng, số tin có lương, lương trung vị và độ phủ thông tin lương.

    Ngoại lệ:
        DuLieuKhongHopLeError: Khi thiếu cột bắt buộc, cột nhóm không hợp lệ hoặc mã tin không hợp lệ.
    """
    return PhanTichLinkedIn().tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """
    Tóm tắt kết quả phân tích tuyển dụng.

    Tham số:
        df (pd.DataFrame): Bảng dữ liệu tin tuyển dụng đã làm sạch.

    Trả về:
        dict[str, object]: Dictionary chứa các chỉ số tổng hợp
            về số tin, thông tin lương, ngành nghề, cấp kinh nghiệm
            và kết quả so sánh lương giữa các quy mô công ty.

    Ngoại lệ:
        DuLieuKhongHopLeError: Khi dữ liệu đầu vào hoặc ngưỡng số tin có lương không hợp lệ.
    """
    pt = PhanTichLinkedIn()
    nguong_co_luong = pt.cau_hinh["phan_tich"]["nguong_co_luong"]
    return pt.tra_loi_cau_hoi(df, nguong_co_luong)

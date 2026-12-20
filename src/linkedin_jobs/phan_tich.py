"""Phân tích tin LinkedIn. Tỷ lệ dạng 0–1, lương theo USD/năm.

PhanTichLinkedIn.lap_bang trả về bảng thống kê mô tả cho biểu đồ. tra_loi_cau_hoi
trả về các số liệu vô hướng cho mục ket_qua trong tom_tat.json.
"""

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

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Chọn cấu hình dùng để tổng hợp và so sánh.

        Tham số:
            cau_hinh: cấu hình đã kiểm tra, mặc định đọc YAML của dự án.
        Trả về:
            Không có.
        Ngoại lệ:
            DuLieuKhongHopLeError hoặc OSError nếu cấu hình mặc định không đọc được.
        """
        self.cau_hinh = cau_hinh or CauHinh.tu_yaml()

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Đếm mỗi tin một lần trong từng nhóm.

        Tham số:
            df: bảng sạch.
            theo: các cột nhóm, có thể gồm industry_name từ industries.
        Trả về:
            Bảng thống kê chưa áp ngưỡng số tin có lương.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu cột nhóm không hợp lệ.
        """
        if (not isinstance(theo, list) or not theo or not all(isinstance(x, str) for x in theo)
                or len(theo) != len(set(theo))):
            raise DuLieuKhongHopLeError("theo phải là danh sách tên cột khác nhau, không rỗng.")
        _kiem_tra_bang(df, ["industries" if cot == NGANH else cot for cot in theo])
        tin = self._chuan_bi(df)
        mau = self._tach_nganh(tin) if NGANH in theo else tin
        return self._tong_hop(mau, theo)

    def tra_loi_cau_hoi(
        self,
        df: pd.DataFrame,
        nguong_co_luong: int,
    ) -> dict[str, object]:
        """Trả lời câu hỏi bằng thống kê mô tả.

        Tham số:
            df: bảng sạch.
            nguong_co_luong: số tin có lương hợp lệ tối thiểu.
        Trả về:
            Số liệu toàn mẫu và các nhóm dẫn đầu.
        Ngoại lệ:
            DuLieuKhongHopLeError khi sai lược đồ hoặc ngưỡng.
        """
        self._kiem_tra_nguong(nguong_co_luong)
        tin = self._chuan_bi(df)
        nganh = self._tach_nganh(tin)
        return self._tong_hop_chinh(tin, nganh, nguong_co_luong)["ket_qua"]

    def lap_bang(
        self, df: pd.DataFrame, n: int | None = None
    ) -> dict:
        """Tính kết quả chính và các bảng hỗ trợ từ cùng một mẫu sạch.

        Tham số:
            df: bảng sạch.
            n: số tin có lương tối thiểu, mặc định lấy từ cấu hình.
        Trả về:
            Các bảng dùng chung cho CSV, JSON và hình.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu dữ liệu hoặc ngưỡng mẫu không hợp lệ.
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

    @staticmethod
    def _kiem_tra_nguong(n: object) -> None:
        """Yêu cầu ngưỡng cỡ mẫu là số nguyên dương, không nhận cờ Boolean."""
        if isinstance(n, bool) or not isinstance(n, Integral) or n < 1:
            raise DuLieuKhongHopLeError("Ngưỡng số tin phải là số nguyên dương")

    def _chuan_bi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Kiểm tra mã tin, xác định mẫu lương và chuẩn bị các cột phân nhóm."""
        muc = self.cau_hinh["phan_tich"]
        sach = self.cau_hinh["lam_sach"]
        _kiem_tra_bang(df, ["job_id"])
        if "normalized_salary" in df:
            _kiem_tra_bang(df, ["currency"])
        elif "annual_salary_usd" not in df:
            raise DuLieuKhongHopLeError("Thiếu cột bắt buộc: normalized_salary")
        if df.job_id.isna().any() or not df.job_id.is_unique:
            raise DuLieuKhongHopLeError(
                "Mỗi job_id phải có đúng một dòng và không được thiếu"
            )
        tin = df.reset_index(drop=True).copy()
        if "normalized_salary" in tin:
            luong = pd.to_numeric(tin["normalized_salary"], errors="coerce").astype(float)
            usd = tin["currency"].astype("string").str.strip().str.upper().eq(sach["tien_te"])
            tin["_luong"] = luong.where(
                usd & luong.between(muc["luong_min"], muc["luong_max"])
            )
        else:
            # Tương thích bảng cũ đã quy đổi sang USD và lọc từ trước.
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
                # Khi đồng hạng chọn mã nhỏ hơn, giống mode().iloc[0].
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
        """Tạo một dòng cho mỗi cặp tin và tên ngành hợp lệ."""
        _kiem_tra_bang(tin, ["industries"])
        nhanh = tin.assign(industry_name=tin.industries.map(PhanTichLinkedIn._lay_ten_nganh))
        return nhanh.explode(NGANH).dropna(subset=[NGANH]).reset_index(drop=True)

    @staticmethod
    def _lay_ten_nganh(gia_tri: object) -> list[str]:
        """Bỏ nhãn ngành trống và trùng, giữ thứ tự xuất hiện đầu tiên."""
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
            nhan = muc.get(NGANH)
            if isinstance(nhan, str) and nhan.strip():
                ten.append(nhan.strip())
        return list(dict.fromkeys(ten))

    @staticmethod
    def _tong_hop(tin: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Đếm tin, tính độ phủ và trung vị lương cho từng nhóm trước khi áp ngưỡng."""
        bang = tin.groupby(theo, dropna=False, observed=True, as_index=False).agg(
            so_tin=("job_id", "size"),
            so_tin_co_luong=("_luong", "count"),
            luong_trung_vi_usd_nam=("_luong", "median"),
            so_tin_co_thong_tin_luong=("_co_muc", "sum"),
        )
        bang["ty_le_co_luong"] = bang.so_tin_co_luong / bang.so_tin
        bang["do_phu"] = bang.so_tin_co_thong_tin_luong / bang.so_tin
        return bang

    def _tong_hop_chinh(self, tin: pd.DataFrame, nganh: pd.DataFrame, nguong: int) -> dict:
        """Tạo các bảng chính và kiểm tra độ nhạy với ngưỡng cỡ mẫu trong YAML."""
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

    @staticmethod
    def _so_sanh(bang_quy_mo: pd.DataFrame, nguong_co_luong: int) -> pd.DataFrame:
        """So hai mã quy mô có trung vị cao nhất và thấp nhất trong mỗi nhóm đủ mẫu."""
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
        bang_so_sanh: pd.DataFrame, nguong_co_luong: int,
    ) -> dict[str, object]:
        """Rút ra chỉ số toàn mẫu, ngành dẫn đầu và nhóm có chênh lệch lớn nhất."""
        cot_nhom = [NGANH, CAP]
        ket_qua = {
            "so_tin_toan_mau": len(tin),
            "so_tin_co_thong_tin_luong": int(tin["_co_muc"].sum()),
            "so_tin_co_luong_toan_mau": int(tin["_luong"].count()),
            "so_cap_nganh_kinh_nghiem_so_sanh_duoc": len(bang_so_sanh),
        }

        if not bang_nhom.empty:
            nhieu_tin = bang_nhom.sort_values(
                ["so_tin", *cot_nhom],
                ascending=[False, True, True],
            ).iloc[0]

            dau = (
                nganh.groupby(NGANH).size().sort_values(ascending=False, kind="stable")
            )
            ket_qua["nganh_nhieu_tin_nhat"] = str(dau.index[0])
            ket_qua["so_tin_nganh_nhieu_nhat"] = int(dau.iloc[0])
            ket_qua["nganh_cua_nhom_nhieu_tin_nhat"] = str(nhieu_tin[NGANH])
            ket_qua["kinh_nghiem_nhom_nhieu_tin_nhat"] = nhieu_tin[
                "formatted_experience_level"
            ]
            ket_qua["so_tin_nhom_nhieu_tin_nhat"] = int(nhieu_tin["so_tin"])
            ket_qua["so_tin_co_luong_nhom_nhieu_tin_nhat"] = int(
                nhieu_tin["so_tin_co_luong"]
            )
            ket_qua["ty_le_co_luong_nhom_nhieu_tin_nhat"] = float(
                nhieu_tin["ty_le_co_luong"]
            )

            trung_vi = nhieu_tin["luong_trung_vi_usd_nam"]
            ket_qua["trung_vi_luong_nhom_nhieu_tin_nhat_usd_nam"] = (
                float(trung_vi)
                if nhieu_tin["so_tin_co_luong"] >= nguong_co_luong
                else "Không đủ mẫu"
            )

        if not bang_so_sanh.empty:
            chenhlech_lon_nhat = bang_so_sanh.sort_values(
                ["chenh_lech_usd_nam", *cot_nhom],
                ascending=[False, True, True],
            ).iloc[0]

            for cot in ("ma_quy_mo_trung_vi_thap", "ma_quy_mo_trung_vi_cao",
                        "so_tin_co_luong_nhom_thap", "so_tin_co_luong_nhom_cao"):
                ket_qua[cot] = int(chenhlech_lon_nhat[cot])
            for cot in ("trung_vi_thap_usd_nam", "trung_vi_cao_usd_nam"):
                ket_qua[cot] = float(chenhlech_lon_nhat[cot])
            ket_qua["nganh_chenh_lech_lon_nhat"] = chenhlech_lon_nhat["industry_name"]
            ket_qua["kinh_nghiem_chenh_lech_lon_nhat"] = chenhlech_lon_nhat[
                "formatted_experience_level"
            ]
            ket_qua["chenh_lech_quy_mo_lon_nhat_usd_nam"] = float(
                chenhlech_lon_nhat["chenh_lech_usd_nam"]
            )

        if len(tin):
            ket_qua["ty_le_co_thong_tin_luong"] = float(tin["_co_muc"].mean())
        if tin["_luong"].count() >= nguong_co_luong:
            ket_qua["trung_vi_toan_mau_usd_nam"] = float(tin["_luong"].median())
        return ket_qua

    @staticmethod
    def _theo_nganh(
        nganh: pd.DataFrame, n: int, so_nhom: int, muc: dict
    ) -> dict[str, pd.DataFrame]:
        """Xếp hạng theo số tin và chọn mẫu lương của các ngành đủ quan sát."""
        tong = PhanTichLinkedIn._tong_hop(nganh, [NGANH]).sort_values(
            "so_tin", ascending=False, kind="stable"
        )
        top = tong.head(so_nhom).copy()
        top.loc[top.so_tin_co_luong < n, LUONG] = np.nan
        du = tong.loc[tong.so_tin_co_luong >= n].copy()
        dau_vao = PhanTichLinkedIn._tong_hop(nganh.loc[nganh[CAP].eq(muc["cap_dau_vao"])], [NGANH])
        dau_vao = dau_vao[dau_vao.so_tin_co_luong >= n].sort_values(
            [LUONG, "so_tin"], ascending=False
        )
        return {
            "top_nganh": top,
            "nganh_du_mau": du,
            "top_entry": dau_vao.head(so_nhom),
        }

    @staticmethod
    def _theo_cap(
        tin: pd.DataFrame, nganh: pd.DataFrame, top: pd.DataFrame, n: int, cap_bac: list[str]
    ) -> dict[str, pd.DataFrame]:
        """Tính cơ cấu kinh nghiệm, bảng tổng hợp và dữ liệu dùng cho biểu đồ hộp."""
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
    def _quy_mo(
        tin: pd.DataFrame, nguong: int, cap_so_sanh: list[str]
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Đếm tin và công ty riêng biệt, rồi tính trung vị theo mã và cấp đủ mẫu."""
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
    def _bang_cheo(
        tin: pd.DataFrame, nganh: pd.DataFrame, top: pd.DataFrame,
        quy_mo: pd.DataFrame, n: int, cap_gop: list[str],
    ) -> dict[str, pd.DataFrame]:
        """Lập hai bảng nhiệt, giữ số mẫu và ẩn các ô chưa đủ quan sát."""
        giao = nganh.loc[nganh[NGANH].isin(top[NGANH]) & nganh["_cap_gop"].isin(cap_gop)]
        o = giao.groupby([NGANH, "_cap_gop"])["_luong"]
        thu_tu = top.sort_values(LUONG, ascending=False)[NGANH]
        dem = (
            o.count().unstack().reindex(index=thu_tu, columns=cap_gop).fillna(0).astype(int)
        )
        nhiet = o.median().unstack().reindex_like(dem).where(dem >= n)
        phu = tin[tin["_cap_gop"].isin(cap_gop)].groupby(["company_size", "_cap_gop"])[
            "_co_muc"
        ]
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


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tổng hợp tin và lương theo nhóm.

    Tham số:
        df: bảng sạch với mã tin duy nhất.
        theo: các trường dùng để nhóm.
    Trả về:
        Số tin, độ phủ và trung vị của mỗi nhóm.
    Ngoại lệ:
        DuLieuKhongHopLeError nếu cấu hình, cột nhóm hoặc mã tin không hợp lệ.
        OSError nếu không đọc được tệp cấu hình mặc định.
    """
    return PhanTichLinkedIn().tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tóm tắt kết quả theo cấu hình dự án.

    Tham số:
        df: bảng tin sạch.
    Trả về:
        Số liệu toàn mẫu, nhóm dẫn đầu và so sánh ở các ngưỡng đủ dữ liệu.
    Ngoại lệ:
        DuLieuKhongHopLeError nếu cấu hình, ngưỡng hoặc dữ liệu không hợp lệ.
        OSError nếu không đọc được tệp cấu hình mặc định.
    """
    pt = PhanTichLinkedIn()
    nguong_co_luong = pt.cau_hinh["phan_tich"]["nguong_co_luong"]
    return pt.tra_loi_cau_hoi(df, nguong_co_luong)

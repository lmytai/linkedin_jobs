"""Làm sạch bảng tin tuyển dụng LinkedIn đã hợp nhất."""

import json
import logging

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuKhongHopLeError, _kiem_tra_bang

COT_KINH_NGHIEM = "formatted_experience_level"
COT_LUONG_GOC = ("min_salary", "med_salary", "max_salary")
COT_BAT_BUOC = {
    "job_id",
    "company_id",
    "company_name",
    "title",
    "location",
    "industries",
    "listed_time",
    COT_KINH_NGHIEM,
    "currency",
    "pay_period",
    *COT_LUONG_GOC,
}


class LamSachLinkedIn:
    """Lọc tin theo năm UTC, chuẩn hóa danh mục và xử lý bản ghi trùng.

    Tham số:
        nam: năm cần giữ.
        quy_tac: mục lam_sach trong YAML, mặc định đọc từ dự án.
    Trả về:
        Bộ làm sạch dùng cho một cấu hình.
    Ngoại lệ:
        DuLieuKhongHopLeError khi cấu hình mặc định sai.
    """

    def __init__(self, nam: int, quy_tac: dict | None = None) -> None:
        """Chọn năm UTC và bộ quy tắc xử lý tin.

        Tham số:
            nam: năm UTC cần giữ.
            quy_tac: mục lam_sach đã đọc từ YAML nếu có.
        Trả về:
            Không có.
        Ngoại lệ:
            DuLieuKhongHopLeError hoặc OSError nếu cấu hình mặc định không đọc được.
        """
        self.nam = nam
        self.quy_tac = quy_tac if quy_tac is not None else CauHinh.tu_yaml()["lam_sach"]

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch trên một bản sao của bảng ghép.

        Tham số:
            df: mỗi dòng là một tin từ bước nạp.
        Trả về:
            Bảng có thời gian UTC và mã tin duy nhất.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu sai lược đồ hoặc không còn tin hợp lệ.
        """
        _kiem_tra_bang(df, COT_BAT_BUOC.union(self.quy_tac["cot_doi_chieu"]))
        if df["listed_time"].isna().all():
            raise DuLieuKhongHopLeError("Cột listed_time toàn giá trị thiếu.")

        tin = self._chuan_hoa_khoang_trang(df).drop_duplicates().reset_index(drop=True)
        if tin["job_id"].isna().any() or not tin["job_id"].is_unique:
            raise DuLieuKhongHopLeError("job_id bị thiếu hoặc trùng với nội dung khác nhau.")
        ngay = doc_ngay_utc(tin["listed_time"])
        trong_nam = ngay.dt.year.eq(self.nam)
        if not trong_nam.any():
            raise DuLieuKhongHopLeError(
                f"Không có listed_time hợp lệ trong năm {self.nam} theo UTC. "
                "Kiểm tra lam_sach.nam và đơn vị mili giây của listed_time."
            )
        dung_nam = tin.loc[trong_nam].drop(columns="listed_time")
        dung_nam["listed_at"] = ngay.loc[trong_nam]
        co_cong_ty = self._loc_thieu_cong_ty(dung_nam)
        self._chuan_hoa_danh_muc(co_cong_ty)
        ket_qua = self._loc_tin_trung(co_cong_ty)
        logging.getLogger(__name__).info(
            "lam-sach | trung_hoan_toan=%d | listed_time_thieu_hoac_sai=%d | "
            "ngoai_nam=%d | thieu_cong_ty=%d | nghi_trung=%d",
            len(df) - len(tin), ngay.isna().sum(), (ngay.notna() & ~trong_nam).sum(),
            len(dung_nam) - len(co_cong_ty), len(co_cong_ty) - len(ket_qua),
        )
        if ket_qua.empty:
            raise DuLieuKhongHopLeError(
                f"Mọi tin năm {self.nam} đều thiếu company_id hoặc company_name."
            )
        ket_qua[COT_KINH_NGHIEM] = ket_qua[COT_KINH_NGHIEM].fillna(self.quy_tac["cap_khong_ro"])
        self._chuan_hoa_luong(ket_qua)
        return ket_qua.drop(columns="annual_salary_usd", errors="ignore")

    @staticmethod
    def thong_ke(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Đếm trên các mã tin thực sự giữ lại, không phụ thuộc thứ tự dòng.

        Tham số:
            truoc: bảng ghép.
            sau: bảng sạch cùng lần chạy.
        Trả về:
            Số ô thiếu được điền, bản ghi trùng bị loại, giá trị sai kiểu
            và nhãn đã đổi.
        Ngoại lệ:
            DuLieuKhongHopLeError khi thiếu cột hoặc hai bảng không khớp mã tin.
        """
        _kiem_tra_bang(truoc, COT_BAT_BUOC, "Bảng trước")
        cot_nhan = [COT_KINH_NGHIEM, "currency", "pay_period"]
        _kiem_tra_bang(sau, ["job_id", "listed_at", *cot_nhan], "Bảng sau")
        goc = LamSachLinkedIn._chuan_hoa_khoang_trang(truoc).drop_duplicates()
        ngay = doc_ngay_utc(goc["listed_time"])
        nam = pd.to_datetime(sau["listed_at"], utc=True, errors="coerce").dt.year
        if nam.isna().any():
            raise DuLieuKhongHopLeError("listed_at của bảng sau có giá trị sai.")
        trong_nam = LamSachLinkedIn._loc_thieu_cong_ty(goc.loc[ngay.dt.year.isin(nam)])
        if (not trong_nam["job_id"].is_unique or not sau["job_id"].is_unique
                or not sau["job_id"].isin(trong_nam["job_id"]).all()):
            raise DuLieuKhongHopLeError("job_id hai bảng không khớp hoặc bị trùng.")
        moi = sau.set_index("job_id")
        cu = trong_nam.set_index("job_id").loc[moi.index]
        sai = (goc["listed_time"].notna() & ngay.isna()).sum()
        for cot in _cot_luong(cu):
            sai += (cu[cot].notna() & _so_huu_han(cu[cot]).isna()).sum()
        thieu = cu[COT_KINH_NGHIEM].astype("string").str.strip().fillna("").eq("")
        doi = 0
        for cot in cot_nhan:
            co_nhan = cu[cot].astype("string").str.strip().fillna("").ne("")
            doi += (co_nhan & moi[cot].notna() & cu[cot].ne(moi[cot])).sum()
        return {
            "gia_tri_thieu": int((thieu & moi[COT_KINH_NGHIEM].notna()).sum()),
            "ban_ghi_trung": len(truoc) - len(goc) + len(trong_nam) - len(sau),
            "kieu_sai": int(sai),
            "danh_muc_chuan_hoa": int(doi),
        }

    @staticmethod
    def dien_med_salary(df: pd.DataFrame) -> pd.Series:
        """Tính mức đại diện theo kỳ ghi trong tin.

        Tham số:
            df: bảng có min_salary, med_salary và max_salary.
        Trả về:
            Mức gốc, trung điểm hai cận hoặc cận duy nhất nếu chỉ biết một cận.
        Ngoại lệ:
            DuLieuKhongHopLeError khi thiếu cột hoặc bảng rỗng.
        """
        _kiem_tra_bang(df, COT_LUONG_GOC)
        med = pd.to_numeric(df["med_salary"], errors="coerce")
        hai_can = df[["min_salary", "max_salary"]].apply(pd.to_numeric, errors="coerce")

        gia_tri_thay_the = hai_can.mean(axis=1, skipna=True)
        return med.fillna(gia_tri_thay_the)

    @staticmethod
    def _chuan_hoa_khoang_trang(df: pd.DataFrame) -> pd.DataFrame:
        """Bỏ khoảng trắng hai đầu và gộp khoảng trắng trong tên, tiêu đề."""
        ket_qua = df.copy()
        for cot in ("company_name", "title"):
            ket_qua[cot] = (
                ket_qua[cot]
                .astype("string")
                .str.strip()
                .str.replace(r"\s+", " ", regex=True)
            )
        return ket_qua

    @staticmethod
    def _loc_thieu_cong_ty(df: pd.DataFrame) -> pd.DataFrame:
        """Giữ tin có cả mã và tên công ty."""
        co_ma = df["company_id"].astype("string").str.strip().ne("")
        co_ten = df["company_name"].astype("string").str.strip().ne("")
        return df.loc[co_ma & co_ten].copy()

    def _chuan_hoa_danh_muc(self, df: pd.DataFrame) -> None:
        """Chuẩn hóa nhãn kinh nghiệm, kỳ lương và mã tiền tệ tại chỗ."""
        for cot, khoa in ((COT_KINH_NGHIEM, "cap_bac"), ("pay_period", "ky_luong")):
            nhan = df[cot].astype("string").str.strip().replace("", pd.NA)
            bang_tra = {x.casefold(): x for x in self.quy_tac[khoa]}
            df[cot] = nhan.str.casefold().map(bang_tra).fillna(nhan).astype("string")
        df["currency"] = df["currency"].astype("string").str.strip().str.upper()

    def _loc_tin_trung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ưu tiên tin rõ cấp rồi giữ tin mới nhất trong mỗi cấp của nhóm nghi lặp."""
        ung_vien = self._ung_vien_dang_lai(df)
        cot_nhom = [*self.quy_tac["cot_doi_chieu"], "_tap_ma_nganh"]

        co_kinh_nghiem = ung_vien[COT_KINH_NGHIEM].notna()
        nhom_co_kinh_nghiem = co_kinh_nghiem.groupby(
            [ung_vien[cot] for cot in cot_nhom], sort=False
        ).transform("any")
        bo_vi_thieu = ~co_kinh_nghiem & nhom_co_kinh_nghiem

        con_lai = ung_vien.loc[~bo_vi_thieu].sort_values(
            ["listed_at", "job_id"], ascending=[False, False]
        )
        dong_du = con_lai.duplicated(subset=[*cot_nhom, COT_KINH_NGHIEM])
        chi_muc_bo = ung_vien.index[bo_vi_thieu].union(con_lai.index[dong_du])
        return df.drop(index=chi_muc_bo)

    def _ung_vien_dang_lai(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chọn tin có đủ khóa đối chiếu và ít nhất một mã ngành."""
        cot_doi_chieu = self.quy_tac["cot_doi_chieu"]
        day_du = df[cot_doi_chieu].apply(
            lambda cot: cot.astype("string").str.strip().fillna("").ne("")
        ).all(axis=1)
        ung_vien = df.loc[day_du].copy()
        ung_vien["_tap_ma_nganh"] = ung_vien["industries"].map(self._tap_ma_nganh)
        return ung_vien.loc[ung_vien["_tap_ma_nganh"].map(len).gt(0)]

    @staticmethod
    def _tap_ma_nganh(gia_tri: object) -> tuple[int, ...]:
        """Đọc tập mã ngành từ JSON và đưa về một thứ tự cố định."""
        if pd.api.types.is_scalar(gia_tri) and pd.isna(gia_tri):
            return ()

        try:
            danh_sach = json.loads(gia_tri)
            if not isinstance(danh_sach, list):
                raise DuLieuKhongHopLeError("Cần một danh sách JSON.")

            ma_nganh = set()
            for nganh in danh_sach:
                ma = nganh["industry_id"]
                if type(ma) is not int:
                    raise DuLieuKhongHopLeError("industry_id phải là số nguyên.")
                ma_nganh.add(ma)
        except (TypeError, ValueError, KeyError) as loi:
            raise DuLieuKhongHopLeError(
                "Cột industries phải là danh sách JSON chứa industry_id nguyên."
            ) from loi

        return tuple(sorted(ma_nganh))

    def _chuan_hoa_luong(self, df: pd.DataFrame) -> None:
        """Ép kiểu lương, điền mức đại diện và áp dụng các hiệu chỉnh đã xác minh."""
        for cot in _cot_luong(df):
            df[cot] = _so_huu_han(df[cot])
        thieu = df["med_salary"].isna()
        df["med_salary"] = self.dien_med_salary(df)
        self._sua_luong_da_xac_minh(df)
        logging.getLogger(__name__).info(
            "lam-sach | dien_med_salary=%d", (thieu & df["med_salary"].notna()).sum()
        )

    def _sua_luong_da_xac_minh(self, df: pd.DataFrame) -> None:
        """Sửa các bản ghi USD đã đối chiếu với mô tả trong postings.csv."""
        ma = pd.to_numeric(df["job_id"], errors="coerce")
        thap = pd.to_numeric(df["min_salary"], errors="coerce")
        cao = pd.to_numeric(df["max_salary"], errors="coerce")
        luong_nam = df["currency"].eq(self.quy_tac["tien_te"]) & df["pay_period"].eq(
            self.quy_tac["ky_nam"]
        )

        # Mô tả ghi rõ hai khoảng này theo giờ.
        for job_id, can_duoi, can_tren in self.quy_tac["sua_sang_gio"]:
            chon = luong_nam & ma.eq(job_id) & thap.eq(can_duoi) & cao.eq(can_tren)
            if chon.any():
                df.loc[chon, "pay_period"] = self.quy_tac["ky_gio"]
                df.loc[chon, "normalized_salary"] = (
                    df.loc[chon, "med_salary"] * self.quy_tac["gio_moi_nam"]
                )

        # Tin ghi nhiều khoảng lương năm theo bang. Hai cận 1 USD đều sai.
        for job_id, can_duoi, can_tren in self.quy_tac["bo_luong_sai"]:
            sai = luong_nam & ma.eq(job_id) & thap.eq(can_duoi) & cao.eq(can_tren)
            if sai.any():
                df.loc[sai, _cot_luong(df)] = float("nan")
                logging.getLogger(__name__).info("lam-sach | bo_luong_sai=%d", sai.sum())


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lọc và làm sạch bảng tin.

    Tham số:
        df: bảng trung gian đã ghép.
    Trả về:
        Bảng mới có thời gian đăng theo UTC.
    Ngoại lệ:
        DuLieuKhongHopLeError nếu cấu hình hoặc bảng trung gian không hợp lệ.
        OSError nếu không đọc được tệp cấu hình mặc định.
    """
    cau_hinh = CauHinh.tu_yaml()
    nam = cau_hinh["lam_sach"]["nam"]
    return LamSachLinkedIn(nam=nam, quy_tac=cau_hinh["lam_sach"]).xu_ly(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Thống kê thao tác làm sạch.

    Tham số:
        truoc: bảng trung gian.
        sau: bảng đã xử lý.
    Trả về:
        Bốn số nguyên theo khóa gia_tri_thieu, ban_ghi_trung, kieu_sai
        và danh_muc_chuan_hoa.
    Ngoại lệ:
        DuLieuKhongHopLeError khi hai bảng không đủ dữ liệu đối chiếu.
    """
    return LamSachLinkedIn.thong_ke(truoc, sau)


def doc_ngay_utc(cot: pd.Series) -> pd.Series:
    """Đọc mốc Unix nguyên theo mili giây.

    Tham số:
        cot: cột mốc thời gian gốc.
    Trả về:
        Cột ngày UTC, giá trị thiếu hoặc sai được ghi là NaT.
    Ngoại lệ:
        Không có đối với mốc thời gian thiếu hoặc sai.
    """
    so = _so_huu_han(cot)
    return pd.to_datetime(so.where(so.mod(1).eq(0)), unit="ms", utc=True, errors="coerce")


def kiem_tra_cot(
    bang: str, goc: pd.Series, quy_tac: dict
) -> dict[str, tuple[pd.Series, str]]:
    """Khảo sát giá trị thiếu, lặp, cần chuẩn hóa và sai quy tắc.

    Tham số:
        bang: tên bảng đang khảo sát.
        goc: cột gốc kiểu chuỗi, có tên để chọn quy tắc phù hợp.
        quy_tac: mục lam_sach trong YAML.
    Trả về:
        Từ điển chứa mặt nạ và cách đếm của từng phép kiểm áp dụng được.
        Phép kiểm lặp, kiểu và định dạng bỏ qua ô thiếu.
    Ngoại lệ:
        KeyError nếu cấu hình thiếu danh mục cần kiểm tra.
    """
    cot = goc.name
    chu = goc.str.strip()
    co = chu.notna() & chu.ne("")
    chuan = chu
    cach = "Bỏ khoảng trắng hai đầu"
    mien = _kiem_tra_so(cot, chu)
    if cot in {"company_name", "title"}:
        chuan = chu.str.replace(r"\s+", " ", regex=True)
        cach += " và gộp khoảng trắng bên trong"
    elif cot in {COT_KINH_NGHIEM, "pay_period"}:
        nhan = quy_tac["cap_bac" if cot == COT_KINH_NGHIEM else "ky_luong"]
        tra = {x.casefold(): x for x in nhan}
        chuan = chu.str.casefold().map(tra).fillna(chu)
        cach += " và chuẩn hóa hoa thường theo danh mục"
        mien = chuan.isin(nhan), "Nhãn sau chuẩn hóa phải thuộc " + ", ".join(nhan)
    elif cot in {"country", "currency"}:
        chuan = chu.str.upper()
        cach += " và viết hoa"
        n = 2 if cot == "country" else 3
        mien = chuan.str.fullmatch(f"[A-Z]{{{n}}}"), f"Mã gồm {n} chữ cái Latin"
    elif cot in {"url", "job_posting_url", "application_url"}:
        mien = (
            chu.str.fullmatch(r"(?i)https?://[^/\s]+\S*"),
            "URL HTTP(S) có máy chủ, không có dấu cách",
        )
    elif cot == "posting_domain":
        mien = chu.str.fullmatch(r"[^/\s]+\.[^/\s]+"), "Tên miền có dấu chấm, không kèm đường dẫn"
    elif bang == "postings" and cot in {"zip_code", "fips"}:
        mien = chu.str.fullmatch(r"[0-9]{5}"), "Mã gồm 5 chữ số, giữ số 0 đầu mã"

    # So sánh nguyên văn trên toàn tệp. Không gộp các biến thể trước khi đếm.
    ket_qua = {
        "Thiếu": (~co, "Giá trị thiếu khi đọc CSV hoặc chỉ chứa khoảng trắng"),
        "Lặp dư": (co & goc.duplicated(), "Các lần lặp từ lần thứ hai của giá trị có dữ liệu"),
        "Thuộc nhóm lặp": (
            co & goc.duplicated(keep=False), "Gồm cả lần đầu của giá trị xuất hiện nhiều lần"
        ),
        "Cần chuẩn hóa": (co & goc.ne(chuan), cach),
    }
    if mien is not None:
        hop_le, mo_ta = mien
        ket_qua["Sai quy tắc"] = co & ~hop_le.fillna(False), mo_ta
    return ket_qua


def _cot_luong(df: pd.DataFrame) -> list[str]:
    """Lấy các cột lương hiện diện theo thứ tự dùng để kiểm tra và làm sạch."""
    return [cot for cot in (*COT_LUONG_GOC, "normalized_salary") if cot in df]


def _so_huu_han(cot: pd.Series) -> pd.Series:
    """Chuyển sang số, coi giá trị sai định dạng hoặc vô hạn là thiếu."""
    so = pd.to_numeric(cot, errors="coerce")
    return so.where(np.isfinite(so))


def _kiem_tra_so(cot: str, chu: pd.Series) -> tuple[pd.Series, str] | None:
    """Trả mặt nạ hợp lệ và quy tắc đếm cho các cột có miền số hoặc ngày."""
    ma = {"job_id", "industry_id", "company_id"}
    moc = {"original_listed_time", "listed_time", "expiry", "closed_time"}
    dem = {"views", "applies"}
    co = {"remote_allowed", "sponsored"}
    if cot not in ma | moc | dem | co | {*COT_LUONG_GOC, "normalized_salary", "company_size"}:
        return None
    if cot in moc:
        return doc_ngay_utc(chu).notna(), "Mốc Unix nguyên theo mili giây, chuyển được sang UTC"

    so = pd.to_numeric(chu, errors="coerce")
    huu_han = np.isfinite(so).fillna(False)
    nguyen = huu_han & so.where(huu_han).mod(1).eq(0)
    if cot in ma:
        return nguyen & so.gt(0), "Mã phải là số nguyên dương"
    if cot in dem:
        return nguyen & so.ge(0), "Số đếm phải là số nguyên không âm"
    if cot in co:
        return so.isin([0, 1]), "Chỉ nhận 0 hoặc 1 khi có dữ liệu"
    if cot == "company_size":
        return nguyen & so.between(1, 7), "Mã quy mô phải là số nguyên từ 1 đến 7"
    return huu_han & so.ge(0), "Mức lương phải là số hữu hạn không âm, kiểm tra riêng mức 0"

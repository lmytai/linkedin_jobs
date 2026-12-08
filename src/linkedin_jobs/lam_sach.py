import numpy as np
import pandas as pd

from .nap import LoiNapDuLieu


class LamSachLinkedIn:
    """Lọc tin theo năm và tạo mức lương đại diện cho từng tin."""

    def __init__(
        self,
        nam_phan_tich: int = 2024,
        don_vi_thoi_gian: str = "ms",
        tien_te_luong: str = "USD",
        ky_tra_luong: str = "YEARLY",
    ) -> None:
        self.nam_phan_tich = nam_phan_tich
        self.don_vi_thoi_gian = don_vi_thoi_gian
        self.tien_te_luong = tien_te_luong
        self.ky_tra_luong = ky_tra_luong

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch bảng tin mà không thay đổi DataFrame đầu vào.

        Tham so:
            df: Bảng tin đã nạp, mỗi job_id đại diện cho một tin.

        Tra ve:
            Bảng tin thuộc năm phân tích theo UTC, có cấp độ kinh nghiệm
            chuẩn hóa và lương năm đại diện.

        Ngoai le:
            LoiNapDuLieu: Khi bảng rỗng, thiếu cột hoặc thiếu toàn bộ thời điểm.
        """
        cot_bat_buoc = [
            "job_id", "listed_time", "formatted_experience_level",
            "min_salary", "med_salary", "max_salary", "pay_period", "currency",
        ]
        cot_thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
        if cot_thieu:
            raise LoiNapDuLieu(f"Bảng tin thiếu cột: {', '.join(cot_thieu)}")
        if df.empty:
            raise LoiNapDuLieu("Bảng tin đầu vào rỗng")
        if df["listed_time"].isna().all():
            raise LoiNapDuLieu("Cột listed_time thiếu toàn bộ giá trị")

        thoi_diem_goc = pd.to_numeric(df["listed_time"], errors="coerce")
        listed_at = pd.to_datetime(
            thoi_diem_goc, unit=self.don_vi_thoi_gian, utc=True, errors="coerce"
        )
        trong_nam = listed_at.dt.year.eq(self.nam_phan_tich)
        ket_qua = df.loc[trong_nam].assign(listed_at=listed_at.loc[trong_nam])

        kinh_nghiem = ket_qua["formatted_experience_level"].astype("string")
        kinh_nghiem = kinh_nghiem.str.strip().str.replace(r"\s+", " ", regex=True)
        ket_qua["formatted_experience_level"] = kinh_nghiem.replace(
            "", pd.NA
        ).fillna("Không ghi rõ")
        for cot in ("pay_period", "currency"):
            ket_qua[cot] = ket_qua[cot].astype("string").str.strip().str.upper()

        ket_qua["annual_salary_usd"] = self.tinh_luong_nam_usd(ket_qua)
        return ket_qua

    def tinh_luong_nam_usd(self, df: pd.DataFrame) -> pd.Series:
        """Ưu tiên lương đại diện có sẵn, sau đó lấy trung điểm hai cận."""
        cot_luong = ["min_salary", "med_salary", "max_salary"]
        luong = df[cot_luong].apply(pd.to_numeric, errors="coerce")
        luong = luong.where(np.isfinite(luong) & luong.gt(0))

        luong_min = luong["min_salary"]
        luong_max = luong["max_salary"]
        trung_diem = (luong_min / 2 + luong_max / 2).where(luong_min.le(luong_max))
        luong_dai_dien = luong["med_salary"].fillna(trung_diem)

        dung_ky_va_tien_te = (
            df["pay_period"].eq(self.ky_tra_luong)
            & df["currency"].eq(self.tien_te_luong)
        )
        return luong_dai_dien.where(dung_ky_va_tien_te)

    def thong_ke(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Đếm các giá trị thực sự được xử lý trong khâu làm sạch."""
        cot_danh_muc = ["formatted_experience_level", "pay_period", "currency"]
        cot_doi_chieu = ["job_id", *cot_danh_muc]
        doi_chieu = truoc[cot_doi_chieu].merge(
            sau[cot_doi_chieu], on="job_id", suffixes=("_truoc", "_sau")
        )

        kinh_nghiem_goc = doi_chieu["formatted_experience_level_truoc"].astype("string")
        kinh_nghiem_thieu = kinh_nghiem_goc.isna() | kinh_nghiem_goc.str.strip().eq("")
        da_dien_kinh_nghiem = (
            kinh_nghiem_thieu
            & doi_chieu["formatted_experience_level_sau"].eq("Không ghi rõ")
        )

        so_danh_muc = 0
        for cot in cot_danh_muc:
            goc = doi_chieu[f"{cot}_truoc"].astype("string")
            sach = doi_chieu[f"{cot}_sau"].astype("string")
            co_nhan = goc.notna() & goc.str.strip().ne("")
            so_danh_muc += int((co_nhan & goc.ne(sach)).sum())

        thoi_diem_goc = truoc["listed_time"]
        thoi_diem_so = pd.to_numeric(thoi_diem_goc, errors="coerce")
        # Chuyển thành công timestamp số sang datetime là đổi định dạng.
        thoi_diem_sai_kieu = thoi_diem_goc.notna() & thoi_diem_so.isna()

        return {
            "gia_tri_thieu": int(da_dien_kinh_nghiem.sum()),
            "ban_ghi_trung": 0,
            "kieu_sai": int(thoi_diem_sai_kieu.sum()),
            "danh_muc_chuan_hoa": so_danh_muc,
        }


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch bảng tin theo phạm vi LinkedIn 2024 mặc định."""
    return LamSachLinkedIn().xu_ly(df)


def thong_ke_lam_sach(
    truoc: pd.DataFrame, sau: pd.DataFrame
) -> dict[str, int]:
    """Tổng hợp kết quả làm sạch theo bốn khóa của đề bài."""
    return LamSachLinkedIn().thong_ke(truoc, sau)

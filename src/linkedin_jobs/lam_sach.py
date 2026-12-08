import json
from pathlib import Path

import numpy as np
import pandas as pd


class LamSachLinkedIn:
    """Chuẩn hóa thời điểm đăng và tạo mức lương đại diện."""

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về bảng đã xử lý và giữ nguyên DataFrame đầu vào."""
        ket_qua = df.copy()

        thoi_diem_goc = pd.to_numeric(
            ket_qua["original_listed_time"],
            errors="coerce",
        )
        ket_qua["listed_at"] = pd.to_datetime(
            thoi_diem_goc,
            unit="ms",
            utc=True,
            errors="coerce",
        )

        ket_qua["annual_salary_usd"] = self.tinh_luong_nam_usd(ket_qua)
        return ket_qua

    @staticmethod
    def tinh_luong_nam_usd(df: pd.DataFrame) -> pd.Series:
        """Tính mức lương đại diện cho các tin công bố lương năm bằng USD."""
        cot_luong = ["min_salary", "med_salary", "max_salary"]
        luong = df[cot_luong].apply(pd.to_numeric, errors="coerce")
        luong = luong.where(np.isfinite(luong) & luong.gt(0))

        luong_min = luong["min_salary"]
        luong_max = luong["max_salary"]

        khoang_hop_le = (
            luong_min.notna()
            & luong_max.notna()
            & luong_min.le(luong_max)
        )
        trung_diem = (luong_min / 2 + luong_max / 2).where(khoang_hop_le)
        luong_dai_dien = luong["med_salary"].fillna(trung_diem)

        la_luong_nam_usd = (
            df["pay_period"].eq("YEARLY") & df["currency"].eq("USD")
        )
        return luong_dai_dien.where(la_luong_nam_usd)

    @staticmethod
    def thong_ke(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Đếm số thời điểm đã chuyển đổi theo quy ước thống kê của đồ án."""
        thoi_diem_da_chuyen = (
            truoc["original_listed_time"].notna()
            & sau["listed_at"].notna()
        )

        return {
            "gia_tri_thieu": 0,
            "ban_ghi_trung": 0,
            "kieu_sai": int(thoi_diem_da_chuyen.sum()),
            "danh_muc_chuan_hoa": 0,
        }


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch dữ liệu LinkedIn đã hợp nhất."""
    return LamSachLinkedIn().xu_ly(df)


def thong_ke_lam_sach(
    truoc: pd.DataFrame, sau: pd.DataFrame
) -> dict[str, int]:
    """Trả về thống kê theo bốn khóa của đề bài."""
    return LamSachLinkedIn().thong_ke(truoc, sau)


if __name__ == "__main__":
    from nap import LoiNapDuLieu, NapLinkedIn, luu_du_lieu_interim

    thu_muc_goc = Path(__file__).resolve().parents[2]
    tep_cau_hinh = thu_muc_goc / "cau_hinh.yaml"
    tep_processed = (
        thu_muc_goc / "data" / "processed" / "linkedin_jobs_clean.csv"
    )

    try:
        bo_nap = NapLinkedIn(tep_cau_hinh)
        tep_interim = bo_nap.lay_duong_dan("dau_ra")
        df_truoc = pd.read_csv(tep_interim, encoding="utf-8")

        for cot in ("industry_ids", "industry_names"):
            df_truoc[cot] = df_truoc[cot].map(json.loads, na_action="ignore")

        df_sau = lam_sach(df_truoc)
        tep_da_luu = luu_du_lieu_interim(df_sau, tep_processed)

    except (OSError, ValueError, KeyError, TypeError, LoiNapDuLieu) as loi:
        raise SystemExit(f"Lỗi làm sạch dữ liệu: {loi}") from None

    print(f"Đã lưu {len(df_sau):,} dòng, {df_sau.shape[1]} cột vào {tep_da_luu}")
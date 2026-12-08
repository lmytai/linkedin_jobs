from pathlib import Path

import pandas as pd
import yaml


class LoiNapDuLieu(Exception):
    """Lỗi cấu hình, đọc hoặc ghép dữ liệu."""


class NapLinkedIn:
    """Nạp bảng tin tuyển dụng và bảng liên kết tin–ngành."""

    def __init__(self, duong_dan: str | Path) -> None:
        self.tep_cau_hinh = Path(duong_dan).resolve()
        self.cau_hinh = self.doc_cau_hinh()

    def doc_cau_hinh(self) -> dict:
        """Đọc mục nap trong tệp YAML."""
        try:
            with self.tep_cau_hinh.open(encoding="utf-8") as tep:
                cau_hinh = yaml.safe_load(tep)["nap"]
        except (OSError, UnicodeError, yaml.YAMLError, KeyError, TypeError) as loi:
            raise LoiNapDuLieu(
                f"Không đọc được mục nap trong {self.tep_cau_hinh}: {loi}"
            ) from loi

        if not isinstance(cau_hinh, dict):
            raise LoiNapDuLieu(
                f"{self.tep_cau_hinh}: mục nap phải chứa các khóa cấu hình"
            )

        return cau_hinh

    def lay_duong_dan(self, khoa: str) -> Path:
        """Lấy đường dẫn tương đối với thư mục chứa tệp cấu hình."""
        gia_tri = self.cau_hinh.get(khoa)

        if not isinstance(gia_tri, str) or not gia_tri.strip():
            raise LoiNapDuLieu(
                f"{self.tep_cau_hinh}: nap.{khoa} phải là đường dẫn tệp"
            )

        return self.tep_cau_hinh.parent / gia_tri

    def doc_bang(self, ten_bang: str, khoa: list[str]) -> pd.DataFrame:
        """Đọc các cột đã chọn và kiểm tra khóa của bảng."""
        tep = self.lay_duong_dan(ten_bang)

        try:
            cot = self.cau_hinh["cot_bat_buoc"][ten_bang]
        except (KeyError, TypeError) as loi:
            raise LoiNapDuLieu(
                f"{self.tep_cau_hinh}: thiếu nap.cot_bat_buoc.{ten_bang}"
            ) from loi

        if not isinstance(cot, list) or not all(
            isinstance(ten, str) and ten.strip() for ten in cot
        ):
            raise LoiNapDuLieu(
                f"{self.tep_cau_hinh}: nap.cot_bat_buoc.{ten_bang} "
                "phải là danh sách tên cột"
            )

        if len(cot) != len(set(cot)):
            raise LoiNapDuLieu(
                f"{self.tep_cau_hinh}: nap.cot_bat_buoc.{ten_bang} có tên cột lặp"
            )

        cot_can_de_nap = {
            "postings": [
                "company_id",
                "listed_time",
                "formatted_experience_level",
                "min_salary",
                "med_salary",
                "max_salary",
                "pay_period",
                "currency",
            ],
            "industries": ["industry_name"],
            "companies": ["company_size"],
        }
        cot_can = [*khoa, *cot_can_de_nap.get(ten_bang, [])]
        cot_thieu = [ten for ten in cot_can if ten not in cot]

        if cot_thieu:
            raise LoiNapDuLieu(
                f"{self.tep_cau_hinh}: {ten_bang} chưa chọn cột "
                f"{', '.join(cot_thieu)}"
            )

        try:
            df = pd.read_csv(tep, usecols=cot, encoding="utf-8")[cot]
        except (OSError, UnicodeError, ValueError) as loi:
            raise LoiNapDuLieu(f"Không đọc được {tep}: {loi}") from loi

        self.kiem_tra_khoa(df, khoa, tep)
        return df

    @staticmethod
    def kiem_tra_khoa(
        df: pd.DataFrame, cot: list[str], tep: Path
    ) -> None:
        """Kiểm tra số dòng thiếu khóa và số dòng lặp khóa sau lần đầu."""
        khoa = df[cot]
        thieu_khoa = khoa.isna().any(axis=1)
        so_dong_thieu = thieu_khoa.sum()
        so_dong_lap = khoa.loc[~thieu_khoa].duplicated().sum()

        if so_dong_thieu or so_dong_lap:
            raise LoiNapDuLieu(
                f"{tep}: khóa {', '.join(cot)} có "
                f"{so_dong_thieu} dòng thiếu và {so_dong_lap} dòng lặp"
            )

    def nap_hai_bang(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Trả về bảng tin kèm quy mô và bảng liên kết tin–ngành."""
        postings = self.doc_bang("postings", ["job_id"])
        companies = self.doc_bang("companies", ["company_id"])
        job_industries = self.doc_bang(
            "job_industries", ["job_id", "industry_id"]
        )
        industries = self.doc_bang("industries", ["industry_id"])

        try:
            bang_tin = postings.merge(
                companies[["company_id", "company_size"]],
                on="company_id",
                how="left",
                validate="many_to_one",
            )

            cap_khop_tin = job_industries.loc[
                job_industries["job_id"].isin(bang_tin["job_id"])
            ]

            bang_tin_nganh = cap_khop_tin.merge(
                industries[["industry_id", "industry_name"]],
                on="industry_id",
                how="left",
                validate="many_to_one",
            )
        except (ValueError, TypeError) as loi:
            raise LoiNapDuLieu(
                f"Không ghép được dữ liệu LinkedIn: {loi}"
            ) from loi

        return bang_tin, bang_tin_nganh

    def nap(self) -> pd.DataFrame:
        """Trả về bảng chính với một dòng cho mỗi job_id."""
        bang_tin, _ = self.nap_hai_bang()
        return bang_tin


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nạp bảng tin LinkedIn theo tệp cấu hình."""
    return NapLinkedIn(duong_dan).nap()
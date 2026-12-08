import json
from pathlib import Path

import pandas as pd
import yaml


class LoiNapDuLieu(Exception):
    """Lỗi cấu hình, đọc, ghép hoặc lưu dữ liệu."""


class NapLinkedIn:
    """Nạp bốn bảng LinkedIn và hợp nhất theo từng tin tuyển dụng."""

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
        """Tính đường dẫn từ thư mục chứa tệp cấu hình."""
        gia_tri = self.cau_hinh.get(khoa)
        if not isinstance(gia_tri, str) or not gia_tri.strip():
            raise LoiNapDuLieu(
                f"{self.tep_cau_hinh}: nap.{khoa} phải là đường dẫn tệp"
            )
        return self.tep_cau_hinh.parent / gia_tri

    def doc_bang(self, ten_bang: str, khoa: list[str]) -> pd.DataFrame:
        """Chỉ đọc các cột đã chọn và kiểm tra khóa của bảng."""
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

        cot_can_de_ghep = khoa.copy()
        if ten_bang == "industries":
            cot_can_de_ghep.append("industry_name")

        cot_thieu = [ten for ten in cot_can_de_ghep if ten not in cot]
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
        """Kiểm tra khóa không thiếu và không lặp."""
        khoa = df[cot]
        so_dong_thieu = khoa.isna().any(axis=1).sum()
        so_dong_lap = khoa.duplicated().sum()

        if so_dong_thieu or so_dong_lap:
            raise LoiNapDuLieu(
                f"{tep}: khóa {', '.join(cot)} có "
                f"{so_dong_thieu} dòng thiếu và {so_dong_lap} dòng lặp"
            )

    @staticmethod
    def gom_nganh(
        job_industries: pd.DataFrame, industries: pd.DataFrame
    ) -> pd.DataFrame:
        """Gom mã ngành và tên ngành theo cùng thứ tự trong mỗi tin."""
        cap_tin_nganh = job_industries.merge(
            industries,
            on="industry_id",
            how="left",
            validate="many_to_one",
        ).sort_values("industry_id")

        ten_nganh = cap_tin_nganh["industry_name"]
        cap_tin_nganh["industry_name"] = ten_nganh.astype(object).where(
            ten_nganh.notna(), None
        )

        return cap_tin_nganh.groupby("job_id", as_index=False).agg(
            industry_ids=("industry_id", tuple),
            industry_names=("industry_name", tuple),
        )

    def nap(self) -> pd.DataFrame:
        """Giữ toàn bộ tin trong postings và bổ sung lương, mã và tên ngành."""
        postings = self.doc_bang("postings", ["job_id"])
        salaries = self.doc_bang("salaries", ["job_id"])
        job_industries = self.doc_bang(
            "job_industries", ["job_id", "industry_id"]
        )
        industries = self.doc_bang("industries", ["industry_id"])

        try:
            nganh_theo_tin = self.gom_nganh(job_industries, industries)
            bang_hop_nhat = postings.merge(
                salaries, on="job_id", how="left", validate="one_to_one"
            )
            return bang_hop_nhat.merge(
                nganh_theo_tin, on="job_id", how="left", validate="one_to_one"
            )
        except (ValueError, TypeError) as loi:
            raise LoiNapDuLieu(f"Không hợp nhất được bốn bảng LinkedIn: {loi}") from loi


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nạp dữ liệu LinkedIn theo tệp cấu hình."""
    return NapLinkedIn(duong_dan).nap()


def luu_du_lieu_interim(df: pd.DataFrame, duong_dan: str | Path) -> Path:
    """Ghi CSV và mã hóa hai cột danh sách ngành dưới dạng JSON."""
    tep = Path(duong_dan).resolve()
    du_lieu_luu = df.copy()

    try:
        for cot in ("industry_ids", "industry_names"):
            du_lieu_luu[cot] = du_lieu_luu[cot].map(
                lambda gia_tri: json.dumps(gia_tri, ensure_ascii=False),
                na_action="ignore",
            )

        tep.parent.mkdir(parents=True, exist_ok=True)
        du_lieu_luu.to_csv(tep, index=False, encoding="utf-8")
    except (OSError, UnicodeError, KeyError, TypeError) as loi:
        raise LoiNapDuLieu(f"Không ghi được {tep}: {loi}") from loi

    return tep


if __name__ == "__main__":
    thu_muc_goc = Path(__file__).resolve().parents[2]

    try:
        bo_nap = NapLinkedIn(thu_muc_goc / "cau_hinh.yaml")
        df_nap = bo_nap.nap()
        tep_da_luu = luu_du_lieu_interim(
            df_nap, bo_nap.lay_duong_dan("dau_ra")
        )
    except LoiNapDuLieu as loi:
        raise SystemExit(f"Lỗi nạp dữ liệu: {loi}") from None

    print(f"Đã lưu {len(df_nap):,} dòng, {df_nap.shape[1]} cột vào {tep_da_luu}")
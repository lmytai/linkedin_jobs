from pathlib import Path
import json
import yaml

import pandas as pd
from .lop_co_so import NguonDuLieu
from .cau_hinh import CauHinh

class NguonCsv(NguonDuLieu):
    """Đọc các cột được chỉ định từ một tệp CSV."""

    def __init__(self, duong_dan: Path, cot: list[str]) -> None:
        self.duong_dan = duong_dan
        self.cot = cot

    def doc(self) -> pd.DataFrame:
        """Đọc các cột đã chọn và trả về đúng thứ tự khai báo."""
        df = pd.read_csv(self.duong_dan, usecols=self.cot)
        return df[self.cot]
    
class NapLinkedIn(NguonDuLieu):
    """Đọc và hợp nhất các bảng tuyển dụng LinkedIn."""

    def __init__(self, cau_hinh_nap: dict, thu_muc_goc: Path) -> None:
        self.cau_hinh_nap = cau_hinh_nap
        self.thu_muc_goc = thu_muc_goc

    def _doc_bang(self, ten_bang: str) -> pd.DataFrame:
        """Đọc một bảng theo cấu hình nạp."""
        nguon = self.cau_hinh_nap[ten_bang]
        duong_dan = self.thu_muc_goc / nguon["duong_dan"]
        return NguonCsv(duong_dan, nguon["cot"]).doc()

    def ghep_cong_ty(self) -> pd.DataFrame:
        """Bổ sung mã quy mô công ty và giữ mọi tin tuyển dụng."""
        postings = self._doc_bang("postings")
        companies = self._doc_bang("companies")

        return postings.merge(
            companies,
            on="company_id",
            how="left",
            validate="many_to_one",
            sort=False,
        )
    def doc(self) -> pd.DataFrame:
        """Hợp nhất tin tuyển dụng với quy mô công ty và danh sách ngành."""
        tin_cong_ty = self.ghep_cong_ty()
        lien_ket = self._doc_bang("job_industries")
        danh_muc = self._doc_bang("industries")

        lien_ket = lien_ket.loc[
            lien_ket["job_id"].isin(tin_cong_ty["job_id"])
        ].drop_duplicates(subset=["job_id", "industry_id"])

        cap_tin_nganh = lien_ket.merge(
            danh_muc,
            on="industry_id",
            how="left",
            validate="many_to_one",
        ).sort_values(["job_id", "industry_id"])

        nganh_theo_tin = {}
        for job_id, nhom in cap_tin_nganh.groupby("job_id", sort=False):
            danh_sach = [
                {
                    "industry_id": int(ma_nganh),
                    "industry_name": None if pd.isna(ten_nganh) else ten_nganh,
                }
                for ma_nganh, ten_nganh in nhom[
                    ["industry_id", "industry_name"]
                ].itertuples(index=False, name=None)
            ]
            nganh_theo_tin[job_id] = json.dumps(danh_sach, ensure_ascii=False)

        tin_cong_ty["industries"] = (
            tin_cong_ty["job_id"].map(nganh_theo_tin).fillna("[]")
        )
        return tin_cong_ty
    def xu_ly(self) -> pd.DataFrame:
        """Nạp và hợp nhất các bảng tuyển dụng."""
        return self.doc()

    
def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nạp và hợp nhất bốn CSV từ thư mục dữ liệu được chỉ định."""
    cau_hinh = CauHinh.tu_yaml()
    cau_hinh_nap = cau_hinh["nap"]

    goc_raw = Path(cau_hinh_nap["thu_muc_raw"])
    cau_hinh_nguon = {}

    for ten in ("postings", "job_industries", "industries", "companies"):
        nguon = cau_hinh_nap[ten]
        cau_hinh_nguon[ten] = {
            **nguon,
            "duong_dan": Path(nguon["duong_dan"]).relative_to(goc_raw),
        }

    return NapLinkedIn(cau_hinh_nguon, Path(duong_dan)).xu_ly()

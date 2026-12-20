"""Đọc bốn bảng và giữ một dòng cho mỗi tin sau khi ghép."""

import json
import logging
from pathlib import Path

import pandas as pd

from .cau_hinh import NGUON, CauHinh
from .lop_co_so import DuLieuKhongHopLeError, NguonDuLieu, _kiem_tra_bang


class NguonCsv(NguonDuLieu):
    """Đọc một tệp theo lược đồ cột đã chọn.

    Tham số:
        duong_dan: tệp CSV gốc.
        cot: tên và thứ tự cột cần giữ.
    Trả về:
        Nguồn dữ liệu đơn.
    Ngoại lệ:
        Lỗi đọc chỉ phát sinh khi gọi doc.
    """

    def __init__(self, duong_dan: Path, cot: list[str]) -> None:
        """Lưu thông tin của nguồn CSV.

        Tham số:
            duong_dan: tệp CSV.
            cot: các cột cần đọc theo thứ tự đầu ra.
        Trả về:
            Không có.
        Ngoại lệ:
            Không có khi khởi tạo.
        """
        self.duong_dan = duong_dan
        self.cot = cot

    def doc(self) -> pd.DataFrame:
        """Đọc các cột đã chọn theo đúng thứ tự khai báo.

        Tham số:
            Không có.
        Trả về:
            Bảng chứa các cột theo cấu hình.
        Ngoại lệ:
            OSError khi thiếu tệp, DuLieuKhongHopLeError khi CSV sai cấu trúc.
        """
        try:
            df = pd.read_csv(self.duong_dan, usecols=self.cot, low_memory=False)
        except ValueError as loi:
            raise DuLieuKhongHopLeError(f"{self.duong_dan.name}: {loi}") from loi
        return df[self.cot]


class NguonCsvTheoKhoi(NguonDuLieu):
    """Đọc CSV theo khối để hạn chế bộ nhớ khi phân tích cú pháp.

    Tham số:
        duong_dan: tệp CSV.
        cot: các cột và thứ tự đầu ra.
        kich_thuoc: số dòng mỗi khối.
    Trả về:
        Nguồn có cùng giao diện doc như NguonCsv.
    Ngoại lệ:
        DuLieuKhongHopLeError khi kích thước khối không hợp lệ.
    """

    def __init__(self, duong_dan: Path, cot: list[str], kich_thuoc: int) -> None:
        """Lưu thông tin đọc từng khối của tệp CSV.

        Tham số:
            duong_dan: tệp CSV.
            cot: các cột cần đọc theo thứ tự đầu ra.
            kich_thuoc: số dòng mỗi khối.
        Trả về:
            Không có.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu kích thước khối không hợp lệ.
        """
        if type(kich_thuoc) is not int or kich_thuoc < 1:
            raise DuLieuKhongHopLeError("Kích thước khối phải là số nguyên dương.")
        self.duong_dan = duong_dan
        self.cot = cot
        self.kich_thuoc = kich_thuoc

    def doc(self) -> pd.DataFrame:
        """Đọc từng khối rồi ghép theo thứ tự dòng gốc.

        Tham số:
            Không có.
        Trả về:
            Bảng có các cột đã chọn. Bảng kết quả vẫn nằm trong bộ nhớ.
        Ngoại lệ:
            OSError khi không đọc được tệp, DuLieuKhongHopLeError khi sai CSV.
        """
        try:
            with pd.read_csv(
                self.duong_dan, usecols=self.cot, chunksize=self.kich_thuoc,
                low_memory=False,
            ) as khoi:
                ket_qua = pd.concat(khoi, ignore_index=True)
        except ValueError as loi:
            raise DuLieuKhongHopLeError(f"{self.duong_dan.name}: {loi}") from loi
        return ket_qua[self.cot]


class NapLinkedIn:
    """Ghép các nguồn đơn theo khóa của tin, công ty và ngành.

    Tham số:
        cau_hinh_nap: đường dẫn và lược đồ từng nguồn.
        thu_muc_goc: thư mục dùng để tìm các tệp.
        cac_nguon: nguồn đọc có thể thay thế khi kiểm thử.
    Trả về:
        Bộ điều phối chứa các nguồn và hợp nhất theo khóa.
    Ngoại lệ:
        DuLieuKhongHopLeError nếu kích thước khối không hợp lệ.
    """

    def __init__(
        self, cau_hinh_nap: dict, thu_muc_goc: Path,
        cac_nguon: dict[str, NguonDuLieu] | None = None,
    ) -> None:
        """Tạo bộ nạp với các nguồn được truyền vào hoặc khai báo trong cấu hình.

        Tham số:
            cau_hinh_nap: đường dẫn và lược đồ từng bảng.
            thu_muc_goc: thư mục làm gốc cho các đường dẫn.
            cac_nguon: các nguồn được truyền vào, nếu có.
        Trả về:
            Không có.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu kích thước khối của nguồn không hợp lệ.
        """
        self.cau_hinh_nap = cau_hinh_nap
        self.thu_muc_goc = thu_muc_goc
        self.cac_nguon = self._tao_nguon() if cac_nguon is None else cac_nguon

    @classmethod
    def tu_thu_muc(cls, duong_dan: str | Path) -> "NapLinkedIn":
        """Dùng cùng lược đồ cho một thư mục dữ liệu khác.

        Tham số:
            duong_dan: thư mục thô của mẫu cần đọc.
        Trả về:
            Bộ nạp có đường dẫn tính từ thư mục đã cho.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu cấu hình sai, OSError khi thiếu YAML.
        """
        nap = CauHinh.tu_yaml()["nap"]
        nguon = {}
        for ten in NGUON:
            tep = Path(nap[ten]["duong_dan"]).relative_to(nap["thu_muc_raw"])
            nguon[ten] = {**nap[ten], "duong_dan": tep}
        return cls(nguon, Path(duong_dan))

    def doc(self) -> pd.DataFrame:
        """Gom các nhãn ngành trước khi gắn vào từng tin.

        Tham số:
            Không có.
        Trả về:
            Bảng tin với company_size và danh sách industries ở dạng JSON.
        Ngoại lệ:
            DuLieuKhongHopLeError khi khóa hoặc cột sai, OSError khi thiếu tệp.
        """
        tin = self.ghep_cong_ty()
        nganh = self._nganh_theo_tin(tin["job_id"])
        tin["industries"] = tin["job_id"].map(nganh).fillna("[]")
        logging.getLogger(__name__).info(
            "nap | tin_khong_co_lien_ket=%d | thieu_quy_mo=%d",
            tin["industries"].eq("[]").sum(), tin["company_size"].isna().sum(),
        )
        return tin

    def ghep_cong_ty(self) -> pd.DataFrame:
        """Bổ sung quy mô công ty bằng phép ghép trái nhiều vào một.

        Tham số:
            Không có.
        Trả về:
            Mọi tin gốc, kể cả tin không tra được công ty.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu khóa chính trùng hoặc thiếu.
            OSError khi không đọc được nguồn.
        """
        tin = self._doc_bang("postings", "job_id")
        cong_ty = self._doc_bang("companies", "company_id")
        ma = tin["company_id"]
        logging.getLogger(__name__).info(
            "nap | thieu_company_id=%d | company_id_khong_khop=%d",
            ma.isna().sum(), (ma.notna() & ~ma.isin(cong_ty["company_id"])).sum(),
        )
        return tin.merge(cong_ty, on="company_id", how="left", validate="many_to_one")

    def _tao_nguon(self) -> dict[str, NguonDuLieu]:
        """Chọn bộ đọc theo khối cho nguồn có khai báo kích thước khối."""
        nguon = {}
        for ten in NGUON:
            if ten not in self.cau_hinh_nap:
                continue
            muc = self.cau_hinh_nap[ten]
            tep = self.thu_muc_goc / muc["duong_dan"]
            if "kich_thuoc_khoi" in muc:
                nguon[ten] = NguonCsvTheoKhoi(tep, muc["cot"], muc["kich_thuoc_khoi"])
            else:
                nguon[ten] = NguonCsv(tep, muc["cot"])
        return nguon

    def _doc_bang(self, ten: str, khoa: str | None = None) -> pd.DataFrame:
        """Đọc một bảng, ép kiểu mã số và kiểm tra khóa chính nếu được chỉ định."""
        nguon = self.cau_hinh_nap[ten]
        tep = self.thu_muc_goc / nguon["duong_dan"]
        df = self.cac_nguon[ten].doc()
        logging.getLogger(__name__).info("nap | tep=%s | so_dong_vao=%d", tep.name, len(df))
        if ten == "postings":
            _kiem_tra_bang(df, ["job_id", "company_id"], tep.name)
        for cot in ("job_id", "company_id", "industry_id"):
            if cot not in df:
                continue
            goc = df[cot]
            if not pd.api.types.is_numeric_dtype(goc):
                goc = goc.astype("string").str.strip().replace("", pd.NA)
            so = pd.to_numeric(goc, errors="coerce")
            sai = goc.notna() & ~(so.gt(0) & so.mod(1).eq(0)).fillna(False)
            if sai.any():
                raise DuLieuKhongHopLeError(f"{tep.name}: {sai.sum()} mã {cot} sai kiểu.")
            df[cot] = so
        if khoa and (df[khoa].isna().any() or not df[khoa].is_unique):
            raise DuLieuKhongHopLeError(f"{tep.name}: khóa {khoa} bị thiếu hoặc trùng.")
        return df

    def _nganh_theo_tin(self, ma_tin: pd.Series) -> dict[int, str]:
        """Gom ngành thành JSON theo mã tin, bỏ liên kết thiếu khóa hoặc mồ côi."""
        lien_ket = self._doc_bang("job_industries")
        danh_muc = self._doc_bang("industries", "industry_id")
        thieu = lien_ket[["job_id", "industry_id"]].isna().any(axis=1)
        mo_coi = ~thieu & ~lien_ket["job_id"].isin(ma_tin)
        hop_le = lien_ket.loc[~thieu & ~mo_coi]
        cap = hop_le.drop_duplicates(["job_id", "industry_id"])
        ghep = cap.merge(danh_muc, on="industry_id", how="left", validate="many_to_one")
        khong_khop = ~ghep["industry_id"].isin(danh_muc["industry_id"])
        logging.getLogger(__name__).info(
            "nap | lien_ket_thieu_khoa=%d | lien_ket_mo_coi=%d | cap_trung=%d | "
            "ma_nganh_khong_khop=%d | khop_nhung_thieu_ten=%d",
            thieu.sum(), mo_coi.sum(), len(hop_le) - len(cap), khong_khop.sum(),
            (~khong_khop & ghep["industry_name"].isna()).sum(),
        )
        nhom = {}
        cot = ["job_id", "industry_id", "industry_name"]
        for ma_tin, ma, ten in ghep.sort_values(cot[:2])[cot].itertuples(index=False, name=None):
            nhom.setdefault(ma_tin, []).append(
                {"industry_id": int(ma), "industry_name": None if pd.isna(ten) else ten}
            )
        return {ma: json.dumps(ds, ensure_ascii=False) for ma, ds in nhom.items()}


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Ghép bốn tệp CSV theo khóa.

    Tham số:
        duong_dan: thư mục chứa bảng tin và các thư mục con.
    Trả về:
        Bảng tin kèm quy mô và danh sách ngành.
    Ngoại lệ:
        OSError nếu không đọc được cấu hình hoặc dữ liệu.
        DuLieuKhongHopLeError nếu cấu hình, lược đồ hoặc khóa không hợp lệ.
    """
    return NapLinkedIn.tu_thu_muc(duong_dan).doc()

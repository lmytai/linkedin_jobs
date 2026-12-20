"""Đọc và kiểm tra cấu hình trước khi mở bất kỳ tệp đầu ra nào."""

from math import isfinite
from pathlib import Path
from typing import Any

import yaml

from .lop_co_so import DuLieuKhongHopLeError

NGUON = ("postings", "job_industries", "industries", "companies")
BANG = (
    "nganh_kinh_nghiem", "quy_mo", "so_sanh_quy_mo", "top_nganh",
    "top_entry", "luong_quy_mo", "doanh_nghiep", "kinh_nghiem",
)
HINH = (
    "nganh", "tuong_quan", "co_cau", "phan_bo", "luong_nganh_cap",
    "quy_mo", "do_phu",
)


class CauHinh:
    """Giải quyết đường dẫn theo gốc dự án và kiểm tra quy tắc từ YAML.

    Tham số:
        du_lieu: ánh xạ cấu hình.
        duong_dan: tệp YAML đã đọc.
        goc_repo: thư mục chứa chay.py.
    Trả về:
        Cấu hình cho các giai đoạn xử lý.
    Ngoại lệ:
        DuLieuKhongHopLeError khi giá trị hoặc đường dẫn không hợp lệ.
    """

    def __init__(self, du_lieu: dict[str, Any], duong_dan: Path, goc_repo: Path) -> None:
        """Kiểm tra cấu hình ngay khi khởi tạo.

        Tham số:
            du_lieu: nội dung YAML đã đọc.
            duong_dan: tệp YAML được dùng để báo lỗi.
            goc_repo: gốc của các đường dẫn tương đối.
        Trả về:
            Không có.
        Ngoại lệ:
            DuLieuKhongHopLeError khi giá trị hoặc đường dẫn không hợp lệ.
        """
        self._du_lieu = du_lieu
        self._duong_dan = duong_dan
        self._goc_repo = goc_repo
        try:
            self._kiem_tra_gia_tri()
            self._kiem_tra_duong_dan()
        except (KeyError, TypeError, ValueError) as loi:
            raise DuLieuKhongHopLeError(f"{duong_dan.name}: {loi}") from loi

    @classmethod
    def tu_yaml(cls, duong_dan: str | Path = "cau_hinh.yaml") -> "CauHinh":
        """Đọc YAML an toàn, không phụ thuộc thư mục làm việc.

        Tham số:
            duong_dan: tệp cấu hình của lần chạy.
        Trả về:
            Cấu hình đã kiểm tra.
        Ngoại lệ:
            OSError khi thiếu tệp, DuLieuKhongHopLeError khi YAML không hợp lệ.
        """
        goc = Path(__file__).resolve().parents[2]
        tep = goc / duong_dan
        try:
            du_lieu = yaml.safe_load(tep.read_text(encoding="utf-8"))
        except yaml.YAMLError as loi:
            raise DuLieuKhongHopLeError(f"{tep.name}: YAML không hợp lệ, {loi}") from loi
        if not isinstance(du_lieu, dict):
            raise DuLieuKhongHopLeError(f"{tep.name}: cần một ánh xạ YAML.")
        return cls(du_lieu, tep, goc)

    @property
    def goc_repo(self) -> Path:
        """Xác định gốc của các đường dẫn tương đối.

        Tham số:
            Không có.
        Trả về:
            Thư mục chứa điểm vào chương trình.
        Ngoại lệ:
            Không có.
        """
        return self._goc_repo

    def __getitem__(self, khoa: str) -> Any:
        """Lấy một mục theo tên trong YAML.

        Tham số:
            khoa: tên mục cấu hình.
        Trả về:
            Giá trị của mục đã khai báo.
        Ngoại lệ:
            DuLieuKhongHopLeError nếu mục không tồn tại.
        """
        if khoa not in self._du_lieu:
            raise DuLieuKhongHopLeError(f"Thiếu khóa cấu hình '{khoa}'")
        return self._du_lieu[khoa]

    def __repr__(self) -> str:
        """Hiển thị tên tệp cấu hình để ghi nhật ký.

        Tham số:
            Không có.
        Trả về:
            Chuỗi mô tả cấu hình và tên tệp YAML.
        Ngoại lệ:
            Không có.
        """
        return f"CauHinh(tep={self._duong_dan.name!r})"

    def _kiem_tra_gia_tri(self) -> None:
        """Kiểm tra thông tin nhóm, tham số số và danh mục cấu hình."""
        du_an = self["du_an"]
        self._kiem_tra_tham_so_so()
        if not all(isinstance(du_an[k], str) and du_an[k].strip() for k in ("nhom", "cau_hoi")):
            raise DuLieuKhongHopLeError("Cần khai báo nhom và cau_hoi bằng chuỗi.")
        self._kiem_tra_danh_muc()

    def _kiem_tra_tham_so_so(self) -> None:
        """Kiểm tra miền giá trị của năm, ngưỡng, độ phân giải và seed."""
        sach, pt, ve, du_an = self["lam_sach"], self["phan_tich"], self["bieu_do"], self["du_an"]
        for muc, khoa, nho_nhat in (
            (sach, "nam", 1), (sach, "gio_moi_nam", 1), (pt, "nguong_co_luong", 1),
            (ve, "so_nhom", 1),
            (ve, "dpi", 150), (du_an, "seed", 0),
        ):
            if type(muc[khoa]) is not int or muc[khoa] < nho_nhat:
                raise DuLieuKhongHopLeError(f"{khoa} phải là số nguyên từ {nho_nhat}.")
        if not isinstance(pt["nguong_doi_chieu"], list) or any(
            type(n) is not int or n <= 0 for n in pt["nguong_doi_chieu"]
        ):
            raise DuLieuKhongHopLeError("nguong_doi_chieu phải là danh sách số nguyên dương.")
        for khoa in ("luong_min", "luong_max"):
            so = pt[khoa]
            if type(so) not in (float, int) or not isfinite(so) or so <= 0:
                raise DuLieuKhongHopLeError(f"{khoa} phải là số dương hữu hạn.")
        if pt["luong_min"] > pt["luong_max"]:
            raise DuLieuKhongHopLeError("luong_min vượt luong_max.")

    def _kiem_tra_danh_muc(self) -> None:
        """Kiểm tra tên cột, nhãn dùng chung giữa các bước và quy tắc sửa lương."""
        sach, pt, du_an = self["lam_sach"], self["phan_tich"], self["du_an"]
        for muc, khoa in (
            (sach, "cap_bac"), (sach, "ky_luong"), (sach, "cot_doi_chieu"),
            (pt, "cap_quan_ly"), (pt, "cap_so_sanh"), (du_an, "thanh_vien"),
            *((self["nap"][ten], "cot") for ten in NGUON),
        ):
            ds = muc[khoa]
            if not isinstance(ds, list) or not ds or not all(isinstance(x, str) and x for x in ds):
                raise DuLieuKhongHopLeError(f"{khoa} phải là danh sách chuỗi không rỗng.")
            if len(ds) != len(set(ds)):
                raise DuLieuKhongHopLeError(f"{khoa} chứa phần tử trùng.")
        cap = {pt["cap_dau_vao"], *pt["cap_quan_ly"], *pt["cap_so_sanh"]}
        if not cap.issubset(sach["cap_bac"]) or sach["cap_khong_ro"] in sach["cap_bac"]:
            raise DuLieuKhongHopLeError("Kiểm tra cap_bac và các cấp dùng để so sánh.")
        if not {sach["ky_nam"], sach["ky_gio"]}.issubset(sach["ky_luong"]):
            raise DuLieuKhongHopLeError("Kiểm tra ky_nam và ky_gio trong ky_luong.")
        if not all(isinstance(x, str) and x.strip() for x in (
            sach["tien_te"], sach["cap_khong_ro"], pt["nhan_quan_ly"],
        )):
            raise DuLieuKhongHopLeError("Thiếu nhãn tiền tệ hoặc cấp kinh nghiệm.")
        if pt["nhan_quan_ly"] in pt["cap_so_sanh"]:
            raise DuLieuKhongHopLeError("nhan_quan_ly trùng nhóm so sánh.")
        if not set(sach["cot_doi_chieu"]).issubset(self["nap"]["postings"]["cot"]):
            raise DuLieuKhongHopLeError("cot_doi_chieu phải thuộc bảng postings.")
        for khoa in ("sua_sang_gio", "bo_luong_sai"):
            for dong in sach[khoa]:
                if not isinstance(dong, list) or len(dong) != 3:
                    raise DuLieuKhongHopLeError(f"{khoa} cần bộ ba mã tin và hai cận lương.")

    def _phan_giai(self, ten: str) -> Path:
        """Đổi đường dẫn tương đối thành đường dẫn đã phân giải trong dự án."""
        if not isinstance(ten, str) or not ten.strip():
            raise DuLieuKhongHopLeError("Đường dẫn phải là chuỗi không rỗng.")
        tep = Path(ten)
        dich = (self.goc_repo / tep).resolve()
        if tep.anchor or ".." in tep.parts or not dich.is_relative_to(self.goc_repo):
            raise DuLieuKhongHopLeError(f"Cần đường dẫn tương đối trong dự án: {ten}")
        return dich

    def _kiem_tra_duong_dan(self) -> None:
        """Kiểm tra vị trí, phần mở rộng và các xung đột giữa tệp đầu ra."""
        nap, ve, bang = self["nap"], self["bieu_do"], self["phan_tich"]["bang"]
        raw = self._phan_giai(nap["thu_muc_raw"])
        for ten in NGUON:
            tep = self._phan_giai(nap[ten]["duong_dan"])
            if not tep.is_relative_to(raw):
                raise DuLieuKhongHopLeError(f"{ten} phải nằm trong thu_muc_raw.")
        thu_muc = self._phan_giai(ve["thu_muc_ra"])
        anh = ve["ten_hinh"]
        if set(anh) != set(HINH) or set(bang) != set(BANG):
            raise DuLieuKhongHopLeError("Kiểm tra danh sách ten_hinh và phan_tich.bang.")
        tep_ra = [nap["dau_ra"], self["lam_sach"]["dau_ra"], self["nhat_ky"], self["tom_tat"]]
        csv_bang = list(bang.values())
        if "khao_sat" in self._du_lieu:
            csv_bang.append(self["khao_sat"]["bao_cao"])
        dich = [self._phan_giai(ten) for ten in [*tep_ra, *csv_bang]]
        for ten in anh.values():
            if Path(ten).name != ten or Path(ten).suffix != ".png":
                raise DuLieuKhongHopLeError(f"Tên hình không hợp lệ: {ten}")
            dich.append((thu_muc / ten).resolve())
        if any(tep.parent != thu_muc for tep in dich[-len(anh):]):
            raise DuLieuKhongHopLeError("Tên ảnh phải nằm trong thu_muc_ra.")
        duoi = [".csv", ".csv", ".log", ".json"] + [".csv"] * len(csv_bang)
        for tep, loai in zip(dich, duoi):
            if tep.suffix.lower() != loai:
                raise DuLieuKhongHopLeError(f"{tep.name} phải có phần mở rộng {loai}.")
        if len(set(dich)) != len(dich):
            raise DuLieuKhongHopLeError("Đường dẫn đầu ra trùng nhau.")
        cam = [raw, self.goc_repo / "data/raw", self.goc_repo / "data/external"]
        for tep in dich:
            if any(tep.is_relative_to(goc) for goc in cam) or not tep.is_relative_to(self.goc_repo):
                raise DuLieuKhongHopLeError(f"Không được ghi vào đường dẫn này: {tep.name}")

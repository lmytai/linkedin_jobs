from pathlib import Path
from typing import Any
import yaml
from .lop_co_so import DuLieuKhongHopLeError
NGUON = ("postings", "job_industries", "industries", "companies")
BANG = (
    "nganh_kinh_nghiem", "quy_mo", "so_sanh_quy_mo", "top_nganh",
    "top_entry", "luong_quy_mo", "doanh_nghiep", "kinh_nghiem",)
class CauHinh:
    def __init__(self, du_lieu: dict[str, Any], duong_dan: Path, goc_repo: Path) -> None:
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
        return self._goc_repo
    def __getitem__(self, khoa: str) -> Any:
        if khoa not in self._du_lieu:
            raise DuLieuKhongHopLeError(f"Thiếu khóa cấu hình '{khoa}'")
        return self._du_lieu[khoa]
    def __repr__(self) -> str:
        return f"CauHinh(tep={self._duong_dan.name!r})"

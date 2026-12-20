from math import isfinite
from pathlib import Path
from typing import Any
import yaml
from .lop_co_so import DuLieuKhongHopLeError

NGUON = ("postings", "job_industries", "industries", "companies")
BANG = (
    "nganh_kinh_nghiem", "quy_mo", "so_sanh_quy_mo", "top_nganh",
    "top_entry", "luong_quy_mo", "doanh_nghiep", "kinh_nghiem",)
HINH = (
    "nganh", "tuong_quan", "co_cau", "phan_bo", "luong_nganh_cap",
    "quy_mo", "do_phu",
)

class CauHinh:
    """Giải quyết đường dẫn theo gốc dự án và kiểm tra quy tắc từ YAML.
    Tham số:
        du_lieu: dự liệu đọc từ cấu hình yaml.
        duong_dan: tệp YAML đã đọc.
        goc_repo: thư mục chứa chay.py.
    Trả về:
        Cấu hình cho các giai đoạn xử lý.
    Ngoại lệ:
        DuLieuKhongHopLeError khi giá trị hoặc đường dẫn không hợp lệ.
    """
    def __init__(self, du_lieu: dict[str, Any], duong_dan: Path, goc_repo: Path) -> None:
        """Lưu cấu hình và kiểm tra các giá trị, danh mục và đường dẫn trước khi dùng trong dự án.
        Tham số:
            du_lieu: Từ điển chứa các mục cấu hình.
            duong_dan: Đường dẫn của tệp cấu hình, dùng để ghi tên tệp khi báo lỗi.
            goc_repo: Thư mục gốc dùng để ghép các đường dẫn tương đối.
        Trả về:
            None.
        Ngoại lệ:
            DuLieuKhongHopLeError khi cấu hình thiếu mục hoặc vi phạm quy tắc kiểm tra.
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
        """Đọc tệp YAML và tạo đối tượng CauHinh đã qua kiểm tra.
        Tham số:
            duong_dan: Đường dẫn tới tệp YAML. Đường dẫn tương đối được tính từ gốc
                dự án; mặc định là cau_hinh.yaml.
        Trả về:
            Đối tượng CauHinh chứa dữ liệu đọc từ tệp.
        Ngoại lệ:
            OSError khi không mở hoặc đọc được tệp.
            UnicodeDecodeError khi nội dung không giải mã được bằng UTF-8.
            DuLieuKhongHopLeError khi cú pháp YAML sai, nội dung cấp ngoài cùng không
                phải từ điển hoặc cấu hình không hợp lệ.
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
        """Lấy thư mục gốc dùng để xác định vị trí các tệp trong dự án.
        Tham số:
            Không có.
        Trả về:
            Đối tượng Path đã được truyền vào qua tham số goc_repo khi khởi tạo.
        Ngoại lệ:
            Không có.
        """
        return self._goc_repo
        
    def __getitem__(self, khoa: str) -> Any:
        """Lấy một mục cấu hình bằng cú pháp cau_hinh[khoa].
        Tham số:
            khoa: Tên khóa ở cấp ngoài cùng, ví dụ 'nap' hoặc 'lam_sach'.
        Trả về:
            Giá trị tương ứng với khóa trong từ điển cấu hình.
        Ngoại lệ:
            DuLieuKhongHopLeError khi khóa không tồn tại.
        """
        if khoa not in self._du_lieu:
            raise DuLieuKhongHopLeError(f"Thiếu khóa cấu hình '{khoa}'")
        return self._du_lieu[khoa]
        
    def __repr__(self) -> str:
        """Tạo chuỗi biểu diễn đối tượng kèm tên tệp cấu hình.
        Tham số:
            Không có.
        Trả về:
            Chuỗi có dạng CauHinh(tep='cau_hinh.yaml').
        Ngoại lệ:
            Không có.
        """
        return f"CauHinh(tep={self._duong_dan.name!r})"

    def _kiem_tra_gia_tri(self) -> None:
        """Kiểm tra các tham số số, tên nhóm, câu hỏi phân tích và danh mục.
        Tham số:
            Không có. Phương thức dùng dữ liệu đã lưu trong đối tượng.
        Trả về:
            None.
        Ngoại lệ:
            DuLieuKhongHopLeError khi giá trị vi phạm quy tắc cấu hình.
            KeyError khi thiếu khóa con bắt buộc.
        """
        du_an = self["du_an"]
        self._kiem_tra_tham_so_so()
        if not all(isinstance(du_an[k], str) and du_an[k].strip() for k in ("nhom", "cau_hoi")):
            raise DuLieuKhongHopLeError("Cần khai báo nhom và cau_hoi bằng chuỗi.")
        self._kiem_tra_danh_muc()

    def _kiem_tra_tham_so_so(self) -> None:
        """Kiểm tra kiểu dữ liệu và giới hạn của các tham số số trong cấu hình.
        Tham số:
            Không có. Phương thức đọc các mục lam_sach, phan_tich, bieu_do và du_an.
        Trả về:
            None.
        Ngoại lệ:
            DuLieuKhongHopLeError khi tham số sai kiểu hoặc ngoài giới hạn, ngưỡng
                đối chiếu không phải danh sách các số nguyên dương, hoặc luong_min
                vượt luong_max.
            KeyError khi thiếu khóa con bắt buộc.
        """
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
        """Kiểm tra các danh sách và đối chiếu danh mục giữa các mục cấu hình.
        Tham số:
            Không có. Phương thức dùng các danh mục đã lưu trong đối tượng.
        Trả về:
            None.
        Ngoại lệ:
            DuLieuKhongHopLeError khi danh sách sai dạng, có phần tử trùng không được
                phép, cấp bậc, kỳ lương, nhãn hoặc cột đối chiếu không hợp lệ, hoặc
                dòng sửa lương không phải danh sách ba phần tử.
            KeyError khi thiếu khóa con bắt buộc.
        """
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

    def _phan_giai(self, ten: str) -> Path: #'data/raw/postings.csv' được trueyenf vào
        """Chuyển đường dẫn tương đối trong cấu hình thành đường dẫn đầy đủ trong dự án.
        Tham số:
            ten: Chuỗi đường dẫn tương đối .
        Trả về:
            Đối tượng Path thu được sau khi ghép với gốc dự án và phân giải đường
                dẫn.
        Ngoại lệ:
            DuLieuKhongHopLeError khi ten không phải chuỗi có nội dung, có gốc hoặc ổ
                đĩa riêng, chứa thành phần '..' hoặc trỏ ra ngoài dự án.
        """
        if not isinstance(ten, str) or not ten.strip():
            raise DuLieuKhongHopLeError("Đường dẫn phải là chuỗi không rỗng.")
        tep = Path(ten)
        dich = (self.goc_repo / tep).resolve()
        if tep.anchor or ".." in tep.parts or not dich.is_relative_to(self.goc_repo):
            raise DuLieuKhongHopLeError(f"Cần đường dẫn tương đối trong dự án: {ten}")
        return dich

    def _kiem_tra_duong_dan(self) -> None:
        """Kiểm tra vị trí nguồn dữ liệu và đường dẫn dành cho các tệp đầu ra.
        Tham số:
            Không có. Phương thức dùng các đường dẫn đã khai báo trong cấu hình.
        Trả về:
            None.
        Ngoại lệ:
            DuLieuKhongHopLeError khi nguồn nằm ngoài thu_muc_raw, danh mục hình hoặc
                bảng sai, tên hay đuôi tệp sai, các đầu ra trùng nhau hoặc lưu vào chổ vị
                trí bị cấm.
            KeyError khi thiếu khóa con bắt buộc.
        """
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
        dich = [self._phan_giai(ten) for ten in [*tep_ra, *bang.values()]]
        for ten in anh.values():
            if Path(ten).name != ten or Path(ten).suffix != ".png":
                raise DuLieuKhongHopLeError(f"Tên hình không hợp lệ: {ten}")
            dich.append((thu_muc / ten).resolve())
        if any(tep.parent != thu_muc for tep in dich[-len(anh):]):
            raise DuLieuKhongHopLeError("Tên ảnh phải nằm trong thu_muc_ra.")
        duoi = [".csv", ".csv", ".log", ".json"] + [".csv"] * len(bang)
        for tep, loai in zip(dich, duoi):
            if tep.suffix.lower() != loai:
                raise DuLieuKhongHopLeError(f"{tep.name} phải có phần mở rộng {loai}.")
        if len(set(dich)) != len(dich):
            raise DuLieuKhongHopLeError("Đường dẫn đầu ra trùng nhau.")
        cam = [raw, self.goc_repo / "data/raw", self.goc_repo / "data/external"]
        for tep in dich:
            if any(tep.is_relative_to(goc) for goc in cam) or not tep.is_relative_to(self.goc_repo):
                raise DuLieuKhongHopLeError(f"Không được ghi vào đường dẫn này: {tep.name}")

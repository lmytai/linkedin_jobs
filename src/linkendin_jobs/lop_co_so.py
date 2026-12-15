"""Giao diện đọc bảng và kiểm tra đầu vào dùng chung."""

from abc import ABC, abstractmethod
from collections.abc import Iterable

import pandas as pd


class DuLieuKhongHopLeError(ValueError):
    """Báo cấu hình hoặc dữ liệu không đáp ứng quy ước của chương trình.

    Tham số:
        Thông báo chỉ ra tệp, cột hoặc giá trị cần kiểm tra.
    Trả về:
        Ngoại lệ thuộc họ ValueError, kế thừa Exception.
    Ngoại lệ:
        Không có.
    """


class NguonDuLieu(ABC):
    """Quy định cách đọc một nguồn đơn hoặc nguồn ghép.

    Tham số:
        Lớp con xác định nguồn cần đọc.
    Trả về:
        Một đối tượng có phương thức doc.
    Ngoại lệ:
        TypeError khi khởi tạo trực tiếp lớp trừu tượng.
    """

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Đọc dữ liệu mà không ghi lại nguồn.

        Tham số:
            Không có.
        Trả về:
            Bảng dữ liệu của nguồn.
        Ngoại lệ:
            OSError khi không đọc được tệp, DuLieuKhongHopLeError khi sai lược đồ.
        """


def _kiem_tra_bang(df: pd.DataFrame, cot: Iterable[str], ten: str = "Bảng đầu vào") -> None:
    """Báo cùng lúc tất cả cột còn thiếu, trước khi truy cập dữ liệu."""
    thieu = sorted(set(cot).difference(df.columns)) # dùng sắp xếp cột trong 1 set với .difference giữ những cột trong "cot" mà df.columns chưa có
    if thieu:
        raise DuLieuKhongHopLeError(f"{ten} | Thiếu cột bắt buộc: {', '.join(thieu)}")     # dùng để xác định xem cột nào bị thiểu ở them
    if df.empty:    # Xác định cột đó nó có rỗng không
        raise DuLieuKhongHopLeError(f"{ten} rỗng.")
    if not df.columns.is_unique:    # .columns liệt kê những cột trong df , và . is_uniqe là xác định coi các cột nó có duy nhất không
        raise DuLieuKhongHopLeError(f"{ten} có tên cột trùng nhau.")


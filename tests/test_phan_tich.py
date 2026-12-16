"""Kiểm thử hai hàm công khai tong_hop() và tra_loi_cau_hoi()."""
from pathlib import Path

import pandas as pd
import pytest

from src.linkedin_jobs import nap_du_lieu, lam_sach, tong_hop, tra_loi_cau_hoi
from src.linkedin_jobs.phan_tich import PhanTichLinkedIn
from src.linkedin_jobs.lop_co_so import DuLieuKhongHopLeError

MAU = Path(__file__).parent / "du_lieu_mau"


def tao_tin_sach():
    """Tạo bảng tin sạch từ CSV mẫu qua bước nạp và làm sạch."""
    truoc = nap_du_lieu(MAU)
    return lam_sach(truoc)


def test_tong_hop_theo_nganh_binh_thuong():
    """Trường hợp thường: Ngành Retail có bốn tin, lương trung vị là 85.000 USD."""
    df = tao_tin_sach()
    bang = tong_hop(df, ["industry_name"]).set_index("industry_name")

    assert bang.loc["Retail", "so_tin"] == 4
    assert bang.loc["Retail", "so_tin_co_luong"] == 4
    assert bang.loc["Retail", "luong_trung_vi_usd_nam"] == 85000
    assert bang.loc["Design", "so_tin"] == 1


def test_tong_hop_khong_co_luong():
    """Ca biên: Không có lương nhưng vẫn phải đếm đủ số tin tuyển dụng."""
    df = tao_tin_sach()
    df["normalized_salary"] = None
    bang = tong_hop(df, ["formatted_experience_level"])
    entry = bang.set_index("formatted_experience_level").loc["Entry level"]

    assert entry["so_tin"] == 4
    assert entry["so_tin_co_luong"] == 0
    assert pd.isna(entry["luong_trung_vi_usd_nam"])


def test_tong_hop_cot_sai():
    """Ca biên: Tên cột dùng để nhóm không tồn tại trong dữ liệu."""
    df = tao_tin_sach()
    with pytest.raises(DuLieuKhongHopLeError):
        tong_hop(df, ["cot_khong_ton_tai"])

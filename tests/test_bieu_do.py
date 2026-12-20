"""Kiểm tra đầu ra PNG và cách vẽ khi thiếu dữ liệu so sánh."""

import sys
from pathlib import Path

import pandas as pd

# Cho phép chạy pytest trực tiếp từ thư mục gốc.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.linkedin_jobs.bieu_do import BieuDoPhanBo, BieuDoQuyMo, ve_bieu_do


def test_ve_bieu_do_tao_bay_hinh_trong_thu_muc_chi_dinh(tmp_path):
    df = pd.DataFrame(
        {
            "job_id": [101],
            "industries": ['[{"industry_id": 11, "industry_name": "Retail"}]'],
            "formatted_experience_level": ["Entry level"],
            "company_size": [1],
            "annual_salary_usd": [60_000],
        }
    )

    thu_muc_ra = tmp_path / "hinh"
    cac_hinh = ve_bieu_do(df, thu_muc_ra)

    assert [hinh.name for hinh in cac_hinh] == [
        "01_nganh.png",
        "02_tuong_quan.png",
        "03_co_cau.png",
        "04_phan_bo.png",
        "05_luong_nganh_cap.png",
        "06_quy_mo.png",
        "07_do_phu.png",
    ]
    assert all(hinh.parent == thu_muc_ra and hinh.is_file() for hinh in cac_hinh)

    khong_co_luong = df.assign(annual_salary_usd=float("nan"))
    cac_hinh_thieu_luong = ve_bieu_do(khong_co_luong, tmp_path / "thieu_luong")

    assert len(cac_hinh_thieu_luong) == 7
    assert all(hinh.is_file() for hinh in cac_hinh_thieu_luong)


def test_ve_bieu_do_du_lieu_moi_va_dpi(tmp_path):
    from PIL import Image

    df = pd.DataFrame(
        {
            "job_id": range(4),
            "company_id": [1, 2, 3, 4],
            "company_size": [4, 4, 7, 7],
            "formatted_experience_level": ["Entry level", "Director"] * 2,
            "industries": ['[{"industry_name":"Retail"}]'] * 4,
            "normalized_salary": [30000, 80000, 45000, 120000],
            "currency": ["USD"] * 4,
        }
    )
    goc = df.copy()
    for path in ve_bieu_do(df, tmp_path):
        with Image.open(path) as img:
            assert img.format == "PNG"
            assert min(img.info["dpi"]) >= 149.9
            img.verify()
    pd.testing.assert_frame_equal(df, goc)


def test_ve_bieu_do_quy_mo_thieu_luong_ma_o_giua():
    quy_mo = pd.DataFrame(
        {
            "ty_trong_tin": [0.2, 0.3, 0.5],
            "ty_trong_cong_ty": [0.4, 0.3, 0.3],
        },
        index=[1, 2, 3],
    )
    luong = pd.DataFrame(
        {
            "company_size": [1, 3],
            "formatted_experience_level": ["Entry level"] * 2,
            "luong_trung_vi_usd_nam": [50_000, 70_000],
        }
    )

    hinh = BieuDoQuyMo().ve({"quy_mo": quy_mo, "luong_quy_mo": luong})
    duong_luong = hinh.axes[1].lines[0]

    assert duong_luong.get_xdata().tolist() == [1, 2, 3]
    assert pd.isna(duong_luong.get_ydata()[1])


def test_ve_bieu_do_phan_bo_dung_thu_tu_cap_va_trung_vi():
    tin = pd.DataFrame(
        {
            "formatted_experience_level": ["Director", "Entry level", "Entry level"],
            "normalized_salary": [160_000, 40_000, 60_000],
        }
    )

    hinh = BieuDoPhanBo().ve({"luong_theo_cap": tin})
    truc = hinh.axes[0]

    assert [nhan.get_text() for nhan in truc.get_yticklabels()] == [
        "Entry level\nn = 2", "Director\nn = 1",
    ]
    assert [nhan.get_text() for nhan in truc.texts] == ["50.000", "160.000"]


def test_ve_bieu_do_quy_mo_mot_cong_ty():
    quy_mo = pd.DataFrame({"ty_trong_tin": [1], "ty_trong_cong_ty": [1]}, index=[7])
    luong = pd.DataFrame({
        "company_size": [7],
        "formatted_experience_level": ["Entry level"],
        "luong_trung_vi_usd_nam": [70000],
    })
    hinh = BieuDoQuyMo().ve({"quy_mo": quy_mo, "luong_quy_mo": luong})
    assert hinh.axes[1].get_ylim()[1] > 70000

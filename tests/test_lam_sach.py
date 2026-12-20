"""Kiểm thử bước làm sạch bảng tin LinkedIn."""

import sys
from pathlib import Path

import pandas as pd
import pytest

# Cho phép chạy pytest trực tiếp từ thư mục gốc.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.linkedin_jobs.lam_sach import (
    LamSachLinkedIn, kiem_tra_cot, lam_sach, thong_ke_lam_sach,
)
from src.linkedin_jobs.lop_co_so import DuLieuKhongHopLeError

DAU_NAM_2024 = 1704067200000
NGANH_11_20 = '[{"industry_id": 11}, {"industry_id": 20}]'
NGANH_20_11 = '[{"industry_id": 20}, {"industry_id": 11}]'


def _tao_tin(job_id: int, **thay_doi) -> dict:
    """Tạo một tin mẫu hợp lệ, cho phép thay giá trị theo từng ca."""
    return {
        "job_id": job_id,
        "company_id": 10,
        "company_name": "Demo",
        "title": "Data Analyst",
        "location": "Boston, MA",
        "industries": "[]",
        "listed_time": DAU_NAM_2024,
        "formatted_experience_level": "Entry level",
        "currency": "USD",
        "pay_period": "YEARLY",
        "min_salary": 60_000,
        "med_salary": 80_000,
        "max_salary": 100_000,
        **thay_doi,
    }


@pytest.fixture
def mot_tin_hop_le() -> pd.DataFrame:
    """Tạo một bảng một dòng dùng làm cơ sở cho các ca biên."""
    return pd.DataFrame([_tao_tin(101)])


def test_lam_sach_loc_dung_ranh_gioi_nam_utc():
    df = pd.DataFrame(
        [
            _tao_tin(101, listed_time=DAU_NAM_2024 - 1000),
            _tao_tin(102),
            _tao_tin(103, listed_time="sai"),
            _tao_tin(104, listed_time=1735689600000),
            _tao_tin(105, listed_time=DAU_NAM_2024 + 0.5),
        ]
    )
    truoc = df.copy(deep=True)

    ket_qua = LamSachLinkedIn(nam=2024).xu_ly(df)

    assert ket_qua["job_id"].tolist() == [102]
    assert ket_qua.iloc[0]["listed_at"] == pd.Timestamp("2024-01-01T00:00:00Z")
    assert "listed_time" not in ket_qua.columns
    assert thong_ke_lam_sach(df, ket_qua)["kieu_sai"] == 2
    pd.testing.assert_frame_equal(df, truoc)


def test_lam_sach_giu_luong_chuan_hoa_va_dien_med_salary():
    df = pd.DataFrame(
        [
            _tao_tin(
                101,
                formatted_experience_level=None,
                med_salary=None,
                normalized_salary=80_000,
                annual_salary_usd=80_000,
            ),
            _tao_tin(
                102,
                pay_period="HOURLY",
                min_salary=20,
                med_salary=None,
                max_salary=30,
                normalized_salary=52_000,
            ),
            _tao_tin(103, currency="EUR", normalized_salary=80_000),
            _tao_tin(104, min_salary=None, med_salary=None, max_salary=None),
        ]
    )

    ket_qua = lam_sach(df).set_index("job_id")

    assert ket_qua.index.tolist() == [101, 102, 103, 104]
    assert ket_qua.loc[101, "formatted_experience_level"] == "Not specified"
    assert ket_qua.loc[101, "med_salary"] == 80_000
    assert ket_qua.loc[102, "med_salary"] == 25
    pd.testing.assert_series_equal(
        ket_qua["normalized_salary"], df.set_index("job_id")["normalized_salary"]
    )
    assert "annual_salary_usd" not in ket_qua.columns


def test_lam_sach_loc_trung_theo_tap_nganh_va_cap_kinh_nghiem():
    df = pd.DataFrame(
        [
            _tao_tin(101, industries=NGANH_11_20),
            _tao_tin(102, industries=NGANH_20_11, listed_time=DAU_NAM_2024 + 1000),
            _tao_tin(
                103,
                industries=NGANH_11_20,
                formatted_experience_level=None,
                listed_time=DAU_NAM_2024 + 2000,
            ),
            _tao_tin(
                104, industries=NGANH_11_20, formatted_experience_level="Director"
            ),
            _tao_tin(105, industries='[{"industry_id": 11}]'),
            _tao_tin(106, industries=NGANH_11_20, title=" "),
            _tao_tin(107, industries=NGANH_11_20, title=" "),
            _tao_tin(108, industries=NGANH_11_20, location=" \t"),
            _tao_tin(109, industries=NGANH_11_20, location=" \t"),
        ]
    )

    ket_qua = LamSachLinkedIn(nam=2024).xu_ly(df)

    assert ket_qua["job_id"].tolist() == [102, 104, 105, 106, 107, 108, 109]


def test_lam_sach_nhom_toan_thieu_kinh_nghiem_chon_ma_lon_hon_khi_cung_moc():
    df = pd.DataFrame(
        [
            _tao_tin(102, industries=NGANH_11_20, formatted_experience_level=None),
            _tao_tin(101, industries=NGANH_11_20, formatted_experience_level=None),
        ]
    )

    ket_qua = LamSachLinkedIn(nam=2024).xu_ly(df)

    assert ket_qua["job_id"].tolist() == [102]
    assert ket_qua.iloc[0]["formatted_experience_level"] == "Not specified"


@pytest.mark.parametrize(
    "thay_doi",
    [{"title": None}, {"location": None}, {"industries": "[]"}],
)
def test_lam_sach_giu_tin_thieu_thong_tin_gom_nhom(thay_doi):
    du_lieu = {"industries": NGANH_11_20, **thay_doi}
    df = pd.DataFrame([_tao_tin(101, **du_lieu), _tao_tin(102, **du_lieu)])

    ket_qua = LamSachLinkedIn(nam=2024).xu_ly(df)

    assert ket_qua["job_id"].tolist() == [101, 102]


def test_thong_ke_lam_sach_khop_dap_so_tinh_tay():
    trung_hoan_toan = _tao_tin(101, formatted_experience_level=None)
    df = pd.DataFrame(
        [
            trung_hoan_toan,
            trung_hoan_toan.copy(),
            _tao_tin(102, listed_time="sai"),
            _tao_tin(103, listed_time=DAU_NAM_2024 - 1000),
            _tao_tin(104, industries=NGANH_11_20),
            _tao_tin(105, industries=NGANH_20_11),
        ]
    )

    sau = LamSachLinkedIn(nam=2024).xu_ly(df)

    assert sau["job_id"].tolist() == [101, 105]
    assert thong_ke_lam_sach(df, sau) == {
        "gia_tri_thieu": 1,
        "ban_ghi_trung": 2,
        "kieu_sai": 1,
        "danh_muc_chuan_hoa": 0,
    }


def test_thong_ke_lam_sach_bang_khong_co_loi(mot_tin_hop_le):
    sau = lam_sach(mot_tin_hop_le)

    assert thong_ke_lam_sach(mot_tin_hop_le, sau) == {
        "gia_tri_thieu": 0,
        "ban_ghi_trung": 0,
        "kieu_sai": 0,
        "danh_muc_chuan_hoa": 0,
    }


def test_lam_sach_bao_loi_khi_bang_rong(mot_tin_hop_le):
    df = mot_tin_hop_le.iloc[:0]

    with pytest.raises(DuLieuKhongHopLeError, match="Bảng đầu vào rỗng"):
        lam_sach(df)


def test_lam_sach_bao_loi_khi_thieu_cot_bat_buoc(mot_tin_hop_le):
    df = mot_tin_hop_le.drop(columns="listed_time")

    with pytest.raises(DuLieuKhongHopLeError, match="Thiếu cột bắt buộc: listed_time"):
        lam_sach(df)


def test_lam_sach_bao_loi_khi_listed_time_toan_thieu(mot_tin_hop_le):
    df = mot_tin_hop_le.assign(listed_time=None)

    with pytest.raises(DuLieuKhongHopLeError, match="listed_time toàn giá trị thiếu"):
        lam_sach(df)


def test_lam_sach_loai_tin_thieu_ma_hoac_ten_cong_ty():
    df = pd.DataFrame(
        [
            _tao_tin(101),
            _tao_tin(102, company_id=None),
            _tao_tin(103, company_name="   "),
            _tao_tin(104, company_id="", company_name=None),
        ]
    )

    sau = LamSachLinkedIn(nam=2024).xu_ly(df)

    assert sau["job_id"].tolist() == [101]
    assert thong_ke_lam_sach(df, sau)["ban_ghi_trung"] == 0


def test_dien_med_salary():
    df = pd.DataFrame(
        {
            "min_salary": [1000, 1000, 1000, None, None],
            "max_salary": [2000, 2000, None, 2000, None],
            "med_salary": [1400, None, None, None, None],
        }
    )

    ket_qua = LamSachLinkedIn.dien_med_salary(df)
    mong_doi = pd.Series(
        [1400.0, 1500.0, 1000.0, 2000.0, float("nan")],
        name="med_salary",
    )

    pd.testing.assert_series_equal(ket_qua, mong_doi)


def test_lam_sach_chuan_hoa_khoang_trang_truoc_khi_loai_trung():
    df = pd.DataFrame(
        [
            _tao_tin(
                101,
                company_name="  Demo  Company ",
                title=" Data\t Analyst  ",
                industries=NGANH_11_20,
            ),
            _tao_tin(
                102,
                company_name="Demo Company",
                title="Data Analyst",
                industries=NGANH_11_20,
                listed_time=DAU_NAM_2024 + 1000,
            ),
            _tao_tin(103, company_name=" Other  Company ", title=None),
        ]
    )
    truoc = df.copy(deep=True)

    ket_qua = LamSachLinkedIn(nam=2024).xu_ly(df).set_index("job_id")

    assert ket_qua.index.tolist() == [102, 103]
    assert ket_qua.loc[102, "title"] == "Data Analyst"
    assert ket_qua.loc[103, "company_name"] == "Other Company"
    assert pd.isna(ket_qua.loc[103, "title"])
    assert thong_ke_lam_sach(df, ket_qua.reset_index())["ban_ghi_trung"] == 1
    pd.testing.assert_frame_equal(df, truoc)


def test_lam_sach_sua_luong_da_xac_minh_va_giu_ngoai_lai():
    df = pd.DataFrame(
        [
            _tao_tin(
                job_id,
                min_salary=thap,
                max_salary=cao,
                med_salary=None,
                pay_period=ky,
                normalized_salary=luong,
            )
            for job_id, thap, cao, ky, luong in [
                (3894904665, 14.5, 15.25, "YEARLY", 14.875),
                (3901357533, 15, 15, "YEARLY", 15),
                (3891257272, 1, 1, "YEARLY", 1),
                (3886471794, 240000, 275000, "HOURLY", 535600000),
                (105, 15, 15, "YEARLY", 15),
            ]
        ]
    )
    sau = LamSachLinkedIn(2024).xu_ly(df).set_index("job_id")
    assert sau.index.tolist() == df["job_id"].tolist()
    assert sau["pay_period"].tolist() == [
        "HOURLY",
        "HOURLY",
        "YEARLY",
        "HOURLY",
        "YEARLY",
    ]
    assert sau.loc[[3894904665, 3901357533], "normalized_salary"].tolist() == [
        30940,
        31200,
    ]
    cot_luong = ["min_salary", "med_salary", "max_salary", "normalized_salary"]
    assert sau.loc[3891257272, cot_luong].isna().all()
    assert sau.loc[[3886471794, 105], "normalized_salary"].tolist() == [535600000, 15]


def test_thong_ke_lam_sach_doi_ky_luong_va_trung():
    """Hai dòng giống nhau, giữ một, điền cấp và sửa đúng một kỳ lương."""
    from pathlib import Path

    df = pd.read_csv(Path(__file__).parent / "du_lieu_mau" / "ky_luong.csv")
    sau = lam_sach(df)
    assert sau["normalized_salary"].tolist() == [30940.0]
    assert thong_ke_lam_sach(df, sau) == {
        "gia_tri_thieu": 1,
        "ban_ghi_trung": 1,
        "kieu_sai": 0,
        "danh_muc_chuan_hoa": 1,
    }


def test_lam_sach_hai_lan_cung_dau_vao_va_khong_sua_ban_goc():
    df = pd.DataFrame([
        _tao_tin(100, min_salary="không rõ", max_salary="90000",
                 normalized_salary="inf", formatted_experience_level=" ENTRY LEVEL ",
                 pay_period=" yearly ", currency=" usd "),
        _tao_tin(101, formatted_experience_level="  ", normalized_salary="70000"),
    ])
    truoc = df.copy(deep=True)
    sau = lam_sach(df)
    pd.testing.assert_frame_equal(sau, lam_sach(df))
    pd.testing.assert_frame_equal(df, truoc)
    assert sau["formatted_experience_level"].tolist() == ["Entry level", "Not specified"]
    assert pd.isna(sau.loc[0, "min_salary"]) and pd.isna(sau.loc[0, "normalized_salary"])
    assert thong_ke_lam_sach(df, sau.iloc[::-1]) == {
        "gia_tri_thieu": 1, "ban_ghi_trung": 0, "kieu_sai": 2, "danh_muc_chuan_hoa": 3,
    }


def test_thong_ke_lam_sach_tu_choi_bang_khac_mau(mot_tin_hop_le):
    sau = lam_sach(mot_tin_hop_le).assign(job_id=999)
    with pytest.raises(DuLieuKhongHopLeError, match="job_id"):
        thong_ke_lam_sach(mot_tin_hop_le, sau)


def test_lam_sach_bao_loi_sau_khi_loc_het(mot_tin_hop_le):
    with pytest.raises(DuLieuKhongHopLeError, match="listed_time"):
        lam_sach(mot_tin_hop_le.assign(listed_time="sai"))


def _kiem_tra(cot, gia_tri, bang="postings"):
    """Tạo cột chuỗi mẫu và trả kết quả khảo sát của cột đó."""
    goc = pd.Series(gia_tri, name=cot, dtype="string")
    truoc = goc.copy()
    ket_qua = kiem_tra_cot(bang, goc, {"ky_luong": ["YEARLY", "HOURLY"]})
    pd.testing.assert_series_equal(goc, truoc)
    assert all(not m.isna().any() and mo_ta for m, mo_ta in ket_qua.values())
    return {loai: m[m].index.tolist() for loai, (m, _) in ket_qua.items()}


def test_kiem_tra_cot_chi_dem_lap_gia_tri_goc_co_du_lieu():
    kq = _kiem_tra("title", [None, None, " ", " ", "A B", "A B", " A  B ", "A B"])
    assert kq == {
        "Thiếu": [0, 1, 2, 3],
        "Lặp dư": [5, 7],
        "Thuộc nhóm lặp": [4, 5, 7],
        "Cần chuẩn hóa": [6],
    }


def test_kiem_tra_cot_phan_biet_nhan_sai_danh_muc_va_nhan_can_chuan_hoa():
    kq = _kiem_tra("pay_period", ["YEARLY", " hourly ", "MONTH", None, ""])
    assert kq["Cần chuẩn hóa"] == [1]
    assert kq["Sai quy tắc"] == [2]
    assert kq["Thiếu"] == [3, 4]


@pytest.mark.parametrize(
    "cot,hop_le,sai",
    [
        ("company_id", ["1", "21.0"], ["0", "-1", "inf", "1.5", "abc"]),
        ("company_size", ["1", "7"], ["0", "8", "6.5"]),
        ("listed_time", ["1713397508000.0"], ["1.5", "abc", "inf"]),
        ("med_salary", ["0", "14.50"], ["-3", "inf", "-inf", "abc"]),
        ("sponsored", ["0", "1"], ["2", "abc"]),
        ("views", ["0", "5"], ["2.5", "-1"]),
        ("application_url", ["https://example.org"], ["http:///p", "example.org"]),
        ("currency", ["usd", "CAD"], ["1", "US"]),
    ],
)
def test_kiem_tra_cot_chi_dem_sai_khi_co_du_lieu(cot, hop_le, sai):
    kq = _kiem_tra(cot, [*hop_le, *sai, None, " "])
    assert kq["Sai quy tắc"] == list(range(len(hop_le), len(hop_le) + len(sai)))


def test_kiem_tra_cot_ma_buu_chinh_theo_bang():
    ma = ["08540", "8540", "E1 8EE"]
    assert _kiem_tra("zip_code", ma)["Sai quy tắc"] == [1, 2]
    assert "Sai quy tắc" not in _kiem_tra("zip_code", ma, "companies")

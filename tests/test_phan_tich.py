"""Kiểm tra số đếm, trung vị, điều kiện đủ mẫu và các bảng phân tích."""

import json

import sys
from pathlib import Path

import pandas as pd
import pytest

# Cho phép chạy pytest trực tiếp từ thư mục gốc.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.linkedin_jobs.lop_co_so import DuLieuKhongHopLeError
from src.linkedin_jobs.phan_tich import tong_hop, PhanTichLinkedIn
from src.linkedin_jobs.phan_tich import tra_loi_cau_hoi, CAP, LUONG


@pytest.fixture
def tin() -> pd.DataFrame:
    """Tạo tin có nhiều ngành, hai mã quy mô và lương ở hai biên của ngưỡng."""
    return pd.DataFrame(
        {
            "job_id": range(8),
            "company_id": [1, 2, 3, 4, 5, 6, 7, 8],
            "company_size": [4, 4, 4, 4, 7, 7, 7, 7],
            "industries": [
                json.dumps([{"industry_name": x} for x in ds])
                for ds in ["AB", "A", "A", "A", "B", "B", "B", "C"]
            ],
            CAP: ["Entry level"] * 2
            + ["Director", "Executive"]
            + ["Entry level"] * 2
            + ["Director", None],
            "currency": ["USD"] * 6 + ["EUR", "USD"],
            "normalized_salary": [
                15000,
                500000,
                100000,
                200000,
                14999,
                500001,
                70000,
                None,
            ],
            "med_salary": [15000, 500000, 100000, 200000, 14999, 500001, 70000, None],
        }
    )


def phan_tich_mau(tin: pd.DataFrame, n: int = 2) -> dict:
    """Tổng hợp với ngưỡng nhỏ để so sánh được các nhóm trong mẫu thử."""
    return PhanTichLinkedIn().lap_bang(tin, n)


def test_tong_hop_theo_nganh_dem_mot_lan_moi_tin_va_ten_nganh():
    df = pd.DataFrame(
        {
            "job_id": [101, 102, 103],
            "formatted_experience_level": ["Entry level"] * 3,
            "annual_salary_usd": [60_000, 100_000, None],
            "industries": [
                json.dumps(
                    [
                        {"industry_id": 11, "industry_name": "Retail"},
                        {"industry_id": 22, "industry_name": "Retail"},
                        {"industry_id": 33, "industry_name": "Technology"},
                    ]
                ),
                json.dumps([{"industry_id": 11, "industry_name": "Retail"}]),
                json.dumps([{"industry_id": 11, "industry_name": "Retail"}]),
            ],
        }
    )

    theo_nganh = tong_hop(df, ["industry_name"]).set_index("industry_name")
    retail = theo_nganh.loc["Retail"]

    assert retail["so_tin"] == 3
    assert retail["so_tin_co_luong"] == 2
    assert retail["ty_le_co_luong"] == pytest.approx(2 / 3)
    assert retail["luong_trung_vi_usd_nam"] == 80_000
    assert theo_nganh.loc["Technology", "so_tin"] == 1

    theo_kinh_nghiem = tong_hop(df, ["formatted_experience_level"])
    assert theo_kinh_nghiem.loc[0, "so_tin"] == 3


def test_lap_bang_so_sanh_quy_mo_dung_nguong_tin_co_luong():
    retail = json.dumps([{"industry_id": 11, "industry_name": "Retail"}])
    df = pd.DataFrame(
        {
            "job_id": [101, 102, 103, 104, 105, 106, 107],
            "industries": [retail] * 7,
            "formatted_experience_level": ["Entry level"] * 7,
            "company_size": [1, 1, 2, 2, 3, 3, None],
            "annual_salary_usd": [
                50_000,
                70_000,
                100_000,
                120_000,
                900_000,
                None,
                800_000,
            ],
        }
    )

    phan_tich = PhanTichLinkedIn()
    ket_qua = phan_tich.lap_bang(df, n=2)["so_sanh_quy_mo"]

    assert len(ket_qua) == 1
    dong = ket_qua.iloc[0]
    assert dong["industry_name"] == "Retail"
    assert dong["formatted_experience_level"] == "Entry level"
    assert dong["so_ma_quy_mo_dat_nguong"] == 2
    assert dong["ma_quy_mo_trung_vi_thap"] == 1
    assert dong["trung_vi_thap_usd_nam"] == 60_000
    assert dong["ma_quy_mo_trung_vi_cao"] == 2
    assert dong["trung_vi_cao_usd_nam"] == 110_000
    assert dong["chenh_lech_usd_nam"] == 50_000

    assert phan_tich.lap_bang(df, n=3)["so_sanh_quy_mo"].empty
    tom_tat = phan_tich.tra_loi_cau_hoi(df, nguong_co_luong=2)
    assert tom_tat["so_tin_toan_mau"] == 7
    assert tom_tat["so_tin_co_luong_toan_mau"] == 6
    assert tom_tat["so_cap_nganh_kinh_nghiem_so_sanh_duoc"] == 1
    assert tom_tat["chenh_lech_quy_mo_lon_nhat_usd_nam"] == 50_000

    khong_du_mau = phan_tich.tra_loi_cau_hoi(df, nguong_co_luong=3)
    assert khong_du_mau["so_cap_nganh_kinh_nghiem_so_sanh_duoc"] == 0
    assert "chenh_lech_quy_mo_lon_nhat_usd_nam" not in khong_du_mau


@pytest.mark.parametrize(
    ("so_luong_ma_2", "so_cap_ky_vong"),
    [(30, 1), (29, 0)],
)
def test_tra_loi_cau_hoi_dung_nguong_mac_dinh(so_luong_ma_2, so_cap_ky_vong):
    retail = '[{"industry_id": 11, "industry_name": "Retail"}]'
    tong_so_tin = 30 + so_luong_ma_2

    df = pd.DataFrame(
        {
            "job_id": range(1, tong_so_tin + 1),
            "industries": [retail] * tong_so_tin,
            "formatted_experience_level": ["Entry level"] * tong_so_tin,
            "company_size": [1] * 30 + [2] * so_luong_ma_2,
            "annual_salary_usd": [60_000] * 30 + [100_000] * so_luong_ma_2,
        }
    )

    ket_qua = tra_loi_cau_hoi(df)

    assert ket_qua["so_tin_toan_mau"] == tong_so_tin
    assert ket_qua["so_cap_nganh_kinh_nghiem_so_sanh_duoc"] == so_cap_ky_vong

    assert ket_qua["so_cap_nguong_20"] == 1
    assert ket_qua["chenh_lech_max_nguong_20_usd_nam"] == 40_000
    assert ket_qua["so_cap_nguong_50"] == 0
    if so_cap_ky_vong:
        assert ket_qua["chenh_lech_quy_mo_lon_nhat_usd_nam"] == 40_000
    else:
        assert "chenh_lech_quy_mo_lon_nhat_usd_nam" not in ket_qua


def test_tong_hop_nhom_khong_co_luong_van_dem_du_tin():
    df = pd.DataFrame(
        {
            "job_id": [101, 102],
            "formatted_experience_level": ["Entry level"] * 2,
            "annual_salary_usd": [float("nan")] * 2,
        }
    )

    bang = tong_hop(df, ["formatted_experience_level"])
    assert len(bang) == 1

    dong = bang.iloc[0]
    assert dong["so_tin"] == 2
    assert dong["so_tin_co_luong"] == 0
    assert dong["ty_le_co_luong"] == 0
    assert pd.isna(dong["luong_trung_vi_usd_nam"])


def test_tra_loi_cau_hoi_mau_luong_va_do_phu(tin):
    ban_goc = tin.copy(deep=True)
    kq = PhanTichLinkedIn().tra_loi_cau_hoi(tin, 2)
    assert kq["so_tin_co_luong_toan_mau"] == 4
    assert kq["ty_le_co_thong_tin_luong"] == 7 / 8
    assert kq["trung_vi_toan_mau_usd_nam"] == 150000
    json.dumps(kq, allow_nan=False)
    pd.testing.assert_frame_equal(tin, ban_goc)


def test_lap_bang_co_cau_va_luong_theo_nganh_cap(tin):
    k = phan_tich_mau(tin)
    assert k["co_cau"].loc["Toàn mẫu", "Entry level"] == 0.5
    assert k["co_cau"].loc["B", "Entry level"] == 0.75
    assert k["luong_nganh_cap"].loc["A", "Director+"] == 150000
    assert pd.isna(k["luong_nganh_cap"].loc["B", "Entry level"])
    assert k["so_mau_nganh_cap"].loc["B", "Entry level"] == 1
    assert k["top_entry"].industry_name.tolist() == ["A"]
    assert k["top_entry"].iloc[0][LUONG] == 257500
    assert k["do_phu_quy_mo_cap"].loc[7, "Entry level"] == 1
    assert k["theo_cap"].loc["Not specified", "so_tin"] == 1


def test_lap_bang_trung_vi_va_cong_ty(tin):
    k = phan_tich_mau(tin)
    bang = k["luong_quy_mo"]
    pd.testing.assert_frame_equal(bang, phan_tich_mau(tin)["luong_quy_mo"])
    tin.loc[1, "company_id"] = 1
    tin.loc[1, "company_size"] = None
    k = phan_tich_mau(tin)
    assert k["quy_mo"].loc[4, "so_tin"] == 4
    assert k["quy_mo"].loc[4, "so_cong_ty"] == 3
    assert k["quy_mo"].loc[4, "ty_trong_cong_ty"] == pytest.approx(3 / 7)


def test_tra_loi_cau_hoi_nganh_dan_dau_khac_nhom_dan_dau(tin):
    tin.loc[:3, "industries"] = '[{"industry_name":"A"}]'
    k = PhanTichLinkedIn().tra_loi_cau_hoi(tin, 1)
    assert k["nganh_nhieu_tin_nhat"] == "A"
    tin.loc[6, CAP] = "Entry level"
    k = PhanTichLinkedIn().tra_loi_cau_hoi(tin, 1)
    assert k["nganh_cua_nhom_nhieu_tin_nhat"] == "B"


@pytest.mark.parametrize("nguong", [0, -2, 1.5, True])
def test_tra_loi_cau_hoi_tu_choi_nguong_sai(tin, nguong):
    with pytest.raises(ValueError, match="nguyên dương"):
        PhanTichLinkedIn().tra_loi_cau_hoi(tin, nguong)


@pytest.mark.parametrize("ma", [None, 0])
def test_tong_hop_ma_tin_thieu_hoac_trung(tin, ma):
    tin.loc[1, "job_id"] = ma
    with pytest.raises(ValueError, match="job_id"):
        tong_hop(tin, [CAP])


def test_lap_bang_thieu_nganh_va_luong(tin):
    tin["industries"] = None
    tin["normalized_salary"] = float("nan")
    k = phan_tich_mau(tin)
    assert k["top_nganh"].empty
    assert k["nganh_du_mau"].empty
    assert k["luong_quy_mo"].empty




@pytest.mark.parametrize("theo", [[], [CAP, CAP], ["khong_co_cot"]])
def test_tong_hop_tu_choi_nhom_sai(tin, theo):
    with pytest.raises(DuLieuKhongHopLeError):
        tong_hop(tin, theo)


def test_tra_loi_cau_hoi_tu_choi_json_hong(tin):
    with pytest.raises(DuLieuKhongHopLeError, match="industries"):
        tra_loi_cau_hoi(tin.assign(industries="{sai"))


def test_tra_loi_cau_hoi_khong_co_nganh_va_luong(tin):
    df = tin.assign(industries="[]", normalized_salary=None, company_size=None)
    kq = tra_loi_cau_hoi(df)
    assert kq["so_tin_toan_mau"] == len(df)
    assert kq["so_tin_co_luong_toan_mau"] == 0
    assert "trung_vi_toan_mau_usd_nam" not in kq
    assert "nganh_nhieu_tin_nhat" not in kq
    json.dumps(kq, allow_nan=False)

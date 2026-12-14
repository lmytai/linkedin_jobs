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
    return pd.DataFrame([_tao_tin(101)])
def test_lam_sach_loc_dung_ranh_gioi_nam_utc():
    df = pd.DataFrame(
        [
            _tao_tin(101, listed_time=DAU_NAM_2024 - 1000),
            _tao_tin(102),
            _tao_tin(103, listed_time="sai"),
            _tao_tin(104, listed_time=1735689600000),
        ]
    )
    truoc = df.copy(deep=True)
    ket_qua = LamSachLinkedIn(nam=2024).xu_ly(df)
    assert ket_qua["job_id"].tolist() == [102]
    assert ket_qua.iloc[0]["listed_at"] == pd.Timestamp("2024-01-01T00:00:00Z")
    assert "listed_time" not in ket_qua.columns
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


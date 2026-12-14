import json
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path
import pandas as pd
import pytest
import yaml
# Cho phép chạy pytest trực tiếp từ thư mục gốc.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.linkedin_jobs.cau_hinh import CauHinh
from src.linkedin_jobs.lop_co_so import DuLieuKhongHopLeError
from src.linkedin_jobs.nap import NapLinkedIn, nap_du_lieu
GOC = Path(__file__).resolve().parents[1]
MAU = GOC / "tests/du_lieu_mau"
def test_ghep_cong_ty_giu_tin_thieu_va_khong_khop_ma(tmp_path):
    pd.DataFrame(
        {
            "job_id": [101, 102, 103],
            "company_id": [10, None, 99],
        }
    ).to_csv(tmp_path / "postings.csv", index=False)
    pd.DataFrame(
        {
            "company_id": [10],
            "company_size": [3],
        }
    ).to_csv(tmp_path / "companies.csv", index=False)
    cau_hinh_nap = {
        "postings": {
            "duong_dan": "postings.csv",
            "cot": ["job_id", "company_id"],
        },
        "companies": {
            "duong_dan": "companies.csv",
            "cot": ["company_id", "company_size"],
        },
    }
    nap = NapLinkedIn(cau_hinh_nap, tmp_path)
    ket_qua = nap.ghep_cong_ty()
    assert ket_qua["job_id"].tolist() == [101, 102, 103]
    quy_mo = ket_qua.set_index("job_id")["company_size"]
    assert quy_mo.loc[101] == 3
    assert pd.isna(quy_mo.loc[102])
    assert pd.isna(quy_mo.loc[103])
def test_nap_du_lieu_giu_mot_dong_moi_tin_va_du_nganh(tmp_path):
    du_lieu = {
        "postings": pd.DataFrame(
            {
                "job_id": [101, 102],
                "company_id": [10, 10],
            }
        ),
        "companies": pd.DataFrame(
            {
                "company_id": [10],
                "company_size": [3],
            }
        ),
        "job_industries": pd.DataFrame(
            {
                "job_id": [101, 101],
                "industry_id": [20, 11],
            }
        ),
        "industries": pd.DataFrame(
            {
                "industry_id": [11, 20],
                "industry_name": ["Retail", None],
            }
        ),
    }
    cau_hinh_nap = {}
    for ten, df in du_lieu.items():
        ten_tep = f"{ten}.csv"
        df.to_csv(tmp_path / ten_tep, index=False)
        cau_hinh_nap[ten] = {
            "duong_dan": ten_tep,
            "cot": df.columns.tolist(),
        }
    ket_qua = NapLinkedIn(cau_hinh_nap, tmp_path).doc()
    assert ket_qua["job_id"].tolist() == [101, 102]
    nganh = ket_qua.set_index("job_id")["industries"]
    assert json.loads(nganh.loc[101]) == [
        {"industry_id": 11, "industry_name": "Retail"},
        {"industry_id": 20, "industry_name": None},
    ]
    assert json.loads(nganh.loc[102]) == []


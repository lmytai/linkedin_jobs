import pandas as pd
import json
import yaml
import pytest
from src.linkedin_jobs.nap import NapLinkedIn, nap_du_lieu


def test_ghep_cong_ty_giu_tin_thieu_va_khong_khop_ma(tmp_path):
    # Ba tin: có công ty khớp, thiếu mã và có mã không khớp.
    pd.DataFrame({
        "job_id": [101, 102, 103],
        "company_id": [10, None, 99],
    }).to_csv(tmp_path / "postings.csv", index=False)

    pd.DataFrame({
        "company_id": [10],
        "company_size": [3],
    }).to_csv(tmp_path / "companies.csv", index=False)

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

def test_xu_ly_giu_mot_dong_moi_tin_va_du_nganh(tmp_path):
    du_lieu = {
        "postings": pd.DataFrame({
            "job_id": [101, 102],
            "company_id": [10, 10],
        }),
        "companies": pd.DataFrame({
            "company_id": [10],
            "company_size": [3],
        }),
        "job_industries": pd.DataFrame({
            "job_id": [101, 101],
            "industry_id": [20, 11],
        }),
        "industries": pd.DataFrame({
            "industry_id": [11, 20],
            "industry_name": ["Retail", None],
        }),
    }

    cau_hinh_nap = {}
    for ten, df in du_lieu.items():
        ten_tep = f"{ten}.csv"
        df.to_csv(tmp_path / ten_tep, index=False)
        cau_hinh_nap[ten] = {
            "duong_dan": ten_tep,
            "cot": df.columns.tolist(),
        }

    ket_qua = NapLinkedIn(cau_hinh_nap, tmp_path).xu_ly()

    assert ket_qua["job_id"].tolist() == [101, 102]

    nganh = ket_qua.set_index("job_id")["industries"]
    assert json.loads(nganh.loc[101]) == [
        {"industry_id": 11, "industry_name": "Retail"},
        {"industry_id": 20, "industry_name": None},
    ]
    assert json.loads(nganh.loc[102]) == []

def test_nap_du_lieu_doc_bon_csv_tu_thu_muc_mau(tmp_path):
    with open("cau_hinh.yaml", encoding="utf-8") as tep:
        cot_postings = yaml.safe_load(tep)["nap"]["postings"]["cot"]

    # Những cột còn lại theo YAML được để trống trong mẫu.
    postings = pd.DataFrame({
        "job_id": [101, 102],
        "company_id": [10, None],
    }).reindex(columns=cot_postings)

    cac_bang = {
        "postings.csv": postings,
        "companies/companies.csv": pd.DataFrame({
            "company_id": [10],
            "company_size": [3],
        }),
        "jobs/job_industries.csv": pd.DataFrame({
            "job_id": [101, 101],
            "industry_id": [20, 11],
        }),
        "mappings/industries.csv": pd.DataFrame({
            "industry_id": [11, 20],
            "industry_name": ["Retail", None],
        }),
    }

    for ten_tep, df in cac_bang.items():
        duong_dan = tmp_path / ten_tep
        duong_dan.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(duong_dan, index=False)

    ket_qua = nap_du_lieu(tmp_path)

    assert ket_qua.columns.tolist() == cot_postings + ["company_size", "industries"]
    assert ket_qua["job_id"].tolist() == [101, 102]

    theo_tin = ket_qua.set_index("job_id")
    assert theo_tin.loc[101, "company_size"] == 3
    assert pd.isna(theo_tin.loc[102, "company_size"])
    assert json.loads(theo_tin.loc[101, "industries"]) == [
        {"industry_id": 11, "industry_name": "Retail"},
        {"industry_id": 20, "industry_name": None},
    ]
    assert json.loads(theo_tin.loc[102, "industries"]) == []


def test_nap_du_lieu_bao_loi_khi_thieu_postings(tmp_path):
    with pytest.raises(FileNotFoundError, match=r"postings\.csv"):
        nap_du_lieu(tmp_path)

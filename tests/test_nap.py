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

def test_nap_du_lieu_doc_bon_csv_tu_thu_muc_mau(tmp_path):
    with open("cau_hinh.yaml", encoding="utf-8") as tep:
        cot_postings = yaml.safe_load(tep)["nap"]["postings"]["cot"]

    # Những cột còn lại theo YAML được để trống trong mẫu.
    postings = pd.DataFrame(
        {
            "job_id": [101, 102],
            "company_id": [10, None],
        }
    ).reindex(columns=cot_postings)

    cac_bang = {
        "postings.csv": postings,
        "companies/companies.csv": pd.DataFrame(
            {
                "company_id": [10],
                "company_size": [3],
            }
        ),
        "jobs/job_industries.csv": pd.DataFrame(
            {
                "job_id": [101, 101],
                "industry_id": [20, 11],
            }
        ),
        "mappings/industries.csv": pd.DataFrame(
            {
                "industry_id": [11, 20],
                "industry_name": ["Retail", None],
            }
        ),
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


def test_nap_du_lieu_giao_dien_goi():
    """Sáu hàm phải truy cập được qua tên công khai đã khai báo."""
    import src.linkedin_jobs as goi

    assert goi.__all__ == [
        "nap_du_lieu", "lam_sach", "thong_ke_lam_sach",
        "tong_hop", "tra_loi_cau_hoi", "ve_bieu_do",
    ]
    assert all(callable(getattr(goi, ten)) for ten in goi.__all__)

def test_nap_du_lieu_khoa_mo_coi_va_lien_ket_trung(caplog):
    with caplog.at_level(logging.INFO):
        tin = nap_du_lieu(MAU).set_index("job_id")
    assert list(tin.index) == [101, 102, 103, 104, 105, 106]
    assert [x["industry_id"] for x in json.loads(tin.loc[101, "industries"])] == [11, 12]
    assert json.loads(tin.loc[105, "industries"])[0]["industry_name"] is None
    assert pd.isna(tin.loc[105, "company_size"])
    assert tin.loc[106, "industries"] == "[]"
    for muc in ("cap_trung=1", "lien_ket_thieu_khoa=2", "lien_ket_mo_coi=1",
                "ma_nganh_khong_khop=1", "company_id_khong_khop=1"):
        assert muc in caplog.text


@pytest.mark.parametrize(
    ("tep", "khoa"),
    [("postings.csv", "job_id"), ("companies/companies.csv", "company_id"),
     ("mappings/industries.csv", "industry_id")],
)
def test_nap_du_lieu_tu_choi_nhan_dong_khi_khoa_trung(tmp_path, tep, khoa):
    raw = shutil.copytree(MAU, tmp_path / "raw")
    bang = pd.read_csv(raw / tep)
    pd.concat([bang, bang.iloc[:1]]).to_csv(raw / tep, index=False)
    with pytest.raises(DuLieuKhongHopLeError, match=khoa):
        nap_du_lieu(raw)


@pytest.mark.parametrize(
    ("muc", "khoa", "gia_tri"),
    [
        ("nap", "dau_ra", "data/raw/postings.csv"),
        ("lam_sach", "dau_ra", "../ngoai.csv"),
        ("phan_tich", "nguong_co_luong", True),
        ("phan_tich", "luong_min", 900000),
        ("bieu_do", "dpi", 149),
        ("bieu_do", "thu_muc_ra", "data/raw"),
        ("du_an", "seed", -1),
    ],
)
def test_cau_hinh_bat_loi_truoc_khi_ghi(tmp_path, muc, khoa, gia_tri):
    du_lieu = yaml.safe_load((GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
    du_lieu[muc][khoa] = gia_tri
    with pytest.raises(DuLieuKhongHopLeError, match="mau.yaml"):
        CauHinh(du_lieu, Path("mau.yaml"), tmp_path)
    assert not list(tmp_path.iterdir())


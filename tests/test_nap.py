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
    """ kiểm tra giữ cả ba tin sau khi ghép công ty. Chỉ tin có mã công ty khớp mới nhận được quy mô."""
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
    """kiểm tra có  giữ một dòng cho mỗi tin và xếp ngành theo mã không. Giữ mã ngành thiếu tên và trả danh sách
    rỗng cho tin chưa có ngành."""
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
    """Đọc bốn CSV từ thư mục được truyền vào. Kiểm tra thứ tự cột, mã tin, quy mô công ty và
    danh sách ngành sau khi ghép."""
    with open("cau_hinh.yaml", encoding="utf-8") as tep:
        cot_postings = yaml.safe_load(tep)["nap"]["postings"]["cot"]
    # Những cột còn lại theo YAML được để trống trong mẫu. vì chưa đụng tới khi khép chỉ kt các id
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
    """ kiểm tra Khi thư mục trống thiếu postings.csv, bước nạp phải báo FileNotFoundError kèm tên tệp."""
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
    """Kiểm tra sáu tin sau khi ghép và số liên kết trùng, thiếu khóa hoặc không khớp được
    ghi trong nhật ký."""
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
    """Khi khóa của bảng tin, công ty hoặc ngành bị trùng, bước nạp phải báo lỗi kèm tên
    khóa."""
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
    """Cấu hình sai phải báo lỗi kèm tên mau.yaml và để thư mục đầu ra trống."""
    du_lieu = yaml.safe_load((GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
    du_lieu[muc][khoa] = gia_tri
    with pytest.raises(DuLieuKhongHopLeError, match="mau.yaml"):
        CauHinh(du_lieu, Path("mau.yaml"), tmp_path)
    assert not list(tmp_path.iterdir())

@pytest.fixture
def du_an_nho(tmp_path):
    """Dựng một bản độc lập, chỉ có mã và bốn nguồn mẫu."""
    shutil.copy(GOC / "chay.py", tmp_path)
    shutil.copytree(GOC / "src", tmp_path / "src", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(MAU, tmp_path / "data/raw")
    cau_hinh = yaml.safe_load((GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
    cau_hinh["phan_tich"].update(nguong_co_luong=2)
    cau_hinh["bieu_do"].update(dpi=150, so_nhom=1)
    (tmp_path / "mau.yaml").write_text(yaml.safe_dump(cau_hinh), encoding="utf-8")
    return tmp_path


def _chay(goc, buoc):
    return subprocess.run(
        [sys.executable, "chay.py", "--giai-doan", buoc, "--cau-hinh", "mau.yaml"],
        cwd=goc, capture_output=True, text=True, encoding="utf-8", timeout=120,
        env={**os.environ, "PYTHONUTF8": "1"},
    )


def test_lam_sach_chon_nam_theo_yaml(du_an_nho):
    """kiểm tra bước làm sạch phải báo lỗi khi thiếu tin năm 2023. Khi đổi tin 101 sang năm đó theo
    UTC, kết quả chỉ còn tin 101."""
    tep = du_an_nho / "mau.yaml"
    cfg = yaml.safe_load(tep.read_text(encoding="utf-8"))
    cfg["lam_sach"]["nam"] = 2023
    tep.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    assert _chay(du_an_nho, "nap").returncode == 0
    loi = _chay(du_an_nho, "lam-sach")
    assert loi.returncode != 0 and "Traceback" not in loi.stderr
    assert "2023" in loi.stderr and "lam_sach.nam" in loi.stderr

    # Chỉ đổi thời điểm của một tin trong bảng trung gian của dự án thử.
    bang = du_an_nho / cfg["nap"]["dau_ra"]
    tin = pd.read_csv(bang)
    tin.loc[tin["job_id"].eq(101), "listed_time"] = 1704067199999
    tin.to_csv(bang, index=False)
    lan_chay = _chay(du_an_nho, "lam-sach")
    assert lan_chay.returncode == 0, lan_chay.stderr
    sach = pd.read_csv(du_an_nho / cfg["lam_sach"]["dau_ra"])
    assert sach["job_id"].tolist() == [101]
    assert pd.to_datetime(sach["listed_at"], utc=True).dt.year.tolist() == [2023]


def test_chay_tat_ca_tu_thu_muc_trong(du_an_nho):
    """kiểm tra thứ tự bốn giai đoạn, nội dung CSV gốc, nhật ký, số liệu tóm tắt và các tệp
    đầu ra gồm bảy hình và tám bảng."""
    goc = du_an_nho
    raw = goc / "data/raw"
    truoc = {tep: tep.read_bytes() for tep in raw.rglob("*.csv")}
    lan_chay = _chay(goc, "tat-ca")
    assert lan_chay.returncode == 0, lan_chay.stderr
    cac_buoc = ["nap", "lam-sach", "phan-tich", "bieu-do"]
    assert lan_chay.stdout.splitlines() == [f"[xong] {ten}" for ten in cac_buoc]
    assert {tep: tep.read_bytes() for tep in raw.rglob("*.csv")} == truoc
    nhat_ky = (goc / "ket_qua/nhat_ky.log").read_text(encoding="utf-8")
    for ten in cac_buoc:
        assert f"Bắt đầu {ten}" in nhat_ky
        assert f"{ten} | so_dong_vao=" in nhat_ky
    tom_tat = json.loads((goc / "ket_qua/tom_tat.json").read_text(encoding="utf-8"))
    assert set(tom_tat) == {
        "nhom", "thanh_vien", "cau_hoi", "nguon_du_lieu", "so_dong_tho", "so_dong_sach",
        "thong_ke_lam_sach", "ket_qua", "hinh", "bang", "seed", "phien_ban_python",
        "thoi_gian_chay_giay",
    }
    assert (tom_tat["so_dong_tho"], tom_tat["so_dong_sach"]) == (6, 5)
    assert tom_tat["ket_qua"]["chenh_lech_quy_mo_lon_nhat_usd_nam"] == 50000
    assert tom_tat["ket_qua"]["trung_vi_toan_mau_usd_nam"] == 85000
    for khoa in ("hinh", "bang"):
        assert len(set(tom_tat[khoa])) == (7 if khoa == "hinh" else 8)
        assert all((goc / ten).stat().st_size > 0 for ten in tom_tat[khoa])


def test_chay_thieu_cot_neu_ro_tep_va_khong_in_truy_vet(du_an_nho):
    """kiểm tra khi thiếu job_id, bước nạp phải báo rõ tệp và cột, không in Traceback và không tạo tệp
    tóm tắt."""
    tep = du_an_nho / "data/raw/postings.csv"
    pd.read_csv(tep).drop(columns="job_id").to_csv(tep, index=False)
    lan_chay = _chay(du_an_nho, "nap")
    assert lan_chay.returncode != 0
    assert "postings.csv" in lan_chay.stderr and "job_id" in lan_chay.stderr
    assert "Traceback" not in lan_chay.stderr
    assert not (du_an_nho / "ket_qua/tom_tat.json").exists()


def test_nap_du_lieu_hai_nguon_doc_cung_ket_qua():
    """kiểm tra 2 cấch dọc có cho cùng kết qua không ."""
    from src.linkedin_jobs.nap import NguonCsv, NguonCsvTheoKhoi
    cot = ["job_id", "company_id", "title"]
    tep = MAU / "postings.csv"
    pd.testing.assert_frame_equal(
        NguonCsv(tep, cot).doc(), NguonCsvTheoKhoi(tep, cot, 2).doc()
    )


def test_nap_du_lieu_dung_nguon_duoc_truyen_vao(tmp_path):
    """Ghép đúng quy mô công ty, đọc mỗi nguồn được truyền vào đúng một lần và giữ thư mục
    tạm trống."""
    from src.linkedin_jobs.lop_co_so import NguonDuLieu
    class NguonMau(NguonDuLieu):
        def __init__(self, bang):
            self.bang = bang
            self.so_lan = 0

        def doc(self):
            self.so_lan += 1
            return self.bang.copy()

    nguon = {
        "postings": NguonMau(pd.DataFrame({"job_id": [1], "company_id": [10]})),
        "companies": NguonMau(pd.DataFrame({"company_id": [10], "company_size": [3]})),
    }
    muc = {ten: {"duong_dan": ten + ".csv", "cot": obj.bang.columns.tolist()}
           for ten, obj in nguon.items()}
    kq = NapLinkedIn(muc, tmp_path, nguon).ghep_cong_ty()
    assert kq["company_size"].tolist() == [3]
    assert all(obj.so_lan == 1 for obj in nguon.values())
    assert not list(tmp_path.iterdir())


def test_nap_du_lieu_kich_thuoc_khoi_sai():
    """Khi tạo nguồn CSV, từ chối các kích thước khối 0, -1, True và 1.5 với thông báo yêu
    cầu số nguyên dương."""
    from src.linkedin_jobs.nap import NguonCsvTheoKhoi
    for n in [0, -1, True, 1.5]:
        with pytest.raises(DuLieuKhongHopLeError, match="nguyên dương"):
            NguonCsvTheoKhoi(MAU / "postings.csv", ["job_id"], n)



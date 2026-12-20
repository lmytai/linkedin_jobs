"""Điểm vào duy nhất để chạy toàn bộ đồ án hoặc từng bước từ CSV đã lưu."""

import argparse
import json
import logging
import platform
import sys
from pathlib import Path
from time import perf_counter

import pandas as pd

from src.linkedin_jobs.bieu_do import VeBieuDoLinkedIn
from src.linkedin_jobs.cau_hinh import NGUON, CauHinh
from src.linkedin_jobs.lam_sach import LamSachLinkedIn, thong_ke_lam_sach
from src.linkedin_jobs.lop_co_so import DuLieuKhongHopLeError
from src.linkedin_jobs.nap import NapLinkedIn
from src.linkedin_jobs.phan_tich import CAP, LUONG, PhanTichLinkedIn


def _doc_csv(cau_hinh: CauHinh, muc: str, buoc: str) -> pd.DataFrame:
    """Đọc CSV đã sinh ở bước trước và chỉ rõ bước cần chạy nếu tệp chưa có."""
    ten = cau_hinh[muc]["dau_ra"]
    tep = cau_hinh.goc_repo / ten
    if not tep.is_file():
        raise DuLieuKhongHopLeError(f"Thiếu {ten}. Chạy python chay.py --giai-doan {buoc} trước.")
    try:
        return pd.read_csv(tep, low_memory=False)
    except ValueError as loi:
        raise DuLieuKhongHopLeError(f"{ten}: {loi}") from loi


def _ghi_csv(df: pd.DataFrame, tep: Path) -> None:
    """Ghi bảng UTF-8 không kèm chỉ mục, tạo thư mục cha khi cần."""
    tep.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(tep, index=False, encoding="utf-8")


def _xong(ten: str, vao: int, ra: int, loai: int, ly_do: str) -> None:
    """Ghi số dòng và lý do loại vào nhật ký, rồi thông báo hoàn tất trên CLI."""
    logging.info(
        "%s | so_dong_vao=%d | so_dong_ra=%d | so_dong_loai=%d | %s",
        ten, vao, ra, loai, ly_do,
    )
    print(f"[xong] {ten}")


def _chay_nap(cau_hinh: CauHinh) -> pd.DataFrame:
    """Ghép bốn nguồn, lưu CSV trung gian và trả về bảng tin đã ghép."""
    logging.info("Bắt đầu nap")
    tin = NapLinkedIn(cau_hinh["nap"], cau_hinh.goc_repo).doc()
    _ghi_csv(tin, cau_hinh.goc_repo / cau_hinh["nap"]["dau_ra"])
    _xong("nap", len(tin), len(tin), 0, "Ghép trái giữ nguyên số tin gốc.")
    return tin


def _chay_lam_sach(cau_hinh: CauHinh, tin: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Lưu bảng sạch và trả về bảng đó cùng bốn số đếm làm sạch."""
    logging.info("Bắt đầu lam-sach")
    muc = cau_hinh["lam_sach"]
    try:
        sach = LamSachLinkedIn(muc["nam"], muc).xu_ly(tin)
        dem = thong_ke_lam_sach(tin, sach)
    except DuLieuKhongHopLeError as loi:
        raise DuLieuKhongHopLeError(f"{cau_hinh['nap']['dau_ra']}: {loi}") from loi
    _ghi_csv(sach, cau_hinh.goc_repo / muc["dau_ra"])
    _xong("lam-sach", len(tin), len(sach), len(tin) - len(sach), f"thong_ke={dem}")
    return sach, dem


def _phan_tich(cau_hinh: CauHinh, sach: pd.DataFrame) -> dict:
    """Tính các bảng và bổ sung tên CSV sạch vào thông báo lỗi dữ liệu."""
    try:
        return PhanTichLinkedIn(cau_hinh).lap_bang(sach)
    except DuLieuKhongHopLeError as loi:
        raise DuLieuKhongHopLeError(f"{cau_hinh['lam_sach']['dau_ra']}: {loi}") from loi


def _chay_phan_tich(cau_hinh: CauHinh, sach: pd.DataFrame) -> dict:
    """Xuất các bảng CSV và trả lại số liệu để dùng tiếp khi vẽ."""
    logging.info("Bắt đầu phan-tich")
    bang = _phan_tich(cau_hinh, sach)
    cac_bang = {
        "nganh_kinh_nghiem": bang["nganh_kinh_nghiem"],
        "quy_mo": bang["theo_quy_mo"],
        "so_sanh_quy_mo": bang["so_sanh_quy_mo"],
        "top_nganh": bang["top_nganh"],
        "top_entry": bang["top_entry"],
        "luong_quy_mo": bang["luong_quy_mo"],
        "doanh_nghiep": bang["quy_mo"].reset_index(),
        "kinh_nghiem": bang["theo_cap"].rename_axis(CAP).reset_index(),
    }
    for ten, df in cac_bang.items():
        tep = cau_hinh["phan_tich"]["bang"][ten]
        _ghi_csv(df, cau_hinh.goc_repo / tep)
        logging.info("phan-tich | bang=%s | so_dong_bang=%d", tep, len(df))
    hop_le = bang["ket_qua"]["so_tin_co_luong_toan_mau"]
    logging.info(
        "phan-tich | dung_tinh_luong=%d | loai_khoi_trung_vi=%d | thiếu lương, sai tiền "
        "tệ hoặc ngoài ngưỡng, vẫn tính số tin", hop_le, len(sach) - hop_le,
    )
    _xong("phan-tich", len(sach), len(sach), 0, f"Tổng hợp {len(cac_bang)} bảng.")
    return bang


def _chay_bieu_do(cau_hinh: CauHinh, sach: pd.DataFrame, bang: dict | None = None) -> list[Path]:
    """Xuất biểu đồ, dùng lại bảng đã tính nếu chạy toàn bộ."""
    logging.info("Bắt đầu bieu-do")
    if bang is None:
        bang = _phan_tich(cau_hinh, sach)
    ve = VeBieuDoLinkedIn(PhanTichLinkedIn(cau_hinh))
    hinh = ve.ve_tu_bang(bang, cau_hinh.goc_repo / cau_hinh["bieu_do"]["thu_muc_ra"])
    _xong("bieu-do", len(sach), len(sach), 0, f"Dùng bảng tổng hợp để vẽ {len(hinh)} hình.")
    return hinh


def _so_lieu(bang: dict) -> dict[str, object]:
    """Tập hợp số liệu cho JSON và làm tròn trung vị theo cấp đến cent."""
    ket_qua = bang["ket_qua"].copy()
    for cap, dong in bang["theo_cap"].iterrows():
        nhan = cap.lower().replace(" ", "_").replace("-", "_")
        ket_qua[f"so_tin_{nhan}"] = int(dong.so_tin)
        ket_qua[f"so_tin_co_luong_{nhan}"] = int(dong.so_tin_co_luong)
        if pd.notna(dong[LUONG]):
            ket_qua[f"luong_{nhan}_usd_nam"] = round(float(dong[LUONG]), 2)
    for ma, dong in bang["quy_mo"].iterrows():
        for cot in ("so_tin", "so_cong_ty"):
            ket_qua[f"{cot}_ma_{ma:g}"] = int(dong[cot])
        for cot in ("ty_trong_tin", "ty_trong_cong_ty"):
            ket_qua[f"{cot}_ma_{ma:g}"] = float(dong[cot])
    if not bang["top_nganh"].empty:
        ket_qua["do_phu_nganh_nhieu_tin_nhat"] = float(bang["top_nganh"].iloc[0].do_phu)
    return ket_qua


def _chay_tat_ca(cau_hinh: CauHinh) -> None:
    """Chạy bốn giai đoạn, dùng lại kết quả trong bộ nhớ và ghi JSON cuối cùng."""
    bat_dau = perf_counter()
    tin = _chay_nap(cau_hinh)
    sach, dem = _chay_lam_sach(cau_hinh, tin)
    bang = _chay_phan_tich(cau_hinh, sach)
    cac_hinh = _chay_bieu_do(cau_hinh, sach, bang)
    du_an = cau_hinh["du_an"]
    tom_tat = {
        "nhom": du_an["nhom"],
        "thanh_vien": du_an["thanh_vien"],
        "cau_hoi": du_an["cau_hoi"],
        "nguon_du_lieu": [
            {"ten": ten, "loai": "csv", "duong_dan": cau_hinh["nap"][ten]["duong_dan"]}
            for ten in NGUON
        ],
        "so_dong_tho": len(tin),
        "so_dong_sach": len(sach),
        "thong_ke_lam_sach": dem,
        "ket_qua": _so_lieu(bang),
        "hinh": [hinh.relative_to(cau_hinh.goc_repo).as_posix() for hinh in cac_hinh],
        "bang": list(cau_hinh["phan_tich"]["bang"].values()),
        "seed": du_an["seed"],
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(perf_counter() - bat_dau, 3),
    }
    tep = cau_hinh.goc_repo / cau_hinh["tom_tat"]
    tep.parent.mkdir(parents=True, exist_ok=True)
    noi_dung = json.dumps(tom_tat, ensure_ascii=False, indent=2, allow_nan=False)
    tep.write_text(noi_dung + "\n", encoding="utf-8")
    logging.info("Hoàn thành trong %.3f giây", tom_tat["thoi_gian_chay_giay"])


def main() -> int:
    """Điều phối các giai đoạn và chuyển lỗi thành thông báo dòng lệnh.

    Tham số:
        Nhận --giai-doan và --cau-hinh qua argparse.
    Trả về:
        Mã 0 nếu thành công, 1 khi xử lý thất bại.
    Ngoại lệ:
        argparse thoát mã 2 nếu tham số không hợp lệ.
    """
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--giai-doan", required=True, choices=["nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"]
    )
    parser.add_argument("--cau-hinh", type=Path, default=Path("cau_hinh.yaml"))
    args = parser.parse_args()
    try:
        cau_hinh = CauHinh.tu_yaml(args.cau_hinh)
        nhat_ky = cau_hinh.goc_repo / cau_hinh["nhat_ky"]
        nhat_ky.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=nhat_ky, filemode="w", encoding="utf-8", level=logging.INFO,
            format="%(asctime)s %(levelname)s %(message)s",
        )
        logging.info("cau_hinh=%r", cau_hinh)
        if args.giai_doan == "tat-ca":
            _chay_tat_ca(cau_hinh)
        elif args.giai_doan == "nap":
            _chay_nap(cau_hinh)
        elif args.giai_doan == "lam-sach":
            _chay_lam_sach(cau_hinh, _doc_csv(cau_hinh, "nap", "nap"))
        else:
            sach = _doc_csv(cau_hinh, "lam_sach", "lam-sach")
            if args.giai_doan == "phan-tich":
                _chay_phan_tich(cau_hinh, sach)
            else:
                _chay_bieu_do(cau_hinh, sach)
    except Exception as loi:
        # Chỉ chặn ở ranh giới CLI. Khi gọi API, lỗi vẫn đến trực tiếp bên gọi.
        if logging.getLogger().handlers:
            logging.exception("Lỗi tại %s", args.giai_doan)
        print(f"[loi] {args.giai_doan} | {loi}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

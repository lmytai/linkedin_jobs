import argparse
import logging
from pathlib import Path

from src.linkedin_jobs.nap import LoiNapDuLieu, NapLinkedIn

logger = logging.getLogger(__name__)


def chay_giai_doan_nap(duong_dan_cau_hinh: Path) -> None:
    """Nạp bốn nguồn LinkedIn và xuất hai bảng trung gian."""
    bo_nap = NapLinkedIn(duong_dan_cau_hinh)
    tep_tin = bo_nap.lay_duong_dan("dau_ra")
    tep_tin_nganh = bo_nap.lay_duong_dan("dau_ra_tin_nganh")

    bang_tin, bang_tin_nganh = bo_nap.nap_hai_bang()

    tep_tin.parent.mkdir(parents=True, exist_ok=True)
    tep_tin_nganh.parent.mkdir(parents=True, exist_ok=True)

    bang_tin.to_csv(tep_tin, index=False, encoding="utf-8")
    bang_tin_nganh.to_csv(tep_tin_nganh, index=False, encoding="utf-8")

    logger.info(
        "Bảng tin: %s dòng, %s job_id duy nhất → %s",
        f"{len(bang_tin):,}",
        f"{bang_tin['job_id'].nunique():,}",
        tep_tin,
    )
    logger.info(
        "Bảng tin–ngành: %s cặp, %s cặp thiếu tên ngành → %s",
        f"{len(bang_tin_nganh):,}",
        f"{bang_tin_nganh['industry_name'].isna().sum():,}",
        tep_tin_nganh,
    )


def main() -> int:
    """Đọc tham số dòng lệnh và chạy giai đoạn đã chọn."""
    parser = argparse.ArgumentParser(description="Đồ án phân tích tin tuyển dụng LinkedIn")
    parser.add_argument("--giai-doan", choices=["nap"], required=True)
    parser.add_argument("--cau-hinh", type=Path, default=Path("cau_hinh.yaml"))
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")

    try:
        chay_giai_doan_nap(args.cau_hinh)
    except (LoiNapDuLieu, OSError, UnicodeError) as loi:
        logger.error("Giai đoạn nạp thất bại: %s", loi)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
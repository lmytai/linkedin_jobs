"""Vẽ bảy biểu đồ từ các bảng phân tích và xuất PNG theo cấu hình."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import colormaps
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuKhongHopLeError
from .phan_tich import CAP, LUONG, NGANH, PhanTichLinkedIn


XANH = "#215F96"
LUC = "#00796C"
CAM = "#BD542A"
MAU_CAP = {
    "Internship": "#65BEAD",
    "Entry level": XANH,
    "Associate": LUC,
    "Mid-Senior level": CAM,
    "Director": "#704C92",
    "Executive": "#9C4169",
    "Not specified": "#DBE2E9",
}


class BieuDo(ABC):
    """Giao diện chung cho các hình thống kê.

    Tham số:
        Không có.
    Trả về:
        Lớp nền để bộ điều phối gọi cùng phương thức ve.
    Ngoại lệ:
        TypeError khi khởi tạo lớp trừu tượng.
    """

    @abstractmethod
    def ve(self, bang: dict) -> Figure:
        """Tạo hình từ bảng tổng hợp.

        Tham số:
            bang: số liệu và tham số đã tính.
        Trả về:
            Figure để bộ điều phối lưu.
        Ngoại lệ:
            KeyError khi thiếu bảng đầu vào.
        """


def _so(gia_tri: float) -> str:
    """Định dạng số nguyên hiển thị, dùng dấu chấm để tách hàng nghìn."""
    return f"{gia_tri:,.0f}".replace(",", ".")


def _ty_le(gia_tri: float) -> str:
    """Đổi tỷ lệ từ 0 đến 1 thành phần trăm với một chữ số thập phân."""
    return f"{gia_tri:.1%}".replace(".", ",")


def _tao_hinh(
    tieu_de: str, ghi_chu: str, so_cot: int = 1, cao: float = 6
) -> tuple[Figure, np.ndarray]:
    """Tạo hình cùng các trục có chung bố cục, tiêu đề và chú thích."""
    hinh = Figure(figsize=(12, cao), layout="constrained")
    hinh.get_layout_engine().set(w_pad=0.12, h_pad=0.12)
    hinh.suptitle(tieu_de, fontsize=17, weight="bold", color="#15334B")
    hinh.supxlabel(ghi_chu, fontsize=10, color="#40576B")
    cac_truc = hinh.subplots(1, so_cot, squeeze=False)[0]
    for truc in cac_truc:
        truc.spines[:].set_visible(False)
        truc.set_axisbelow(True)
        truc.tick_params(labelsize=11, colors="#263F55", length=0, pad=6)
    return hinh, cac_truc


def _thieu_du_lieu(truc: Axes) -> None:
    """Ẩn trục và hiển thị thông báo khi nhóm không đủ dữ liệu để vẽ."""
    truc.set_axis_off()
    truc.text(0.5, 0.5, "Chưa đủ dữ liệu để so sánh", transform=truc.transAxes, ha="center")


def _ban_do_nhiet(
    gia_tri: pd.DataFrame,
    so_mau: pd.DataFrame,
    tieu_de: str,
    ghi_chu: str,
    dinh_dang: Callable[[float], str],
) -> Figure:
    """Vẽ bảng nhiệt và ghi số mẫu dưới giá trị của từng ô đủ dữ liệu."""
    hinh, (truc,) = _tao_hinh(tieu_de, ghi_chu, cao=max(6, len(gia_tri) * 0.58 + 1.6))
    if gia_tri.empty or gia_tri.isna().all().all():
        _thieu_du_lieu(truc)
        return hinh

    # Hai bảng có thể khác thứ tự dòng sau khi sắp xếp.
    so_mau = so_mau.reindex_like(gia_tri)
    so_dong, so_cot = gia_tri.shape
    bang_mau = colormaps["Blues"].with_extremes(bad="#E6EBF0")
    anh = truc.imshow(gia_tri, aspect="auto", vmin=0, cmap=bang_mau)
    truc.set_xlabel("Cấp kinh nghiệm · Màu càng đậm, giá trị càng cao", labelpad=10)
    truc.set_xticks(range(so_cot), gia_tri.columns)
    truc.set_yticks(range(so_dong), gia_tri.index)
    truc.xaxis.tick_top()
    truc.set_xticks(np.arange(so_cot + 1) - 0.5, minor=True)
    truc.set_yticks(np.arange(so_dong + 1) - 0.5, minor=True)
    truc.tick_params(which="minor", length=0)
    truc.grid(which="minor", color="white", linewidth=2)

    for (dong, cot), so in np.ndenumerate(gia_tri.to_numpy(float)):
        if np.isnan(so):
            continue
        mau_chu = "white" if anh.norm(so) >= 0.65 else "#0E283F"
        truc.text(
            cot, dong - 0.14, dinh_dang(so),
            ha="center", va="center", color=mau_chu, fontsize=11, weight="bold",
        )
        truc.text(
            cot, dong + 0.2, f"n = {_so(so_mau.iloc[dong, cot])}",
            ha="center", va="center", color=mau_chu, fontsize=9,
        )
    return hinh


class BieuDoNganh(BieuDo):
    """So sánh số tin và tỷ lệ công bố lương theo ngành.

    Tham số:
        Không có.
    Trả về:
        Bộ vẽ dùng trong VeBieuDoLinkedIn.
    Ngoại lệ:
        Không có khi khởi tạo.
    """

    def ve(self, bang: dict) -> Figure:
        """Vẽ số tin và tỷ lệ công bố lương của các ngành dẫn đầu.

        Tham số:
            bang: top_nganh để so sánh ngành và theo_cap để tính tỷ lệ của toàn mẫu.
        Trả về:
            Figure để hiển thị hoặc lưu thành ảnh.
        Ngoại lệ:
            KeyError nếu thiếu mục đã nêu.
        """
        top = bang["top_nganh"]
        theo_cap = bang["theo_cap"]
        tong_tin = theo_cap["so_tin"].sum()
        # Một tin có thể thuộc nhiều ngành nên tính tỷ lệ chung theo cấp.
        do_phu = theo_cap["so_tin_co_thong_tin_luong"].sum() / tong_tin if tong_tin else 0
        tieu_de = "Số tin và tỷ lệ công bố lương theo ngành"
        if not top.empty:
            dau = top.iloc[0]
            tieu_de = f"{dau[NGANH]} dẫn đầu với {_so(dau['so_tin'])} tin"

        hinh, (truc_tin, truc_luong) = _tao_hinh(
            tieu_de,
            f"Nét đứt là tỷ lệ tin ghi lương toàn mẫu ({_ty_le(do_phu)}). "
            "Một tin có thể thuộc nhiều ngành.",
            so_cot=2, cao=max(5, len(top) * 0.46 + 1.5),
        )
        if top.empty:
            _thieu_du_lieu(truc_tin)
            _thieu_du_lieu(truc_luong)
            return hinh

        for truc, cot, ten, mau, dinh_dang in [
            (truc_tin, "so_tin", "Số tin tuyển dụng", XANH, _so),
            (truc_luong, "do_phu", "Tỷ lệ tin ghi lương", LUC, _ty_le),
        ]:
            thanh = truc.barh(top[NGANH], top[cot], height=0.6, color=mau)
            nen_nhan = {"facecolor": "white", "edgecolor": "none", "alpha": 0.94, "pad": 1.5}
            truc.bar_label(
                thanh, labels=top[cot].map(dinh_dang), padding=5, fontsize=10, bbox=nen_nhan,
            )
            truc.invert_yaxis()
            truc.set_title(ten, loc="left", color=mau, weight="bold")
            truc.set_xlim(0, max(0.01, top[cot].max()) * 1.26)
            truc.set_xticks([])

        truc_luong.tick_params(labelleft=False)
        truc_tin.set_xlabel("Số tin")
        truc_luong.set_xlabel("Tỷ lệ tin ghi lương (%)")
        truc_luong.set_xlim(0, max(truc_luong.get_xlim()[1], do_phu * 1.05))
        truc_luong.axvline(do_phu, ls="--", color="#657A90", lw=1.2, zorder=0)
        return hinh


class BieuDoTuongQuan(BieuDo):
    """Biểu diễn số tin và trung vị lương bằng biểu đồ phân tán.

    Tham số:
        Không có.
    Trả về:
        Bộ vẽ dùng trong VeBieuDoLinkedIn.
    Ngoại lệ:
        Không có khi khởi tạo.
    """

    def ve(self, bang: dict) -> Figure:
        """Vẽ số tin và lương trung vị của từng ngành đủ mẫu.

        Tham số:
            bang: nganh_du_mau chứa các điểm và nguong là cỡ mẫu tối thiểu.
        Trả về:
            Figure để hiển thị hoặc lưu thành ảnh.
        Ngoại lệ:
            KeyError nếu thiếu mục đã nêu.
        """
        nganh = bang["nganh_du_mau"]
        tieu_de = "Số tin và lương trung vị theo ngành"

        hinh, (truc,) = _tao_hinh(
            tieu_de,
            f"{len(nganh)} ngành có ít nhất {bang['nguong']} tin có lương hợp lệ. "
            "Nét đứt chỉ trung vị. Màu lục chỉ nhóm từ trung vị lương trở lên.",
        )
        if nganh.empty:
            _thieu_du_lieu(truc)
            return hinh

        trung_vi_tin = nganh["so_tin"].median()
        trung_vi_luong = nganh[LUONG].median()
        truc.axvline(trung_vi_tin, ls="--", color="#8399AB", lw=1)
        truc.axhline(trung_vi_luong, ls="--", color="#8399AB", lw=1)
        mau = np.where(nganh[LUONG] >= trung_vi_luong, LUC, XANH)
        truc.scatter(nganh["so_tin"], nganh[LUONG], s=62, color=mau, edgecolor="white")
        truc.set_xscale("log")
        truc.xaxis.set_major_formatter(lambda so, _: _so(so))
        truc.yaxis.set_major_formatter(lambda so, _: _so(so))
        truc.set_xlabel("Số tin mỗi ngành (thang log, không có mốc 0)")
        truc.set_ylabel("Lương trung vị (USD/năm)")
        truc.set_ylim(0, nganh[LUONG].max() * 1.14)
        truc.grid(axis="y", alpha=0.16)
        truc.minorticks_off()

        for _, dong in nganh.nlargest(3, "so_tin").iterrows():
            truc.annotate(
                dong[NGANH], (dong["so_tin"], dong[LUONG]),
                xytext=(8, 0), textcoords="offset points", va="center", fontsize=10,
            )
        return hinh


class BieuDoCoCau(BieuDo):
    """Biểu diễn cơ cấu kinh nghiệm theo ngành.

    Tham số:
        Không có.
    Trả về:
        Bộ vẽ dùng trong VeBieuDoLinkedIn.
    Ngoại lệ:
        Không có khi khởi tạo.
    """

    def ve(self, bang: dict) -> Figure:
        """So sánh tỷ trọng các cấp kinh nghiệm giữa từng ngành và toàn mẫu.

        Tham số:
            bang: co_cau chứa tỷ trọng theo cấp và tham_so xác định cấp dùng để xếp ngành.
        Trả về:
            Figure để hiển thị hoặc lưu thành ảnh.
        Ngoại lệ:
            KeyError nếu thiếu mục đã nêu.
        """
        co_cau = bang["co_cau"]
        cap_dau = bang["tham_so"]["cap_dau_vao"]
        nganh = co_cau.drop("Toàn mẫu").sort_values(cap_dau, ascending=False)
        ty_trong = pd.concat([co_cau.loc[["Toàn mẫu"]], nganh])
        hinh, (truc,) = _tao_hinh(
            "Tỷ trọng tin theo cấp kinh nghiệm",
            f"Ngành xếp theo tỷ trọng {cap_dau}. Hàng toàn mẫu đếm mỗi tin một lần.",
            cao=max(6, len(ty_trong) * 0.43 + 2),
        )
        ben_trai = np.zeros(len(ty_trong))
        for cap in ty_trong:
            ty_le = ty_trong[cap].fillna(0)
            thanh = truc.barh(
                ty_trong.index, ty_le, left=ben_trai, label=cap,
                color=MAU_CAP.get(cap, "#DBE2E9"), height=0.72,
            )
            truc.bar_label(
                thanh, labels=[f"{so:.0%}" if so >= 0.07 else "" for so in ty_le],
                label_type="center", fontsize=10,
                color="#12334B" if cap in ("Internship", "Not specified") else "white",
            )
            ben_trai += ty_le.to_numpy()

        truc.invert_yaxis()
        truc.set_xlim(0, 1)
        truc.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        truc.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.09), frameon=False)
        return hinh


class BieuDoPhanBo(BieuDo):
    """Biểu diễn phân bố lương theo kinh nghiệm.

    Tham số:
        Không có.
    Trả về:
        Bộ vẽ dùng trong VeBieuDoLinkedIn.
    Ngoại lệ:
        Không có khi khởi tạo.
    """

    def ve(self, bang: dict) -> Figure:
        """Vẽ biểu đồ hộp và đánh dấu trung vị của mỗi cấp kinh nghiệm.

        Tham số:
            bang: luong_theo_cap chứa lương năm hợp lệ theo tin ở các cấp đủ mẫu.
        Trả về:
            Figure để hiển thị hoặc lưu thành ảnh.
        Ngoại lệ:
            KeyError nếu thiếu mục đã nêu.
        """
        hinh, (truc,) = _tao_hinh(
            "Phân bố lương theo cấp kinh nghiệm",
            "Hộp chứa 50% mức lương ở giữa. Vạch đậm là trung vị. "
            "n là số tin có lương hợp lệ. Hình ẩn các điểm ngoài râu.",
        )
        tin = bang["luong_theo_cap"]
        theo_cap = tin.groupby(CAP, observed=True)["normalized_salary"]
        cap_bac = bang.get("cap_bac") or CauHinh.tu_yaml()["lam_sach"]["cap_bac"]
        cac_cap = [cap for cap in cap_bac if cap in theo_cap.groups]
        if not cac_cap:
            _thieu_du_lieu(truc)
            return hinh

        luong = [theo_cap.get_group(cap) for cap in cac_cap]
        hop = truc.boxplot(
            luong, orientation="horizontal", patch_artist=True, showfliers=False, widths=0.58,
            medianprops={"color": "#102E46", "linewidth": 2.5},
            whiskerprops={"color": "#71879B"}, capprops={"color": "#71879B"},
        )
        nhan = []
        for vi_tri, cap in enumerate(cac_cap):
            nhom = luong[vi_tri]
            nhan.append(f"{cap}\nn = {_so(len(nhom))}")
            hop["boxes"][vi_tri].set(facecolor=MAU_CAP.get(cap, XANH), alpha=0.65, edgecolor="none")
            truc.text(
                1, vi_tri + 1, _so(nhom.median()), transform=truc.get_yaxis_transform(),
                ha="right", va="center", fontsize=12, weight="bold", color="#183954",
            )

        truc.set_yticks(range(1, len(nhan) + 1), nhan)
        truc.invert_yaxis()
        truc.set_xlim(0, truc.get_xlim()[1] * 1.14)
        truc.set_title("Trung vị (USD)", loc="right", fontsize=11, color="#183954")
        truc.xaxis.set_major_formatter(lambda so, _: _so(so))
        truc.set_xlabel("Lương năm (USD)")
        truc.grid(axis="x", alpha=0.18)
        return hinh


class BieuDoLuongNganh(BieuDo):
    """Vẽ bảng nhiệt lương theo ngành và cấp.

    Tham số:
        Không có.
    Trả về:
        Bộ vẽ dùng trong VeBieuDoLinkedIn.
    Ngoại lệ:
        Không có khi khởi tạo.
    """

    def ve(self, bang: dict) -> Figure:
        """Vẽ bảng nhiệt lương trung vị theo ngành và cấp.

        Tham số:
            bang: luong_nganh_cap, so_mau_nganh_cap, nguong và tham_so.
        Trả về:
            Figure để hiển thị hoặc lưu thành ảnh.
        Ngoại lệ:
            KeyError nếu thiếu mục đã nêu.
        """
        return _ban_do_nhiet(
            bang["luong_nganh_cap"],
            bang["so_mau_nganh_cap"],
            "Lương trung vị theo ngành và cấp kinh nghiệm (USD/năm)",
            f"n là số tin có lương hợp lệ. Ô xám có dưới {bang['nguong']} tin. "
            f"{bang['tham_so']['nhan_quan_ly']} gồm "
            f"{' và '.join(bang['tham_so']['cap_quan_ly'])}.",
            _so,
        )


class BieuDoDoPhu(BieuDo):
    """Vẽ tỷ lệ công bố lương theo quy mô và cấp.

    Tham số:
        Không có.
    Trả về:
        Bộ vẽ dùng trong VeBieuDoLinkedIn.
    Ngoại lệ:
        Không có khi khởi tạo.
    """

    def ve(self, bang: dict) -> Figure:
        """Vẽ bảng nhiệt tỷ lệ tin ghi lương theo quy mô và cấp.

        Tham số:
            bang: do_phu_quy_mo_cap, so_mau_do_phu, nguong và tham_so.
        Trả về:
            Figure để hiển thị hoặc lưu thành ảnh.
        Ngoại lệ:
            KeyError nếu thiếu mục đã nêu.
        """
        return _ban_do_nhiet(
            bang["do_phu_quy_mo_cap"].rename(index=lambda ma: f"Mã {ma:g}"),
            bang["so_mau_do_phu"].rename(index=lambda ma: f"Mã {ma:g}"),
            "Tỷ lệ tin ghi lương theo quy mô và cấp kinh nghiệm",
            f"n là tổng số tin trong ô. Ô xám có dưới {bang['nguong']} tin. "
            f"{bang['tham_so']['nhan_quan_ly']} gồm "
            f"{' và '.join(bang['tham_so']['cap_quan_ly'])}.",
            _ty_le,
        )


class BieuDoQuyMo(BieuDo):
    """So sánh tỷ trọng tin, doanh nghiệp và trung vị lương.

    Tham số:
        Không có.
    Trả về:
        Bộ vẽ dùng trong VeBieuDoLinkedIn.
    Ngoại lệ:
        Không có khi khởi tạo.
    """

    def ve(self, bang: dict) -> Figure:
        """Vẽ tỷ trọng tin, tỷ trọng công ty và trung vị theo mã quy mô.

        Tham số:
            bang: quy_mo chứa số đếm và luong_quy_mo chứa trung vị ở nhóm đủ mẫu.
        Trả về:
            Figure để hiển thị hoặc lưu thành ảnh.
        Ngoại lệ:
            KeyError nếu thiếu mục đã nêu.
        """
        hinh, (truc_tin, truc_luong) = _tao_hinh(
            "Tỷ trọng tuyển dụng và lương theo quy mô doanh nghiệp",
            "Chỉ xét công ty biết quy mô. Mỗi điểm lương là trung vị của nhóm đủ mẫu.",
            so_cot=2,
        )
        quy_mo = bang["quy_mo"]
        if quy_mo.empty:
            _thieu_du_lieu(truc_tin)
            _thieu_du_lieu(truc_luong)
            return hinh

        ma = quy_mo.index.to_numpy(float)
        for cot, ten, mau, lech in [
            ("ty_trong_tin", "Tin", XANH, -0.23),
            ("ty_trong_cong_ty", "Công ty", LUC, 0.23),
        ]:
            thanh = truc_tin.bar(ma + lech, quy_mo[cot], 0.37, label=ten, color=mau)
            nhan = [f"{so:.0%}" for so in quy_mo[cot]]
            truc_tin.bar_label(thanh, labels=nhan, padding=4, fontsize=8.5)

        truc_tin.set_title("Tỷ trọng tin và công ty")
        truc_tin.set_ylabel("Tỷ trọng (%)")
        truc_tin.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        truc_tin.margins(y=0.22)
        truc_tin.legend(frameon=False, ncol=2, loc="upper left")

        luong = bang["luong_quy_mo"]
        if luong.empty:
            _thieu_du_lieu(truc_luong)
        else:
            tham_so = bang.get("tham_so") or CauHinh.tu_yaml()["phan_tich"]
            for cap in tham_so["cap_so_sanh"]:
                if not luong[CAP].eq(cap).any():
                    continue
                nhom = luong.loc[luong[CAP] == cap]
                # Mã nào chưa đủ mẫu thì để trống trên đường lương.
                nhom = nhom.set_index("company_size").reindex(ma)
                truc_luong.plot(ma, nhom[LUONG], "o-", label=cap, color=MAU_CAP.get(cap, XANH))

            truc_luong.set_title("Lương theo cấp kinh nghiệm")
            truc_luong.set_ylabel("Lương trung vị (USD/năm)")
            dinh = luong[LUONG].max()
            truc_luong.set_ylim(0, dinh * 1.26)
            truc_luong.yaxis.set_major_formatter(lambda so, _: _so(so))
            truc_luong.legend(frameon=False, ncol=3, loc="upper center", fontsize=9)

        for truc in (truc_tin, truc_luong):
            truc.set_xticks(ma)
            truc.set_xlabel("Mã quy mô")
            truc.grid(axis="y", alpha=0.16)
        return hinh


class VeBieuDoLinkedIn:
    """Vẽ biểu đồ từ các bảng tổng hợp tin tuyển dụng.

    Tham số:
        phan_tich: bộ phân tích cung cấp cấu hình và số liệu.
    Trả về:
        Bộ vẽ tái sử dụng các bảng của lần chạy.
    Ngoại lệ:
        Không có khi khởi tạo.
    """

    def __init__(self, phan_tich: PhanTichLinkedIn) -> None:
        """Nhận bộ phân tích dùng để tạo dữ liệu cho các hình.

        Tham số:
            phan_tich: bộ tổng hợp tin tuyển dụng.
        Trả về:
            Không có.
        Ngoại lệ:
            Không có khi khởi tạo.
        """
        self.phan_tich = phan_tich

    def ve(self, df: pd.DataFrame, thu_muc_ra: Path) -> list[Path]:
        """Tạo bộ hình theo cấu hình từ bảng sạch.

        Tham số:
            df: bảng sạch.
            thu_muc_ra: nơi lưu ảnh.
        Trả về:
            Danh sách đường dẫn ảnh.
        Ngoại lệ:
            DuLieuKhongHopLeError khi sai dữ liệu, OSError khi không ghi được ảnh.
        """
        bang = self.phan_tich.lap_bang(df)
        return self.ve_tu_bang(bang, thu_muc_ra)

    def ve_tu_bang(self, bang: dict, thu_muc_ra: Path) -> list[Path]:
        """Vẽ các hình bằng bảng đã tính trong giai đoạn phân tích.

        Tham số:
            bang: kết quả từ PhanTichLinkedIn.lap_bang.
            thu_muc_ra: thư mục chứa hình.
        Trả về:
            Danh sách đường dẫn ảnh PNG.
        Ngoại lệ:
            DuLieuKhongHopLeError khi sai đường dẫn, OSError khi không ghi được ảnh.
        """
        cac_hinh = {
            "nganh": BieuDoNganh(),
            "tuong_quan": BieuDoTuongQuan(),
            "co_cau": BieuDoCoCau(),
            "phan_bo": BieuDoPhanBo(),
            "luong_nganh_cap": BieuDoLuongNganh(),
            "quy_mo": BieuDoQuyMo(),
            "do_phu": BieuDoDoPhu(),
        }
        return [self._luu(bo_ve.ve(bang), thu_muc_ra, ten) for ten, bo_ve in cac_hinh.items()]

    def _luu(self, hinh: Figure, thu_muc: Path, ten: str) -> Path:
        """Kiểm tra vị trí đầu ra, lưu PNG theo cấu hình rồi giải phóng nội dung hình."""
        cau_hinh = self.phan_tich.cau_hinh
        ve = cau_hinh["bieu_do"]
        tep = thu_muc / ve["ten_hinh"][ten]
        raw = cau_hinh.goc_repo / cau_hinh["nap"]["thu_muc_raw"]
        if tep.resolve().parent != thu_muc.resolve() or tep.resolve().is_relative_to(raw.resolve()):
            raise DuLieuKhongHopLeError("Không ghi ảnh vào dữ liệu gốc hoặc ngoài thư mục ra.")
        thu_muc.mkdir(parents=True, exist_ok=True)
        hinh.savefig(tep, dpi=ve["dpi"], bbox_inches="tight", pad_inches=0.25)
        hinh.clear()
        return tep


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Vẽ các biểu đồ từ bảng sạch.

    Tham số:
        df: bảng tin sau làm sạch.
        thu_muc_ra: đường dẫn lưu hình.
    Trả về:
        Danh sách đường dẫn theo thứ tự hình.
    Ngoại lệ:
        DuLieuKhongHopLeError nếu cấu hình, dữ liệu hoặc thư mục đầu ra không hợp lệ.
        OSError nếu không đọc được cấu hình hoặc không ghi được hình.
    """
    return VeBieuDoLinkedIn(PhanTichLinkedIn()).ve(df, Path(thu_muc_ra))

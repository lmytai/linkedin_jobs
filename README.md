# Tin tuyển dụng và lương theo ngành, kinh nghiệm và quy mô doanh nghiệp trên LinkedIn

**MTH10605 · Lớp 24TTH · Nhóm 13**  
Lê Mỹ Tài · Châu Hữu Lợi · Nguyễn Hoàng Phúc · Đỗ Thành Kiên

[Đọc trang tổng quan đồ án](tai_lieu/TONG_QUAN.md)

## Cau hoi phan tich

Trong mẫu LinkedIn, số tin tuyển dụng và lương năm trung vị khác nhau bao nhiêu theo ngành, cấp kinh nghiệm và quy mô doanh nghiệp?

## Nguon du lieu

[LinkedIn Job Postings (2023–2024)](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings/versions/13), Arsh Koneru và cộng sự, Kaggle, phiên bản 13, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Dữ liệu phân tích đã qua ghép bảng, lọc và hiệu chỉnh lương. Các bảng dữ liệu phái sinh giữ giấy phép CC BY-SA 4.0.

| Bảng | Dòng × cột gốc | Vai trò |
|---|---:|---|
| postings | 123.849 × 31 | Một tin trên mỗi job_id, ngày, cấp kinh nghiệm và lương |
| job_industries | 164.808 × 2 | Liên kết job_id và industry_id |
| industries | 422 × 2 | Tra tên ngành theo industry_id |
| companies | 24.473 × 10 | Tra company_size theo company_id |

Bỏ bảng công ty sẽ mất chiều quy mô. Thiếu bảng liên kết hoặc danh mục sẽ không so sánh được theo tên ngành. Phép ghép trái theo `company_id` và phép gom nhãn theo `job_id` giữ nguyên 123.849 tin. Trong 164.808 liên kết, 5.845 dòng không có tin tương ứng. Có 100 liên kết khớp mã nhưng thiếu tên và 1.436 tin không có liên kết. Mỗi tin góp tối đa một lần vào từng tên ngành. Không cộng số tin giữa các ngành.

## Cach chay

Tải [bản 13](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings/versions/13) và giải nén vào `data/raw/`. Tổng dung lượng bốn tệp vượt 200 MB nên bản nộp kèm `data/raw/CACH_LAY_DU_LIEU.md`. Khi lấy mã từ Git, đối chiếu theo bảng dưới đây.

| Tệp | Byte | SHA-256 |
|---|---:|---|
| data/raw/postings.csv | 516843769 | de33f27c8d1b226014e0cede003404e9b0acb66db718671fda9b3e3538eca6ea |
| data/raw/jobs/job_industries.csv | 2506014 | 5ed3e44b863fcdeb7defa10f069e269e60c3a171b4f4940a7cd6ddbc3b2e482d |
| data/raw/mappings/industries.csv | 12734 | 4efdb86cc87a2bb380eb6c3eed95879b287ffc22863a9c1be633a49c0552ecd4 |
| data/raw/companies/companies.csv | 23196843 | 553c38fee9323f0b70184ab3345661160025dad8bfc25f2493959ada48ccabb8 |

Chạy trong PowerShell từ thư mục chứa `chay.py` với Python 3.14.7.

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe -m pip check
./.venv/Scripts/pytest.exe -q
./.venv/Scripts/python.exe chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Kiểm thử dùng mẫu nhỏ, chạy được trước khi tải dữ liệu thật. Sau khi cài thư viện, chương trình và kiểm thử đều chạy ngoại tuyến. Với môi trường đã kích hoạt, dùng `pytest -q` và `python chay.py --giai-doan tat-ca`.

- Để chạy riêng, thay `tat-ca` bằng `nap`, `lam-sach`, `phan-tich` hoặc `bieu-do`. Hai bước cuối đều đọc CSV sạch. Chạy `tat-ca` để đồng bộ bảng, hình và JSON.
- Đường dẫn trong YAML tính từ thư mục chứa `chay.py`. Chương trình tạo thư mục đầu ra nếu thiếu. Mỗi bước hoàn tất in một dòng `[xong]`. Lỗi trả mã khác 0.
- Để thử ngưỡng mới, thay `phan_tich.nguong_co_luong` trong bản sao YAML và truyền tên bản sao qua `--cau-hinh`. Giữ 30 khi đối chiếu báo cáo.
- Báo cáo dùng tin đăng năm 2024 theo UTC. Để khảo sát năm khác, đổi `lam_sach.nam` trong bản sao YAML và chạy lại `tat-ca` với `--cau-hinh`. Nếu không có tin đúng năm, chương trình dừng và báo năm đã chọn.
- Trước khi nộp, thay bốn mã `00000000` bằng MSSV thật trong `du_an`, đối chiếu `PHAN_CONG.md` với `git shortlog -sn HEAD` và cập nhật bìa tài liệu. Sau đó chạy lại toàn bộ.

## Cau truc thu muc

- `chay.py` điều phối các bước theo `cau_hinh.yaml`.
- `src/linkedin_jobs/` chứa sáu hàm công khai và các lớp dưới đây.
- `data/raw/` chứa CSV gốc, `external/` dành cho nguồn bổ sung, `interim/` chứa bảng ghép, `processed/` chứa bảng sạch.
- `tests/` chứa dữ liệu mẫu và các phép kiểm thử nạp, khảo sát, làm sạch, phân tích và vẽ biểu đồ. Các tệp mẫu nhỏ nằm trong `tests/du_lieu_mau/`.
- [Notebook khảo sát](notebooks/1.0-khao-sat-ban-dau.ipynb) xem ba dòng đầu của mỗi bảng, kiểm tra khóa ghép, phân bố danh mục và khuyết tật theo cột. Notebook dùng các nhóm nghi đăng lại và dòng lương đã đối chiếu mô tả để minh họa cách xử lý. Chạy notebook để so sánh trước, sau trên cùng mã tin và xuất `notebooks/chat_luong_du_lieu.csv` theo `khao_sat.bao_cao` trong YAML. CSV ghi số dòng, mẫu số, tỷ lệ và cách đếm.
- `ket_qua/` chứa nhật ký, JSON, tám bảng CSV và bảy hình PNG do chương trình liệt kê trong JSON.
- `tai_lieu/` chứa báo cáo, trình chiếu và [từ điển](tai_lieu/tu_dien_du_lieu.md).

## Danh sach lop

| Lớp | Tệp | Trách nhiệm |
|---|---|---|
| CauHinh | cau_hinh.py | Đọc cấu hình và kiểm tra tham số, đường dẫn. |
| NguonDuLieu | lop_co_so.py | Quy định giao diện doc cho các nguồn. |
| DuLieuKhongHopLeError | lop_co_so.py | Báo dữ liệu hoặc cấu hình không hợp lệ. |
| NguonCsv | nap.py | Đọc toàn bộ các cột đã chọn của CSV nhỏ. |
| NguonCsvTheoKhoi | nap.py | Đọc CSV theo khối rồi ghép thành bảng. |
| NapLinkedIn | nap.py | Chứa các nguồn đọc và ghép bốn bảng theo khóa. |
| LamSachLinkedIn | lam_sach.py | Lọc tin, chuẩn hóa và thống kê làm sạch. |
| PhanTichLinkedIn | phan_tich.py | Chuẩn bị dữ liệu và tính thống kê mô tả. |
| BieuDo | bieu_do.py | Quy định giao diện ve cho các loại biểu đồ. |
| BieuDoNganh | bieu_do.py | So sánh số tin và lương theo ngành. |
| BieuDoTuongQuan | bieu_do.py | Biểu diễn số tin và trung vị lương bằng biểu đồ phân tán. |
| BieuDoCoCau | bieu_do.py | Biểu diễn cơ cấu kinh nghiệm theo ngành. |
| BieuDoPhanBo | bieu_do.py | Biểu diễn phân bố lương theo kinh nghiệm. |
| BieuDoLuongNganh | bieu_do.py | Vẽ bảng nhiệt lương theo ngành và cấp. |
| BieuDoDoPhu | bieu_do.py | Vẽ tỷ lệ công bố lương theo quy mô và cấp. |
| BieuDoQuyMo | bieu_do.py | So sánh tỷ trọng tin, doanh nghiệp và trung vị lương. |
| VeBieuDoLinkedIn | bieu_do.py | Chứa bộ phân tích, gọi các bộ vẽ qua giao diện chung và lưu PNG. |

## Quyet dinh lam sach du lieu

| Khuyết tật | Cách xử lý | Lý do |
|---|---|---|
| Thiếu mã hoặc tên công ty | Bỏ 1.719 dòng | Không xác định được đầy đủ doanh nghiệp để so sánh. |
| Nghi đăng lặp | Bỏ 8.164 dòng theo công ty, chức danh, địa điểm và tập ngành. Ưu tiên cấp đã biết và giữ tin mới nhất từng cấp. | Hạn chế đếm nhiều lần, dù có thể gộp nhầm vị trí riêng biệt. |
| Thiếu cấp kinh nghiệm | Gắn Not specified cho 25.847 tin | Giữ mẫu, tránh tự suy đoán cấp. |
| Thiếu med_salary | Điền 28.240 ô trên tin giữ lại. Dùng trung điểm hai cận, hoặc cận duy nhất nếu chỉ có một cận. | Giữ đơn vị gốc để đối chiếu. Chỉ dùng mức đã quy đổi năm để so sánh. |
| Thiếu quy mô | 6.707 tin sau ghép, 4.674 sau làm sạch. Giữ khi đếm chung, loại khỏi so sánh mã. | Gán một mã tùy ý sẽ làm sai tỷ trọng công ty. |
| Kỳ lương sai | Sửa 2 nhãn YEARLY thành HOURLY, quy đổi 2.080 giờ/năm | Mô tả ghi lương theo giờ. |
| Hai cận cùng bằng 1 USD | Xóa mức lương của 1 tin, vẫn giữ tin | Mô tả có nhiều khoảng theo bang. |
| Kiểu sai | Ép kiểu ngày và các cột lương, coi giá trị không hữu hạn là thiếu. Ghi nhận 0 lỗi kiểu | Tách lỗi kiểu khỏi lỗi đơn vị. |

Trong `thong_ke_lam_sach`, `gia_tri_thieu` đếm ô cấp kinh nghiệm được điền. `ban_ghi_trung` đếm dòng trùng hoàn toàn và dòng nghi đăng lặp bị loại. `kieu_sai` đếm thời gian sai sau khử trùng hoàn toàn và ô lương sai trên tin giữ lại. `danh_muc_chuan_hoa` đếm nhãn cấp, tiền tệ và kỳ lương thay đổi, trừ ô trống được điền. Nhật ký ghi riêng số tin thiếu công ty và số ô lương được bổ sung. Không cộng bốn bộ đếm để suy ra số dòng bị loại.

## Ket qua chinh

Từ 123.849 tin, còn 113.966 tin trong khoảng 24/03–20/04/2024 theo UTC. Có 34.080 tin ghi lương (29,90%). Trong đó 33.548 tin có lương chuẩn hóa bằng USD trong khoảng 15.000–500.000 USD/năm. Trung vị là **83.200 USD/năm**.

- Hospitals and Health Care dẫn đầu với 15.832 tin. Riêng Entry level có 6.334 tin và trung vị 52.416 USD/năm trên 1.227 tin hợp lệ.
- Toàn mẫu có 33.812 tin Entry level và 38.934 tin Mid-Senior level. Trung vị lần lượt là 53.004,40 và 108.316 USD/năm.
- Mã 7 chiếm 36,82% số tin và 9,00% số công ty biết quy mô. Trong 57 cặp ngành và cấp đủ mẫu, chênh lệch lớn nhất là 71.012,50 USD/năm ở Technology, Information and Internet, Mid-Senior level. Mỗi mã phải có ít nhất 30 tin có lương hợp lệ.

**Độ nhạy với cỡ mẫu** được kiểm tra trên cùng bảng sạch. Mỗi cặp ngành và cấp cần ít nhất hai mã quy mô đạt ngưỡng.

| Số tin có lương tối thiểu mỗi mã | Cặp đủ mẫu | Chênh lệch lớn nhất (USD/năm) |
|---:|---:|---:|
| 20 | 103 | 86.012,50 |
| **30** | **57** | **71.012,50** |
| 50 | 29 | 47.500,00 |

Ở ngưỡng 30, hai mã tạo ra khoảng cách lớn nhất chỉ có 31 và 36 quan sát. Khi nâng ngưỡng lên 50, cả hai mã này bị loại khỏi phép so sánh và cặp dẫn đầu thay đổi. Không dùng con số lớn nhất để kết luận doanh nghiệp lớn luôn trả cao hơn.

Đây là mức đăng tuyển trong mẫu. Khác biệt về tỷ lệ công bố lương có thể làm lệch so sánh. Không suy ra tác động nhân quả hoặc mức thực nhận.

## Moi truong

Đã kiểm tra trên Windows với Python 3.14.7 trong môi trường ảo mới. `requirements.txt` là kết quả `pip freeze` của môi trường chạy và kiểm thử. Để chạy lại notebook, dùng thêm Jupyter với kernel Python có các thư viện trên.

Phân tích dùng số tin, tỷ lệ và trung vị. Chương trình xuất hình PNG 200 dpi.


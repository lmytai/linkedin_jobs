# Từ điển dữ liệu LinkedIn

Bốn tệp CSV gốc được đọc theo danh sách cột trong cau_hinh.yaml. Bảng trung gian có một dòng cho mỗi job_id. Bảng sạch thay listed_time bằng listed_at. Ô trống biểu thị chưa có dữ liệu, không thay bằng 0.

| Cột | Kiểu, đơn vị và miền giá trị | Ý nghĩa |
|---|---|---|
| job_id | Số nguyên dương | Mã tin, khóa của postings và khóa nối với job_industries |
| company_id | Mã số nguyên dương | Khóa nối postings với companies |
| company_name | Văn bản | Tên công ty, bắt buộc trong bảng sạch |
| title | Văn bản | Chức danh đăng tuyển |
| location | Văn bản | Địa điểm đăng tuyển |
| min_salary, max_salary | Số, đơn vị tiền theo kỳ | Cận dưới và trên của khoảng lương |
| med_salary | Số, đơn vị tiền theo kỳ | Mức gốc, trung điểm hai cận hoặc cận duy nhất nếu thiếu mức gốc |
| currency | Mã tiền tệ | Chỉ USD được dùng để tính trung vị |
| pay_period | YEARLY, MONTHLY, BIWEEKLY, WEEKLY, HOURLY | Kỳ trả lương |
| normalized_salary | Số, tiền mỗi năm | Lương chuẩn hóa, lọc 15.000–500.000 USD/năm khi phân tích |
| formatted_experience_level | Internship, Entry level, Associate, Mid-Senior level, Director, Executive, Not specified | Cấp kinh nghiệm. Director+ gộp hai cấp quản lý cao nhất trong bản đồ nhiệt |
| listed_time | Số nguyên, mili giây từ 01/01/1970 UTC | Thời điểm đăng gốc |
| listed_at | Ngày giờ UTC | Thời điểm đăng đã chuyển kiểu, lọc theo năm |
| company_size | Mã 1 đến 7 hoặc thiếu | Nhóm quy mô, không dùng như số nhân viên |
| industry_id | Mã số nguyên | Khóa nối job_industries với industries |
| industry_name | Văn bản | Tên ngành theo danh mục |
| industries | Chuỗi JSON | Danh sách các cặp mã và tên ngành gắn với một tin |

## Bảng kết quả

| Trường | Định nghĩa |
|---|---|
| so_tin, so_cong_ty | Số tin và số công ty riêng biệt trong nhóm |
| so_tin_co_thong_tin_luong, do_phu | Số và tỷ lệ tin có ít nhất một trong ba mức min, med, max trên tổng số tin nhóm |
| so_tin_co_luong, ty_le_co_luong | Số và tỷ lệ tin có lương năm USD hợp lệ trên tổng số tin nhóm |
| luong_trung_vi_usd_nam | Trung vị lương hợp lệ, USD/năm |
| so_ma_quy_mo_dat_nguong | Số mã có từ 30 tin có lương hợp lệ trong cặp ngành và cấp |
| ma_quy_mo_trung_vi_thap, ma_quy_mo_trung_vi_cao | Mã có trung vị thấp nhất và cao nhất trong các mã đạt ngưỡng |
| so_tin_co_luong_nhom_thap, so_tin_co_luong_nhom_cao | Số quan sát hợp lệ ở hai mã được so sánh |
| trung_vi_thap_usd_nam, trung_vi_cao_usd_nam | Hai trung vị biên, USD/năm |
| chenh_lech_usd_nam | Trung vị cao trừ trung vị thấp, USD/năm |
| ty_trong_tin, ty_trong_cong_ty | Phần tin và phần công ty thuộc một mã trong mẫu biết quy mô |
| tin_moi_cong_ty | Số tin chia số công ty trong mã quy mô |

Các tỷ lệ lưu ở dạng số từ 0 đến 1. Để hiển thị phần trăm, nhân 100. Không cộng số tin giữa các ngành vì một tin có thể có nhiều nhãn.

## Quy ước đếm và đối chiếu

- `industries` bằng `[]` khi không có liên kết. Mã có tên `null` vẫn tham gia nhận diện trùng theo tập mã, nhưng không tạo một ngành mới trong bảng xếp hạng.
- `do_phu` xét ít nhất một mức lương theo kỳ được ghi trên tin. `ty_le_co_luong` dùng lương năm sau quy đổi và lọc USD. Hai tỷ lệ có cùng mẫu số nhưng điều kiện ở tử số khác nhau.
- `b1` và `b2` tổng hợp trước khi áp ngưỡng. `b3` chỉ so sánh các mã đã biết và đủ quan sát. `b4` xếp theo số tin, `b5` xếp theo trung vị ở cấp đầu vào. `b6` chỉ xét ô đủ mẫu. `b7` đếm công ty riêng biệt trong từng mã. `b8` đếm cả nhóm chưa xác định cấp.
- `so_cap_nguong_N` trong JSON đếm số cặp ngành và cấp có ít nhất hai mã đạt ngưỡng N. `chenh_lech_max_nguong_N_usd_nam` là chênh lệch trung vị lớn nhất ở ngưỡng đó. `nganh_nguong_N` và `cap_nguong_N` xác định cặp tương ứng. Nếu không có cặp đủ mẫu, chỉ ghi số cặp bằng 0.

# Mã nguồn website ATINO

Bản lưu mã nguồn ngày 04/12/2026.

- `04_Website/ATINO_Online_SQL_Local` chứa máy chủ và giao diện ATINO đang dùng ở cổng 5001.
- `04_Website` chứa phần kết nối SQL Server, công cụ đặt mật khẩu và các tệp khởi động Windows.
- `03_SQL_Server` chứa các script nền tảng. Các tệp `Cap_nhat_*.sql` và `Dong_bo_SQL_18_bang.sql` trong thư mục web lưu các cập nhật tiếp theo.
- `GPT_Site` chứa mã chuyển tiếp HTTPS của GPT Site. Biến môi trường `ATINO_API_ORIGIN` được đặt trong dịch vụ hosting.

## Chạy trên Windows

Cài Python, SQL Server và Microsoft ODBC Driver 18 for SQL Server. Tạo môi trường Python trong `04_Website/.venv` và cài các thư viện từ `requirements.txt`.

Trong `04_Website`, chạy `python local_setup.py` để tạo cấu hình và khóa phiên riêng. Dùng `.env.example` để tham khảo các biến kết nối SQL Server của máy chạy. Mở `04_Website/ATINO_Online_SQL_Local/CHAY_ATINO_V25_LOCAL.bat` và truy cập `http://127.0.0.1:5001/`. Giữ cửa sổ máy chủ mở khi sử dụng.

Các bản SQL cập nhật phản ánh lịch sử thay đổi. Khi phục hồi vào một cơ sở dữ liệu khác, cần đối chiếu cấu trúc và phiên bản đã áp dụng trước khi chạy tiếp. Mã nguồn hiện dùng cơ sở dữ liệu 18 bảng, với thông tin khách hàng trong `KHACH_HANG`.

## Trạng thái chức năng

Quản lý chọn ca cửa hàng đang mở để bán và đổi hàng. Nhân viên chỉ bán và đổi trong ca được phân. Phiếu đổi lưu người thực hiện. Giao diện nhân viên có nhập kho, xuất kho, bán hàng và đổi hàng.

Ô tỉnh/thành của nhân viên dùng danh mục 34 đơn vị hành chính cấp tỉnh sau sắp xếp, theo Quyết định 19/2025/QĐ-TTg. Thông tin cũ được giữ khi chỉnh sửa hồ sơ.

## Bản GPT Site

Link đang dùng là https://atino-quan-ly-online.dvfbnth-9878.chatgpt.site.

Mã chuyển tiếp API đã được chuẩn bị và lưu thành phiên bản 26. Kết nối tạm tới máy SQL chưa hoạt động ổn định, nên GPT Site đã được đưa lại phiên bản 25. Cần khôi phục kết nối HTTPS rồi xuất bản phiên bản 26 để dùng chung dữ liệu SQL qua link này.

Tệp cấu hình bí mật, mật khẩu thật, khóa truy cập, thư viện cài trên máy và bản sao lưu cơ sở dữ liệu được giữ tại máy chạy.

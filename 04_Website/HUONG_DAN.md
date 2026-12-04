# Chạy website ATINO cục bộ

Website dùng cơ sở dữ liệu `ATINO_TIEU_LUAN_17BANG` trên `SQLEXPRESS` với Windows Authentication. Trên máy này cơ sở dữ liệu đã được tạo, nạp dữ liệu minh họa và kiểm thử.

1. Mở `DAT_MAT_KHAU.bat` và đặt mật khẩu cho tài khoản quản lý `atino_demo_01` hoặc nhân viên `atino_demo_03`. Có thể chạy lại để thiết lập tài khoản còn lại.
2. Mở `CHAY_WEBSITE.bat`. Khi máy chủ báo đã chạy, mở [website ATINO](http://127.0.0.1:5000).
3. Đăng nhập bằng tài khoản vừa đặt mật khẩu. Muốn thực hành bán hoặc đổi, tạo ca cho ngày hiện tại và phân công nhân viên vào ca đó. Ca lịch sử trong dữ liệu mẫu dùng để xem hóa đơn và báo cáo.

Đường dẫn [kiểm tra kết nối](http://127.0.0.1:5000/api/health) phải trả về `database: ATINO_TIEU_LUAN_17BANG` và `tables: 17`. Nếu cài trên máy khác, dùng Python 3.10+, ODBC Driver 18 và các lệnh cài thư viện mà file chạy hiển thị. Tập lệnh SQL chạy theo số thứ tự trong SSMS. Chỉ dùng cấu hình `lpc:` trên cùng máy với SQL Server. Thiết lập khác cần cập nhật tên máy chủ và mã hóa trong `.env`.

Tài khoản trong dữ liệu mẫu bắt đầu với chuỗi băm của mật khẩu ngẫu nhiên. Bước đặt mật khẩu chỉ lưu chuỗi băm cho đúng tài khoản đã chọn.

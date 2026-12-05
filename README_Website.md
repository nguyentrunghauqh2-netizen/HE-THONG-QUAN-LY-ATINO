# Mã nguồn website ATINO

Bản lưu mã nguồn ngày 06/12/2026.

- `04_Website/ATINO_Online_SQL_Local` chứa máy chủ và giao diện ATINO đang dùng ở cổng 5001.
- `04_Website` chứa phần kết nối SQL Server, công cụ đặt mật khẩu và các tệp khởi động Windows.
- `03_SQL_Server` chứa các script nền tảng. Các tệp `Cap_nhat_*.sql` và `Dong_bo_SQL_18_bang.sql` trong thư mục web lưu các cập nhật tiếp theo.
- `GPT_Site` chứa mã chuyển tiếp HTTPS của GPT Site. Biến môi trường `ATINO_API_ORIGIN` được đặt trong dịch vụ hosting.

## Chạy trên Windows

Cài Python, SQL Server và Microsoft ODBC Driver 18 for SQL Server. Tạo môi trường Python trong `04_Website/.venv` và cài các thư viện từ `requirements.txt`.

Trong `04_Website`, chạy `python local_setup.py` để tạo cấu hình và khóa phiên riêng. Dùng `.env.example` để tham khảo các biến kết nối SQL Server của máy chạy. Mở `04_Website/ATINO_Online_SQL_Local/CHAY_ATINO_V25_LOCAL.bat` và truy cập `http://127.0.0.1:5001/`. Giữ cửa sổ máy chủ mở khi sử dụng.

Các bản SQL cập nhật phản ánh lịch sử thay đổi. Khi phục hồi vào một cơ sở dữ liệu khác, cần đối chiếu cấu trúc và phiên bản đã áp dụng trước khi chạy tiếp. Mã nguồn hiện dùng cơ sở dữ liệu 18 bảng, với thông tin khách hàng trong `KHACH_HANG`.

Các tệp bổ sung nằm trong `04_Website/ATINO_Online_SQL_Local`.

- `Cap_nhat_don_gia_phieu_kho.sql` lưu giá bán niêm yết trên từng dòng phiếu kho.
- `Cap_nhat_ma_ngan_va_anh.py` chuyển mã nghiệp vụ sang `nvarchar(10)` và bổ sung hỗ trợ ảnh sản phẩm. `Fix_code_declarations.sql` đồng bộ khai báo mã trong các view và trigger liên quan.
- `Cap_nhat_huy_hoa_don.py` cập nhật trigger để hoàn tồn khi hủy hóa đơn. Hai script Python chạy thử trong giao dịch hoàn tác theo mặc định, lấy `--apply` để lưu thay đổi.

## Trạng thái chức năng

Nhân viên bán và đổi hàng trong ca được phân. Phiếu đổi lưu người thực hiện. Giao diện nhân viên có nhập kho, xuất kho, bán hàng và đổi hàng.

Ô tỉnh/thành của nhân viên dùng danh mục 34 đơn vị hành chính cấp tỉnh sau sắp xếp, theo Quyết định 19/2025/QĐ-TTg. Thông tin cũ được giữ khi chỉnh sửa hồ sơ.

## Bản GPT Site

Link đang dùng là https://atino-quan-ly-online.dvfbnth-9878.chatgpt.site.

GPT Site đang phát hành phiên bản 26 và chuyển tiếp đến API SQL qua Cloudflare Tunnel. Đã kiểm tra API phiên hoạt động với cơ sở dữ liệu ATINO và API dữ liệu yêu cầu đăng nhập.

Đây là kết nối tạm. Máy chạy web, SQL Server và tiến trình Cloudflare cần được giữ hoạt động. Khi tạo tunnel mới, cập nhật biến môi trường hosting `ATINO_API_ORIGIN` rồi triển khai lại phiên bản đã lưu. Địa chỉ tunnel và thông tin xác thực được quản lý riêng trên máy và dịch vụ hosting.

Ô tiền khách đưa định dạng hàng nghìn khi nhập. Màn đổi hàng của quản lý và nhân viên có nút xem hóa đơn gốc và hiển thị đơn giá thực trả của hàng đem đổi.

Tệp cấu hình bí mật, mật khẩu thật, khóa truy cập, thư viện cài trên máy và bản sao lưu cơ sở dữ liệu được giữ tại máy chạy.

## Ban cap nhat da duyet 04/12/2026
10 mau x 2 mau sac x 6 size = 120 bien the; ton hien tai 200 chiec. Du lieu mau co 6 hoa don ban cu, 2 phieu doi, so nhap va ton duoc doi chieu tung bien the. Chon mau -> mau sac trong cung cot -> size. Ma phieu doi hien thi PDH00001, khoa giao dich goc giu de chong luu trung. Ho so tai khoan dung danh sach 34 tinh thanh. Cap_nhat_so_phieu_doi.sql bo sung so phieu va cap so cho phieu cu. reset_samples.py live la thao tac thay du lieu mau, chi chay khi duoc chap thuan va luon sao luu truoc. Khong chay neu can giu lich su giao dich thuc.


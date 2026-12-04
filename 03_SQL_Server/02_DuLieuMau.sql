/*
    ATINO | Dữ liệu mô phỏng cho cơ sở dữ liệu mới đã tạo bảng
    Chạy trước các view, procedure và trigger. Chỉ nạp vào 18 bảng rỗng.
    Tài khoản mô phỏng có mật khẩu băm ngẫu nhiên, không dùng để đăng nhập.
    Dữ liệu minh họa gồm chứng từ hoàn tất, chờ và hủy.
*/
USE [ATINO_TIEU_LUAN_17BANG];
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF DB_NAME() <> N'ATINO_TIEU_LUAN_17BANG'
    THROW 52000,N'Sai cơ sở dữ liệu đích.',1;

BEGIN TRY
    BEGIN TRANSACTION;
    DECLARE @LockResult int;
    EXEC @LockResult = sys.sp_getapplock
        @Resource=N'ATINO_SEED_18', @LockMode=N'Exclusive', @LockOwner=N'Transaction';
    IF @LockResult < 0
        THROW 52001,N'Không lấy được khóa nạp dữ liệu mẫu ATINO.',1;

    IF EXISTS(SELECT 1 FROM dbo.SAN_PHAM WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.MAU_SAC WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.KICH_CO WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_SAN_PHAM WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.KHUYEN_MAI WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_KHUYEN_MAI WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.NHAN_VIEN WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.CA_LAM_VIEC WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.LAM_CA WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.PHIEU_NHAP WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_PHIEU_NHAP WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.PHIEU_XUAT WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_PHIEU_XUAT WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.HOA_DON WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_HOA_DON WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.PHIEU_DOI_HANG WITH (TABLOCKX,HOLDLOCK))
       OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_DOI_HANG WITH (TABLOCKX,HOLDLOCK))
        THROW 52002,N'Chỉ nạp dữ liệu mẫu vào cơ sở dữ liệu rỗng.',1;

    INSERT dbo.SAN_PHAM (MASP,TENSP,LOAISP,GIABAN,DVT) VALUES
        (N'SP01', N'Áo thun trơn', N'Áo thun', 199000, N'Chiếc'),
        (N'SP02', N'Áo polo pique', N'Áo polo', 259000, N'Chiếc'),
        (N'SP03', N'Sơ mi Oxford', N'Sơ mi', 319000, N'Chiếc'),
        (N'SP04', N'Quần kaki ống đứng', N'Quần dài', 379000, N'Chiếc'),
        (N'SP05', N'Quần shorts kaki', N'Quần ngắn', 279000, N'Chiếc'),
        (N'SP06', N'Áo thun cổ tròn', N'Áo thun', 229000, N'Chiếc'),
        (N'SP07', N'Sơ mi kẻ sọc', N'Sơ mi', 329000, N'Chiếc'),
        (N'SP08', N'Quần jeans ống suông', N'Quần dài', 419000, N'Chiếc'),
        (N'SP09', N'Áo khoác gió', N'Áo khoác', 459000, N'Chiếc'),
        (N'SP10', N'Áo khoác dạ', N'Áo khoác', 649000, N'Chiếc');

    INSERT dbo.MAU_SAC (MAMS,TENMS) VALUES
        (N'MS01', N'Đen'),
        (N'MS02', N'Trắng'),
        (N'MS03', N'Xám'),
        (N'MS04', N'Xanh navy'),
        (N'MS05', N'Be'),
        (N'MS06', N'Xanh rêu');

    INSERT dbo.KICH_CO (MAKC,TENKC) VALUES
        (N'KC01', N'S'),
        (N'KC02', N'M'),
        (N'KC03', N'L'),
        (N'KC04', N'XL'),
        (N'KC05', N'2XL'),
        (N'KC06', N'3XL');

    INSERT dbo.CHI_TIET_SAN_PHAM (MACTSP,MASP,MAMS,MAKC) VALUES
        (N'BT01', N'SP01', N'MS01', N'KC02'),
        (N'BT02', N'SP02', N'MS02', N'KC03'),
        (N'BT03', N'SP03', N'MS03', N'KC04'),
        (N'BT04', N'SP04', N'MS04', N'KC05'),
        (N'BT05', N'SP05', N'MS05', N'KC06'),
        (N'BT06', N'SP06', N'MS06', N'KC01'),
        (N'BT07', N'SP07', N'MS01', N'KC02'),
        (N'BT08', N'SP08', N'MS02', N'KC03'),
        (N'BT09', N'SP09', N'MS03', N'KC04'),
        (N'BT10', N'SP10', N'MS04', N'KC05'),
        (N'BT11', N'SP01', N'MS05', N'KC06'),
        (N'BT12', N'SP02', N'MS06', N'KC01'),
        (N'BT13', N'SP03', N'MS01', N'KC02'),
        (N'BT14', N'SP04', N'MS02', N'KC03');

    INSERT dbo.KHUYEN_MAI (MAKM,TENKM,NGAYBD,NGAYKT) VALUES
        (N'KM01', N'Ưu đãi thời trang hằng ngày', N'2026-11-20', N'2026-11-29'),
        (N'KM02', N'Ưu đãi đồ đi làm', N'2026-11-27', N'2026-12-04'),
        (N'KM03', N'Ưu đãi đồ mùa đông', N'2026-11-28', N'2026-12-07'),
        (N'KM04', N'Tuần lễ áo polo và áo thun', N'2026-11-30', N'2026-12-06');

    INSERT dbo.CHI_TIET_KHUYEN_MAI (MAKM,MASP,TYLEGIAM) VALUES
        (N'KM01', N'SP01', 10),
        (N'KM01', N'SP02', 10),
        (N'KM01', N'SP03', 10),
        (N'KM02', N'SP03', 15),
        (N'KM02', N'SP04', 15),
        (N'KM02', N'SP07', 15),
        (N'KM03', N'SP08', 12),
        (N'KM03', N'SP09', 12),
        (N'KM03', N'SP10', 12),
        (N'KM04', N'SP01', 20),
        (N'KM04', N'SP02', 20),
        (N'KM04', N'SP06', 20);

    INSERT dbo.NHAN_VIEN (MANV,TENNV,TENDANGNHAP,MATKHAUHASH,VAITRO) VALUES
        (N'NV01', N'Mai An', N'atino_demo_01', N'pbkdf2:sha256:600000$524b096c5342044477cdfcb7$8952b9728c2be006eaa567cb1e30cc5494862835d41d172d89c0712c5a1213c5', N'QUAN_LY'),
        (N'NV02', N'Bảo Minh', N'atino_demo_02', N'pbkdf2:sha256:600000$1afa105fc5daa58969d147a4$5a698841bc37f0470787bc03a69a0b3629e1767180be47f7c369ab131a24b1bb', N'QUAN_LY'),
        (N'NV03', N'Phương Linh', N'atino_demo_03', N'pbkdf2:sha256:600000$2f3990bad0050db1bf86fa1d$61e5a5aa5f9124216e8e624db17eac8e7b4ddc1eb7776d60d5c8695443e42f6f', N'NHAN_VIEN'),
        (N'NV04', N'Khánh Huy', N'atino_demo_04', N'pbkdf2:sha256:600000$b81b710d3d84f6ba3c4dac5e$c530c9514e08997411e97b252045d3e05832a90638b8ee065ee35e7fca47c22c', N'NHAN_VIEN'),
        (N'NV05', N'Gia Hân', N'atino_demo_05', N'pbkdf2:sha256:600000$448f4625990ad0b2525193b1$099f51407b2d696bc5ad09617e41ba9d058486d109a926fa51168235fa11af95', N'NHAN_VIEN'),
        (N'NV06', N'Hải Nam', N'atino_demo_06', N'pbkdf2:sha256:600000$09e97db465c6405eb8428607$4ee46f06ea5046665e7eb794bb04799c7cdcc5d33800336b62159596920e84e5', N'NHAN_VIEN'),
        (N'NV07', N'Thảo Vy', N'atino_demo_07', N'pbkdf2:sha256:600000$3843b72ab7333bf93619a27a$e5abe6404ccbe53e4406c872d696f3f93c14efe76dbdd514c6c4a3d4fb00d1a0', N'NHAN_VIEN'),
        (N'NV08', N'Đức Anh', N'atino_demo_08', N'pbkdf2:sha256:600000$f35f38848947d6ff5225dc9b$51944f7639ad60366ac1bd29ccaca3d236512600c175a0ae6aff1ab99ecfd42f', N'NHAN_VIEN'),
        (N'NV09', N'Ngọc Hà', N'atino_demo_09', N'pbkdf2:sha256:600000$86852ff8dad0f519f136d59e$5feb3f8e4367079031deb89d1cd7dcbe552a72c3c0edc2cffec89e3c3eff8393', N'NHAN_VIEN'),
        (N'NV10', N'Tuấn Kiệt', N'atino_demo_10', N'pbkdf2:sha256:600000$dfeefeda062056a93f497166$3ee25da3ff8273bcc5159548a650cea61bfc32c448dd2355f55150f17965e252', N'NHAN_VIEN');

    INSERT dbo.CA_LAM_VIEC (MACA,NGAYLAM,LOAICA,GIOCHOT,TIENMATTHUCTE,TIENCKTHUCTE) VALUES
        (N'CA01', N'2026-11-24', N'SANG', '2026-11-24T13:00:00', 699300, 358200),
        (N'CA02', N'2026-11-24', N'CHIEU', '2026-11-24T18:00:00', 758000, 287100),
        (N'CA03', N'2026-11-25', N'SANG', '2026-11-25T13:00:00', 229000, 837000),
        (N'CA04', N'2026-11-25', N'CHIEU', '2026-11-25T18:00:00', 1257000, 658000),
        (N'CA05', N'2026-11-26', N'SANG', '2026-11-26T13:00:00', 1298000, 459000),
        (N'CA06', N'2026-11-26', N'CHIEU', '2026-11-26T18:00:00', 233100, 537300),
        (N'CA07', N'2026-11-27', N'SANG', '2026-11-27T13:00:00', 1137000, 574200),
        (N'CA08', N'2026-11-27', N'CHIEU', '2026-11-27T18:00:00', 886200, 549100),
        (N'CA09', N'2026-11-28', N'SANG', '2026-11-28T13:00:00', 609000, 1181300),
        (N'CA10', N'2026-11-28', N'CHIEU', '2026-11-28T18:00:00', 0, 0);

    INSERT dbo.LAM_CA (MANV,MACA) VALUES
        (N'NV03', N'CA01'),
        (N'NV02', N'CA01'),
        (N'NV04', N'CA02'),
        (N'NV01', N'CA02'),
        (N'NV05', N'CA03'),
        (N'NV02', N'CA03'),
        (N'NV06', N'CA04'),
        (N'NV01', N'CA04'),
        (N'NV07', N'CA05'),
        (N'NV02', N'CA05'),
        (N'NV08', N'CA06'),
        (N'NV01', N'CA06'),
        (N'NV09', N'CA07'),
        (N'NV02', N'CA07'),
        (N'NV10', N'CA08'),
        (N'NV01', N'CA08'),
        (N'NV03', N'CA09'),
        (N'NV02', N'CA09'),
        (N'NV04', N'CA10'),
        (N'NV01', N'CA10');

    INSERT dbo.PHIEU_NHAP (MAPN,MANV,NGAYTAO,THOIGIANNHAP,TRANGTHAI) VALUES
        (N'PN01', N'NV04', '2026-11-23T08:10:00', '2026-11-23T08:15:00', N'HOAN_TAT'),
        (N'PN02', N'NV05', '2026-11-23T08:20:00', '2026-11-23T08:25:00', N'HOAN_TAT'),
        (N'PN03', N'NV06', '2026-11-23T08:30:00', '2026-11-23T08:35:00', N'HOAN_TAT'),
        (N'PN04', N'NV07', '2026-11-23T08:40:00', '2026-11-23T08:45:00', N'HOAN_TAT'),
        (N'PN05', N'NV08', '2026-11-23T08:50:00', '2026-11-23T08:55:00', N'HOAN_TAT'),
        (N'PN06', N'NV09', '2026-11-23T09:00:00', '2026-11-23T09:05:00', N'HOAN_TAT'),
        (N'PN07', N'NV10', '2026-11-23T09:10:00', '2026-11-23T09:15:00', N'HOAN_TAT'),
        (N'PN08', N'NV03', '2026-11-23T09:20:00', '2026-11-23T09:25:00', N'HOAN_TAT'),
        (N'PN09', N'NV04', '2026-11-23T09:30:00', '2026-11-23T09:35:00', N'HOAN_TAT'),
        (N'PN10', N'NV05', '2026-11-23T09:40:00', '2026-11-23T09:45:00', N'HOAN_TAT');

    INSERT dbo.CHI_TIET_PHIEU_NHAP (MAPN,MACTSP,SLTHEOPHIEU,SLTHUCNHAP,GHICHU) VALUES
        (N'PN01', N'BT01', 23, 23, NULL),
        (N'PN01', N'BT11', 23, 23, NULL),
        (N'PN02', N'BT02', 24, 24, NULL),
        (N'PN02', N'BT12', 24, 24, NULL),
        (N'PN03', N'BT03', 25, 24, N'Thiếu 1 chiếc khi kiểm đếm'),
        (N'PN03', N'BT13', 25, 24, N'Thiếu 1 chiếc khi kiểm đếm'),
        (N'PN04', N'BT04', 26, 26, NULL),
        (N'PN04', N'BT14', 26, 26, NULL),
        (N'PN05', N'BT05', 27, 27, NULL),
        (N'PN05', N'BT01', 27, 27, NULL),
        (N'PN06', N'BT06', 28, 27, N'Thiếu 1 chiếc khi kiểm đếm'),
        (N'PN06', N'BT02', 28, 27, N'Thiếu 1 chiếc khi kiểm đếm'),
        (N'PN07', N'BT07', 29, 29, NULL),
        (N'PN07', N'BT03', 29, 29, NULL),
        (N'PN08', N'BT08', 30, 30, NULL),
        (N'PN08', N'BT04', 30, 30, NULL),
        (N'PN09', N'BT09', 31, 30, N'Thiếu 1 chiếc khi kiểm đếm'),
        (N'PN09', N'BT05', 31, 30, N'Thiếu 1 chiếc khi kiểm đếm'),
        (N'PN10', N'BT10', 32, 32, NULL),
        (N'PN10', N'BT06', 32, 32, NULL);

    INSERT dbo.PHIEU_XUAT (MAPX,MANV,NGAYTAO,THOIGIANXUAT,TRANGTHAI,LYDOXUAT) VALUES
        (N'PX01', N'NV04', '2026-11-23T13:10:00', '2026-11-23T13:15:00', N'HOAN_TAT', N'Điều chuyển về kho tổng'),
        (N'PX02', N'NV05', '2026-11-23T13:20:00', '2026-11-23T13:25:00', N'HOAN_TAT', N'Điều chuyển về kho tổng'),
        (N'PX03', N'NV06', '2026-11-23T13:30:00', '2026-11-23T13:35:00', N'HOAN_TAT', N'Điều chuyển về kho tổng'),
        (N'PX04', N'NV07', '2026-11-23T13:40:00', '2026-11-23T13:45:00', N'HOAN_TAT', N'Điều chuyển về kho tổng'),
        (N'PX05', N'NV08', '2026-11-23T13:50:00', '2026-11-23T13:55:00', N'HOAN_TAT', N'Điều chuyển về kho tổng'),
        (N'PX06', N'NV09', '2026-11-23T14:00:00', '2026-11-23T14:05:00', N'HOAN_TAT', N'Điều chuyển về kho tổng'),
        (N'PX07', N'NV10', '2026-11-23T14:10:00', '2026-11-23T14:15:00', N'HOAN_TAT', N'Điều chuyển về kho tổng'),
        (N'PX08', N'NV03', '2026-11-23T14:20:00', '2026-11-23T14:25:00', N'HOAN_TAT', N'Điều chuyển về kho tổng'),
        (N'PX09', N'NV04', '2026-11-23T14:30:00', NULL, N'CHO', N'Điều chuyển về kho tổng'),
        (N'PX10', N'NV05', '2026-11-23T14:40:00', NULL, N'HUY', N'Điều chuyển về kho tổng');

    INSERT dbo.CHI_TIET_PHIEU_XUAT (MAPX,MACTSP,SLXUAT,GHICHU) VALUES
        (N'PX01', N'BT01', 2, NULL),
        (N'PX02', N'BT02', 1, NULL),
        (N'PX03', N'BT03', 2, NULL),
        (N'PX04', N'BT04', 1, NULL),
        (N'PX05', N'BT05', 2, NULL),
        (N'PX06', N'BT06', 1, NULL),
        (N'PX07', N'BT07', 2, NULL),
        (N'PX08', N'BT08', 1, NULL),
        (N'PX09', N'BT09', 2, NULL),
        (N'PX10', N'BT10', 1, NULL);

    INSERT dbo.HOA_DON (MAHD,MANV,MACA,THOIGIANLAP,MAKH,PTTT,TIENKHACHDUA,TRANGTHAI) VALUES
        (N'HD01', N'NV03', N'CA01', '2026-11-24T09:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'HOAN_TAT'),
        (N'HD02', N'NV03', N'CA01', '2026-11-24T09:10:00', NULL, N'TIEN_MAT', 709300, N'HOAN_TAT'),
        (N'HD03', N'NV04', N'CA02', '2026-11-24T14:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'HOAN_TAT'),
        (N'HD04', N'NV04', N'CA02', '2026-11-24T14:10:00', NULL, N'TIEN_MAT', 768000, N'HOAN_TAT'),
        (N'HD05', N'NV05', N'CA03', '2026-11-25T09:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'HOAN_TAT'),
        (N'HD06', N'NV05', N'CA03', '2026-11-25T09:10:00', NULL, N'TIEN_MAT', 239000, N'HOAN_TAT'),
        (N'HD07', N'NV06', N'CA04', '2026-11-25T14:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'HOAN_TAT'),
        (N'HD08', N'NV06', N'CA04', '2026-11-25T14:10:00', NULL, N'TIEN_MAT', 1267000, N'HOAN_TAT'),
        (N'HD09', N'NV07', N'CA05', '2026-11-26T09:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'HOAN_TAT'),
        (N'HD10', N'NV07', N'CA05', '2026-11-26T09:10:00', NULL, N'TIEN_MAT', 1308000, N'HOAN_TAT'),
        (N'HD11', N'NV08', N'CA06', '2026-11-26T14:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'HOAN_TAT'),
        (N'HD12', N'NV08', N'CA06', '2026-11-26T14:10:00', NULL, N'TIEN_MAT', 243100, N'HOAN_TAT'),
        (N'HD13', N'NV09', N'CA07', '2026-11-27T09:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'HOAN_TAT'),
        (N'HD14', N'NV09', N'CA07', '2026-11-27T09:10:00', NULL, N'TIEN_MAT', 1147000, N'HOAN_TAT'),
        (N'HD15', N'NV10', N'CA08', '2026-11-27T14:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'HOAN_TAT'),
        (N'HD16', N'NV10', N'CA08', '2026-11-27T14:10:00', NULL, N'TIEN_MAT', 476200, N'HOAN_TAT'),
        (N'HD17', N'NV03', N'CA09', '2026-11-28T09:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'HOAN_TAT'),
        (N'HD18', N'NV03', N'CA09', '2026-11-28T09:10:00', NULL, N'TIEN_MAT', 389000, N'HOAN_TAT'),
        (N'HD19', N'NV04', N'CA10', '2026-11-28T14:25:00', NULL, N'CHUYEN_KHOAN', NULL, N'CHO'),
        (N'HD20', N'NV04', N'CA10', '2026-11-28T14:10:00', NULL, N'TIEN_MAT', 697000, N'HUY');

    INSERT dbo.CHI_TIET_HOA_DON (MACTHD,MAHD,MACTSP,MAKM,SOLUONG) VALUES
        (N'CTHD01', N'HD01', N'BT01', N'KM01', 2),
        (N'CTHD02', N'HD02', N'BT02', N'KM01', 3),
        (N'CTHD03', N'HD03', N'BT03', N'KM01', 1),
        (N'CTHD04', N'HD04', N'BT04', NULL, 2),
        (N'CTHD05', N'HD05', N'BT05', NULL, 3),
        (N'CTHD06', N'HD06', N'BT06', NULL, 1),
        (N'CTHD07', N'HD07', N'BT07', NULL, 2),
        (N'CTHD08', N'HD08', N'BT08', NULL, 3),
        (N'CTHD09', N'HD09', N'BT09', NULL, 1),
        (N'CTHD10', N'HD10', N'BT10', NULL, 2),
        (N'CTHD11', N'HD11', N'BT11', N'KM01', 3),
        (N'CTHD12', N'HD12', N'BT12', N'KM01', 1),
        (N'CTHD13', N'HD13', N'BT13', N'KM01', 2),
        (N'CTHD14', N'HD14', N'BT14', NULL, 3),
        (N'CTHD15', N'HD15', N'BT01', N'KM01', 1),
        (N'CTHD16', N'HD16', N'BT02', N'KM01', 2),
        (N'CTHD17', N'HD17', N'BT03', N'KM01', 3),
        (N'CTHD18', N'HD18', N'BT04', NULL, 1),
        (N'CTHD19', N'HD19', N'BT05', NULL, 2),
        (N'CTHD20', N'HD20', N'BT06', NULL, 3);

    INSERT dbo.PHIEU_DOI_HANG (MAPDH,MAHD,MANV,MACA,THOIGIANDOI,LYDODOI,PTTT,TRANGTHAI) VALUES
        (N'PDH01', N'HD01', N'NV08', N'CA06', '2026-11-26T15:00:00', N'Đổi kích cỡ', NULL, N'HOAN_TAT'),
        (N'PDH02', N'HD02', N'NV08', N'CA06', '2026-11-26T14:45:00', N'Đổi kích cỡ', NULL, N'HOAN_TAT'),
        (N'PDH03', N'HD03', N'NV09', N'CA07', '2026-11-27T10:00:00', N'Đổi kích cỡ', NULL, N'HOAN_TAT'),
        (N'PDH04', N'HD04', N'NV09', N'CA07', '2026-11-27T09:45:00', N'Đổi kích cỡ', NULL, N'HOAN_TAT'),
        (N'PDH05', N'HD05', N'NV10', N'CA08', '2026-11-27T15:00:00', N'Đổi sang mẫu khác', N'CHUYEN_KHOAN', N'HOAN_TAT'),
        (N'PDH06', N'HD06', N'NV10', N'CA08', '2026-11-27T14:45:00', N'Đổi sang mẫu khác', N'TIEN_MAT', N'HOAN_TAT'),
        (N'PDH07', N'HD07', N'NV03', N'CA09', '2026-11-28T10:00:00', N'Đổi sang mẫu khác', N'CHUYEN_KHOAN', N'HOAN_TAT'),
        (N'PDH08', N'HD08', N'NV03', N'CA09', '2026-11-28T09:45:00', N'Đổi sang mẫu khác', N'TIEN_MAT', N'HOAN_TAT'),
        (N'PDH09', N'HD09', N'NV04', N'CA10', '2026-11-28T15:00:00', N'Đổi sang mẫu khác', N'CHUYEN_KHOAN', N'CHO'),
        (N'PDH10', N'HD10', N'NV04', N'CA10', '2026-11-28T14:45:00', N'Đổi sang mẫu khác', NULL, N'HUY');

    INSERT dbo.CHI_TIET_DOI_HANG (MACTDH,MAPDH,MACTHD_CU,MACTSP_MOI,SLDOI) VALUES
        (N'CTDH01', N'PDH01', N'CTHD01', N'BT11', 1),
        (N'CTDH02', N'PDH02', N'CTHD02', N'BT12', 1),
        (N'CTDH03', N'PDH03', N'CTHD03', N'BT13', 1),
        (N'CTDH04', N'PDH04', N'CTHD04', N'BT14', 1),
        (N'CTDH05', N'PDH05', N'CTHD05', N'BT10', 1),
        (N'CTDH06', N'PDH06', N'CTHD06', N'BT10', 1),
        (N'CTDH07', N'PDH07', N'CTHD07', N'BT10', 1),
        (N'CTDH08', N'PDH08', N'CTHD08', N'BT10', 1),
        (N'CTDH09', N'PDH09', N'CTHD09', N'BT10', 1),
        (N'CTDH10', N'PDH10', N'CTHD10', N'BT09', 1);

    -- Tính tồn từ chứng từ hoàn tất để tránh tạo tồn mở đầu hai lần.
    ;WITH BienDong AS (
        SELECT c.MACTSP, c.SLTHUCNHAP AS SL
        FROM dbo.CHI_TIET_PHIEU_NHAP c JOIN dbo.PHIEU_NHAP p ON p.MAPN=c.MAPN
        WHERE p.TRANGTHAI=N'HOAN_TAT'
        UNION ALL
        SELECT c.MACTSP, -c.SLXUAT
        FROM dbo.CHI_TIET_PHIEU_XUAT c JOIN dbo.PHIEU_XUAT p ON p.MAPX=c.MAPX
        WHERE p.TRANGTHAI=N'HOAN_TAT'
        UNION ALL
        SELECT c.MACTSP, -c.SOLUONG
        FROM dbo.CHI_TIET_HOA_DON c JOIN dbo.HOA_DON h ON h.MAHD=c.MAHD
        WHERE h.TRANGTHAI=N'HOAN_TAT'
        UNION ALL
        SELECT h.MACTSP, c.SLDOI
        FROM dbo.CHI_TIET_DOI_HANG c
        JOIN dbo.PHIEU_DOI_HANG p ON p.MAPDH=c.MAPDH
        JOIN dbo.CHI_TIET_HOA_DON h ON h.MACTHD=c.MACTHD_CU
        WHERE p.TRANGTHAI=N'HOAN_TAT'
        UNION ALL
        SELECT c.MACTSP_MOI, -c.SLDOI
        FROM dbo.CHI_TIET_DOI_HANG c JOIN dbo.PHIEU_DOI_HANG p ON p.MAPDH=c.MAPDH
        WHERE p.TRANGTHAI=N'HOAN_TAT'
    ), Ton AS (
        SELECT MACTSP, SUM(SL) AS SL FROM BienDong GROUP BY MACTSP
    )
    UPDATE b SET b.SLTON=t.SL
    FROM dbo.CHI_TIET_SAN_PHAM b JOIN Ton t ON t.MACTSP=b.MACTSP;

    IF EXISTS (
        SELECT MACTSP,SLTON FROM dbo.CHI_TIET_SAN_PHAM
        EXCEPT
        SELECT e.MACTSP,e.SLTON FROM (VALUES
            (N'BT01',46),
            (N'BT02',46),
            (N'BT03',48),
            (N'BT04',53),
            (N'BT05',53),
            (N'BT06',58),
            (N'BT07',26),
            (N'BT08',27),
            (N'BT09',29),
            (N'BT10',26),
            (N'BT11',19),
            (N'BT12',22),
            (N'BT13',21),
            (N'BT14',22)) e(MACTSP,SLTON)
    ) THROW 52003,N'Tồn kho lệch với dữ liệu mẫu đã đối chiếu.',1;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT N'SAN_PHAM' AS Bang, COUNT(*) AS SoDong FROM dbo.SAN_PHAM
UNION ALL
SELECT N'MAU_SAC' AS Bang, COUNT(*) AS SoDong FROM dbo.MAU_SAC
UNION ALL
SELECT N'KICH_CO' AS Bang, COUNT(*) AS SoDong FROM dbo.KICH_CO
UNION ALL
SELECT N'CHI_TIET_SAN_PHAM' AS Bang, COUNT(*) AS SoDong FROM dbo.CHI_TIET_SAN_PHAM
UNION ALL
SELECT N'KHUYEN_MAI' AS Bang, COUNT(*) AS SoDong FROM dbo.KHUYEN_MAI
UNION ALL
SELECT N'CHI_TIET_KHUYEN_MAI' AS Bang, COUNT(*) AS SoDong FROM dbo.CHI_TIET_KHUYEN_MAI
UNION ALL
SELECT N'NHAN_VIEN' AS Bang, COUNT(*) AS SoDong FROM dbo.NHAN_VIEN
UNION ALL
SELECT N'CA_LAM_VIEC' AS Bang, COUNT(*) AS SoDong FROM dbo.CA_LAM_VIEC
UNION ALL
SELECT N'LAM_CA' AS Bang, COUNT(*) AS SoDong FROM dbo.LAM_CA
UNION ALL
SELECT N'PHIEU_NHAP' AS Bang, COUNT(*) AS SoDong FROM dbo.PHIEU_NHAP
UNION ALL
SELECT N'CHI_TIET_PHIEU_NHAP' AS Bang, COUNT(*) AS SoDong FROM dbo.CHI_TIET_PHIEU_NHAP
UNION ALL
SELECT N'PHIEU_XUAT' AS Bang, COUNT(*) AS SoDong FROM dbo.PHIEU_XUAT
UNION ALL
SELECT N'CHI_TIET_PHIEU_XUAT' AS Bang, COUNT(*) AS SoDong FROM dbo.CHI_TIET_PHIEU_XUAT
UNION ALL
SELECT N'HOA_DON' AS Bang, COUNT(*) AS SoDong FROM dbo.HOA_DON
UNION ALL
SELECT N'CHI_TIET_HOA_DON' AS Bang, COUNT(*) AS SoDong FROM dbo.CHI_TIET_HOA_DON
UNION ALL
SELECT N'PHIEU_DOI_HANG' AS Bang, COUNT(*) AS SoDong FROM dbo.PHIEU_DOI_HANG
UNION ALL
SELECT N'CHI_TIET_DOI_HANG' AS Bang, COUNT(*) AS SoDong FROM dbo.CHI_TIET_DOI_HANG;
SELECT SUM(SLTON) AS TongTon, MIN(SLTON) AS TonNhoNhat FROM dbo.CHI_TIET_SAN_PHAM;

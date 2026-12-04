"""Create local settings and set a password for one existing demo account."""

from getpass import getpass
from pathlib import Path
from secrets import token_urlsafe
import sys


def ensure_env():
    path = Path(__file__).resolve().with_name(".env")
    try:
        with path.open("x", encoding="utf-8") as f:
            f.write(
                "SQL_SERVER=lpc:.\\SQLEXPRESS\n"
                "SQL_DATABASE=ATINO_TIEU_LUAN_17BANG\n"
                "SQL_AUTH=windows\n"
                "SQL_ODBC_DRIVER=ODBC Driver 18 for SQL Server\n"
                "SQL_ENCRYPT=no\n"
                "SQL_TRUST_SERVER_CERTIFICATE=yes\n"
                f"SECRET_KEY={token_urlsafe(48)}\n"
            )
    except FileExistsError:
        pass
    return path


def set_demo_password():
    from dotenv import load_dotenv
    from werkzeug.security import generate_password_hash
    from db import single, execute

    load_dotenv(ensure_env())
    active_db = single("SELECT DB_NAME() AS Ten")
    if active_db["ten"] != "ATINO_TIEU_LUAN_17BANG":
        sys.exit("Sai cơ sở dữ liệu đích.")
    accounts = {"1": "atino_demo_01", "2": "atino_demo_03"}
    choice = input("Chọn 1 cho quản lý hoặc 2 cho nhân viên: ").strip()
    if choice not in accounts:
        sys.exit("Lựa chọn không hợp lệ.")
    password = getpass("Mật khẩu (ít nhất 8 ký tự): ")
    if len(password) < 8 or len(password) > 256 or password != getpass("Nhập lại mật khẩu: "):
        sys.exit("Độ dài mật khẩu hoặc phần nhập lại không hợp lệ.")
    username = accounts[choice]
    current = single("SELECT MANV FROM dbo.NHAN_VIEN WHERE TENDANGNHAP=?", username)
    if not current:
        sys.exit("Chưa có tài khoản mẫu. Hãy nạp 02_DuLieuMau.sql.")
    execute("UPDATE dbo.NHAN_VIEN SET MATKHAUHASH=? WHERE MANV=?",
            generate_password_hash(password), current["manv"])
    print(f"Đã đặt mật khẩu cho {username}.")


if __name__ == "__main__":
    set_demo_password()

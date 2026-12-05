"""ATINO v25 interface backed by the local ATINO SQL Server database."""

import base64
from collections import defaultdict, deque
from contextlib import closing, contextmanager
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from uuid import UUID

ROOT = Path(__file__).resolve().parent
CORE = ROOT.parent
if not (CORE / "app.py").is_file():
    CORE = Path(r"D:\QUẢN LÝ ATINO\04_Website")
sys.path[0:0] = [str(CORE), str(CORE / ".deps")]
from flask import Response, jsonify, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash
import app as core
import db

app = core.app
app.config["SESSION_COOKIE_NAME"] = "atino_online_local"
DIST = ROOT / "dist"
DATABASE = "ATINO_TIEU_LUAN_17BANG"
METHODS = {"Tiền mặt": "TIEN_MAT", "Chuyển khoản": "CHUYEN_KHOAN"}
SLOTS = {
    "SANG": ("morning", "Ca sáng", "08:30", "15:30"),
    "CHIEU": ("afternoon", "Ca chiều", "15:30", "22:30"),
    "TOI": ("evening", "Ca tối", "18:00", "23:00"),
}

VARIANTS = """
SELECT b.MACTSP,b.MASP,b.SLTON,p.TENSP,p.LOAISP,p.GIABAN,p.DVT,
       CASE WHEN p.ANHTAI IS NULL THEN p.ANHSP ELSE CONCAT('/online-api/product-photo/',p.MASP,
            '?v=',CONVERT(varchar(64),HASHBYTES('SHA2_256',p.ANHTAI),2)) END AS ANHSP,m.TENMS,k.TENKC
FROM dbo.CHI_TIET_SAN_PHAM b JOIN dbo.SAN_PHAM p ON p.MASP=b.MASP
JOIN dbo.MAU_SAC m ON m.MAMS=b.MAMS JOIN dbo.KICH_CO k ON k.MAKC=b.MAKC
"""
PROMOS = """
SELECT k.MAKM,k.TENKM,k.NGAYBD,k.NGAYKT,c.MASP,c.TYLEGIAM
FROM dbo.KHUYEN_MAI k JOIN dbo.CHI_TIET_KHUYEN_MAI c ON c.MAKM=k.MAKM
"""
SHIFT_ROWS = """
SELECT c.MACA,c.NGAYLAM,c.LOAICA,c.GIOCHOT,l.MANV
FROM dbo.CA_LAM_VIEC c JOIN dbo.LAM_CA l ON l.MACA=c.MACA
"""
SALE_LINES = """
SELECT MACTHD,MAHD,MACTSP,MASP,TENSP,TENKC,SOLUONG,GIABAN,DONGIATHUCTRA,THANHTIEN,MAKM
FROM dbo.VW_NHAN_VIEN
"""
EXCHANGE_LINES = """
SELECT d.MAPDH,d.MACTHD_CU,d.MACTSP_MOI,d.SLDOI,old.MACTSP AS CU_CODE,
       old.MASP AS CU_MODEL,old.TENSP AS CU_NAME,old.TENKC AS CU_SIZE,
       old.DONGIATHUCTRA AS CU_PAID,newv.MASP AS MOI_MODEL,
       p.TENSP AS MOI_NAME,p.GIABAN AS MOI_PRICE,k.TENKC AS MOI_SIZE
FROM dbo.CHI_TIET_DOI_HANG d
JOIN dbo.VW_NHAN_VIEN old ON old.MACTHD=d.MACTHD_CU
JOIN dbo.CHI_TIET_SAN_PHAM newv ON newv.MACTSP=d.MACTSP_MOI
JOIN dbo.SAN_PHAM p ON p.MASP=newv.MASP JOIN dbo.KICH_CO k ON k.MAKC=newv.MAKC
"""


def rows(conn, sql, *args):
    return db.rows(conn.cursor().execute(sql, *args))


def user_view(user):
    return {"code": user["manv"], "name": user["tennv"], "username": user["tendangnhap"],
            "role": "manager" if user["vaitro"] == "QUAN_LY" else "employee", "active": True}


def product(row):
    return {"code": row["mactsp"], "modelCode": row["masp"], "name": row["tensp"],
            "category": row["loaisp"], "price": row["giaban"], "image": row["anhsp"] or "",
            "unit": row["dvt"], "active": True, "sizes": [row["tenkc"]],
            "labelInfo": {"color": row["tenms"]}}


def timestamp(value):
    if value is None:
        return None
    return int(datetime.fromisoformat(value + "+07:00").timestamp() * 1000)


def item(code, name, size, qty, unit, paid=None):
    return {"code": code, "name": name, "size": size, "qty": qty, "unitPrice": unit,
            "lineTotal": qty * unit, "paidTotal": qty * unit if paid is None else paid}


def sale_item(row):
    return dict(item(row["mactsp"], row["tensp"], row["tenkc"], row["soluong"],
                     row["giaban"], row["thanhtien"]), promotionId=row["makm"])


def shift_view(row):
    slot, _, start, end = SLOTS[row["loaica"]]
    return {"id": row["maca"], "employeeId": row["manv"], "date": row["ngaylam"],
            "slot": slot, "start": start, "end": end,
            "status": "completed" if row["giochot"] else "assigned"}


def catalog(conn):
    variants = rows(conn, VARIANTS + " ORDER BY p.TENSP,m.TENMS,k.TENKC,b.MACTSP")
    grouped = {}
    by_model = defaultdict(list)
    for row in variants:
        by_model[row["masp"]].append(row["mactsp"])
    for row in rows(conn, PROMOS):
        promo = grouped.setdefault(row["makm"], {"id": row["makm"], "name": row["tenkm"],
            "startDate": row["ngaybd"], "endDate": row["ngaykt"], "active": True,
            "details": [], "targets": [], "items": []})
        promo["details"].append({"productCode": row["masp"], "percent": row["tylegiam"]})
        for code in by_model[row["masp"]]:
            promo["targets"].append({"code": code, "percent": row["tylegiam"]})
            promo["items"].append({"code": code, "percent": row["tylegiam"]})
    used = {row["makm"] for row in rows(conn, "SELECT DISTINCT MAKM FROM dbo.CHI_TIET_HOA_DON WHERE MAKM IS NOT NULL")}
    for promo in grouped.values():
        promo["locked"] = promo["id"] in used
    return {"user": user_view(session["user"]), "products": [product(v) for v in variants],
            "balances": [{"code": v["mactsp"], "size": v["tenkc"], "total": v["slton"]} for v in variants],
            "promotions": list(grouped.values()), "customers": customer_list(conn), "suppliers": [],
            "shifts": [shift_view(s) for s in rows(conn, SHIFT_ROWS)],
            "openTradeShifts": [shift_view(s) for s in rows(conn,"SELECT MACA,NGAYLAM,LOAICA,GIOCHOT,NULL AS MANV FROM dbo.CA_LAM_VIEC WHERE NGAYLAM=CONVERT(date,SYSDATETIME()) AND GIOCHOT IS NULL ORDER BY LOAICA,MACA")] if session["user"]["vaitro"] == "QUAN_LY" else []}


def snapshot(conn):
    state = catalog(conn)
    viewer = state["user"]
    staff = []
    for person in rows(conn, "SELECT MANV,TENNV,TENDANGNHAP,VAITRO,SDT,DIACHI FROM dbo.NHAN_VIEN"):
        profile = user_view(person)
        if viewer["role"] == "manager" or viewer["code"] == profile["code"]:
            profile.update(phone=person["sdt"] or "", address=person["diachi"] or "")
        staff.append(profile)
    names = {p["code"]: p["name"] for p in staff}
    invoice_headers = {r["mahd"]: r for r in rows(conn, """
        SELECT h.MAHD,h.SOHOADON,h.DIEUCHINHTIENMAT,h.NHATKYDIEUCHINH,h.MAKH,k.SDT AS SDTKH
        FROM dbo.HOA_DON h LEFT JOIN dbo.KHACH_HANG k ON k.MAKH=h.MAKH
    """)}
    invoice_numbers = {key: str(row["sohoadon"]) for key, row in invoice_headers.items()}
    sale_items = defaultdict(list)
    for line in rows(conn, SALE_LINES):
        sale_items[line["mahd"]].append(sale_item(line))
    exchange_items = defaultdict(list)
    for line in rows(conn, EXCHANGE_LINES):
        exchange_items[line["mapdh"]].append(line)
    exchange_numbers={r["mapdh"]: "PDH"+str(r["sophieudoi"]).zfill(5) for r in rows(conn,"SELECT MAPDH,SOPHIEUDOI FROM dbo.PHIEU_DOI_HANG")}
    documents = []
    for row in rows(conn, "SELECT * FROM dbo.VW_QUAN_LY ORDER BY THOIGIAN DESC"):
        voided = row["loaigiaodich"] == "BAN" and row["trangthai"] == "HUY"
        if row["trangthai"] != "HOAN_TAT" and not voided:
            continue
        common = {"when": timestamp(row["thoigian"]), "employeeId": row["manv"],
                  "employeeName": names.get(row["manv"], ""), "shiftId": row["maca"],
                  "customerName": row["tenkh"] or "Khách lẻ", "customerId": "",
                  "paymentStatus": "confirmed", "total": row["tongtien"],
                  "method": next((key for key, value in METHODS.items() if value == row["pttt"]), None)}
        if row["loaigiaodich"] == "BAN":
            items = sale_items[row["mahd"]]
            if voided:
                head = invoice_headers[row["mahd"]]
                audit = next((entry for entry in json.loads(head["nhatkydieuchinh"] or "[]")
                              if entry.get("action") == "void"), {})
                documents.append({**common, "id": invoice_numbers[row["mahd"]], "legacyId": row["mahd"],
                                  "type": "sale", "paymentStatus": "voided", "total": 0, "gross": 0,
                                  "discount": 0, "items": [], "customerId": str(head["makh"] or ""),
                                  "customerPhone": head["sdtkh"] or "",
                                  "removedItems": [{**line, "reason": audit.get("reason", "")} for line in items],
                                  "voidInfo": {key: audit.get(key) for key in ("at", "actorName", "reason")}})
                continue
            gross = sum(line["lineTotal"] for line in items)
            adjustment = invoice_headers[row["mahd"]]["dieuchinhtienmat"] or 0
            subtotal = row["tongtien"] - adjustment
            documents.append({**common, "id": invoice_numbers[row["mahd"]], "legacyId": row["mahd"], "type": "sale", "items": items,
                              "gross": gross, "discount": gross - subtotal,
                              "subtotal": subtotal, "cashAdjustment": adjustment,
                              "customerId": str(invoice_headers[row["mahd"]]["makh"] or ""),
                              "customerPhone": invoice_headers[row["mahd"]]["sdtkh"] or "",
                              "cashReceived": row["tienkhachdua"],
                              "change": (row["tienkhachdua"] or row["tongtien"]) - row["tongtien"]})
            continue
        returned, replacements = [], []
        for line in exchange_items[row["mapdh"]]:
            qty = line["sldoi"]
            returned.append(item(line["cu_code"], line["cu_name"], line["cu_size"], qty, line["cu_paid"]))
            value = line["cu_paid"] if line["cu_model"] == line["moi_model"] else line["moi_price"]
            replacements.append(item(line["mactsp_moi"], line["moi_name"], line["moi_size"], qty, value))
        gross = sum(line["lineTotal"] for line in replacements)
        documents.append({**common, "id": exchange_numbers[row["mapdh"]], "legacyId": row["mapdh"], "type": "exchange",
                          "exchangeOf": invoice_numbers[row["mahd"]], "items": replacements, "returnedItems": returned,
                          "reason": row["lydodoi"], "condition": "resellable", "gross": gross,
                          "credit": sum(line["paidTotal"] for line in returned),
                          "extraPaid": row["tongtien"], "discount": 0})
    stock_docs = {}
    for row in rows(conn, """
        SELECT N'receipt' AS Loai,p.MAPN AS Ma,p.MANV,p.NGAYTAO AS NgayTao,p.THOIGIANNHAP AS Luc,
               d.MACTSP,d.SLTHUCNHAP AS SoLuong,d.SLTHEOPHIEU AS TheoPhieu,d.GHICHU,N'' AS LyDo,d.GIANIEMYET AS DonGia
        FROM dbo.PHIEU_NHAP p JOIN dbo.CHI_TIET_PHIEU_NHAP d ON d.MAPN=p.MAPN
        WHERE p.TRANGTHAI=N'HOAN_TAT'
        UNION ALL
        SELECT N'dispatch',p.MAPX,p.MANV,p.NGAYTAO,p.THOIGIANXUAT,d.MACTSP,d.SLXUAT,d.SLXUAT,d.GHICHU,p.LYDOXUAT,d.GIANIEMYET
        FROM dbo.PHIEU_XUAT p JOIN dbo.CHI_TIET_PHIEU_XUAT d ON d.MAPX=p.MAPX
        WHERE p.TRANGTHAI=N'HOAN_TAT'"""):
        code = row["ma"]
        doc = stock_docs.setdefault((row["loai"], code), {
            "id": code, "type": row["loai"], "employeeId": row["manv"],
            "employeeName": names.get(row["manv"], ""), "when": timestamp(row["luc"]),
            "createdAt": timestamp(row["ngaytao"]), "confirmedAt": timestamp(row["luc"]),
            "supplierName": "Kho tổng", "destination": "Kho tổng", "reason": row["lydo"],
            "receiptStatus": "complete", "items": []})
        price_key = "sellingPrice" if doc["type"] == "receipt" else "unitPrice"
        doc["items"].append({"code": row["mactsp"], "qty": row["soluong"],
                             "plannedQty": row["theophieu"], price_key: row["dongia"], "note": row["ghichu"] or ""})
    variants = {v["code"]: v for v in state["products"]}
    for doc in stock_docs.values():
        if doc["type"] == "receipt" and all(line["sellingPrice"] is not None for line in doc["items"]):
            doc["retailTotal"] = sum(line["qty"] * line["sellingPrice"] for line in doc["items"])
        for line in doc["items"]:
            variant = variants[line["code"]]
            line.update(name=variant["name"], size=variant["sizes"][0])
        documents.append(doc)
    documents.sort(key=lambda doc: doc["when"] or 0, reverse=True)
    state.update(staff=staff, movements=documents, returns=[], stockNotes={}, shiftClosings=[],
                 settings={"returnDays": 30}, audit=[])
    return state


def require_database(conn):
    return rows(conn, "SELECT DB_NAME() AS Ten, SYSDATETIME() AS BayGio")[0]


def check_database(conn):
    meta = require_database(conn)
    if meta["ten"] != DATABASE:
        raise ValueError("Cấu hình SQL Server đang trỏ sai cơ sở dữ liệu ATINO.")
    return datetime.fromisoformat(meta["baygio"])


def request_lines(data, key, minimum=1):
    lines = data.get(key)
    if not isinstance(lines, list) or not 1 <= len(lines) <= 60:
        raise ValueError("Chọn từ 1 đến 60 dòng hàng.")
    result = {}
    for row in lines:
        if not isinstance(row, dict):
            raise ValueError("Dòng hàng không hợp lệ.")
        code = core.string(row, "code", maxlen=10).upper()
        size = core.string(row, "size", maxlen=40)
        qty = core.amount(row, "qty")
        if not minimum <= qty <= 100000 or code in result:
            raise ValueError("Số lượng không hợp lệ hoặc biến thể bị trùng trong phiếu.")
        result[code] = (size, qty)
    return result


def select_variant(variants, code, size):
    row = variants.get(code)
    if row is None or row["tenkc"] != size:
        raise ValueError(f"Mã hàng hoặc kích cỡ không hợp lệ ({code}).")
    return row


def sale_promotions(conn, day):
    promos = {}
    for promo in rows(conn, PROMOS + " WHERE ? BETWEEN k.NGAYBD AND k.NGAYKT ORDER BY c.TYLEGIAM DESC,k.MAKM", day):
        promos.setdefault(promo["masp"], promo)
    return promos


def sale_price(variant, promo, *, legacy=False):
    listed = variant["giaban"]
    discount = Decimal(str(promo.get("tylegiam", 0)))
    if not discount:
        return listed
    price = Decimal(listed) * (100 - discount) / 100
    step = 1000 if legacy else 1
    return min(listed, int((price / step).quantize(Decimal(1), rounding=ROUND_HALF_UP)) * step)


def sale_totals(items, method, *, legacy=False):
    subtotal = sum(line["lineTotal"] for line in items)
    adjustment = None if legacy else 0
    if method == "TIEN_MAT" and not legacy:
        adjustment = (subtotal + 500) // 1000 * 1000 - subtotal
    return {"subtotal": subtotal, "cashAdjustment": adjustment, "total": subtotal + (adjustment or 0)}


def customer_list(conn):
    return rows(conn, """
        SELECT CONVERT(varchar(20),k.MAKH) AS id,k.TENKH AS name,k.SDT AS phone,
               COUNT(h.MAHD) AS purchases,MAX(h.THOIGIANLAP) AS lastPurchase,
               COALESCE(SUM(v.TONGTIEN),0) AS spent
        FROM dbo.KHACH_HANG k
        LEFT JOIN dbo.HOA_DON h ON h.MAKH=k.MAKH AND h.TRANGTHAI=N'HOAN_TAT'
        LEFT JOIN dbo.VW_QUAN_LY v ON v.MAHD=h.MAHD AND v.LOAIGIAODICH=N'BAN'
        GROUP BY k.MAKH,k.TENKH,k.SDT ORDER BY k.TENKH,k.SDT
    """)


def customer_input(conn, data):
    code = core.string(data, "customerId", required=False, maxlen=20)
    if code:
        found = rows(conn, "SELECT MAKH,TENKH,SDT FROM dbo.KHACH_HANG WHERE MAKH=TRY_CONVERT(bigint,?)", code)
        if not found:
            raise ValueError("Khách hàng vừa thay đổi. Hãy chọn lại.")
        person = found[0]
        return {"customerId": str(person["makh"]), "customerName": person["tenkh"], "customerPhone": person["sdt"]}
    name = core.string(data, "buyerName", required=False, maxlen=120)
    phone = core.string(data, "buyerPhone", required=False, maxlen=30)
    if not name or not phone:
        raise ValueError("Chọn khách hàng hoặc nhập họ tên và số điện thoại của khách mới.")
    phone = re.sub(r"[\s.()-]", "", phone)
    if phone.startswith("+84"):
        phone = "0" + phone[3:]
    if not re.fullmatch(r"0[0-9]{9}", phone):
        raise ValueError("Số điện thoại cần đúng 10 chữ số và bắt đầu bằng 0.")
    found = rows(conn, "SELECT MAKH,TENKH FROM dbo.KHACH_HANG WHERE SDT=?", phone)
    if found:
        return {"customerId": str(found[0]["makh"]), "customerName": found[0]["tenkh"], "customerPhone": phone}
    return {"customerId": "", "customerName": name, "customerPhone": phone}


def save_customer(conn, customer):
    if customer["customerId"] or not customer["customerPhone"]:
        return customer
    # Range locking plus the unique phone constraint serializes concurrent registrations.
    found = rows(conn, "SELECT MAKH,TENKH FROM dbo.KHACH_HANG WITH (UPDLOCK,HOLDLOCK) WHERE SDT=?",
                 customer["customerPhone"])
    if found:
        return {**customer, "customerId": str(found[0]["makh"]), "customerName": found[0]["tenkh"]}
    created = rows(conn, "INSERT dbo.KHACH_HANG(TENKH,SDT) OUTPUT inserted.MAKH VALUES(?,?)",
                   customer["customerName"], customer["customerPhone"])[0]
    return {**customer, "customerId": str(created["makh"])}


def sales_quote(conn, data):
    method = METHODS.get(data.get("method"))
    if method is None:
        raise ValueError("Chọn phương thức thanh toán.")
    day = str(check_database(conn).date())
    variants = {r["mactsp"]: r for r in rows(conn, VARIANTS)}
    promos = sale_promotions(conn, day)
    items, document = [], []
    for code, (size, qty) in request_lines(data, "lines").items():
        row = select_variant(variants, code, size)
        if qty > row["slton"]:
            raise ValueError(f"{code} chỉ còn {row['slton']} chiếc.")
        promo = promos.get(row["masp"]) or {}
        price = sale_price(row, promo)
        items.append(item(code, row["tensp"], size, qty, price))
        document.append({"mactsp": code, "soluong": qty, "makm": promo.get("makm")})
    totals = sale_totals(items, method)
    return {"items": items, **totals, "gross": totals["subtotal"], "discount": 0,
            **customer_input(conn, data)}, document


def invoice_rows(conn, code):
    now = check_database(conn)
    result = rows(conn, """
        SELECT h.MAHD,h.SOHOADON,h.THOIGIANLAP,k.TENKH
        FROM dbo.HOA_DON h LEFT JOIN dbo.KHACH_HANG k ON k.MAKH=h.MAKH
        WHERE (h.SOHOADON=TRY_CONVERT(bigint,?) OR h.MAHD=?) AND h.TRANGTHAI=N'HOAN_TAT'
    """, code, code)
    if not result:
        raise ValueError("Không tìm thấy hóa đơn bán đã thanh toán.")
    head = result[0]
    code = head["mahd"]
    bought = datetime.fromisoformat(head["thoigianlap"])
    if not bought <= now <= bought + timedelta(days=30):
        raise ValueError("Hóa đơn đã quá hạn đổi 30 ngày.")
    sold = rows(conn, SALE_LINES + " WHERE MAHD=? ORDER BY MACTHD", code)
    returned = {r["macthd_cu"]: r["sldoi"] for r in rows(conn, """
        SELECT d.MACTHD_CU,SUM(d.SLDOI) AS SLDOI
        FROM dbo.CHI_TIET_DOI_HANG d JOIN dbo.PHIEU_DOI_HANG p ON p.MAPDH=d.MAPDH
        WHERE p.MAHD=? AND p.TRANGTHAI=N'HOAN_TAT' GROUP BY d.MACTHD_CU""", code)}
    for row in sold:
        row["available"] = row["soluong"] - returned.get(row["macthd"], 0)
    return head, sold


def exchanges_quote(conn, data):
    if data.get("condition") != "resellable":
        raise ValueError("Chỉ nhận hàng đủ điều kiện bán lại.")
    code = core.string(data, "invoiceId", maxlen=10).upper()
    reason = core.string(data, "otherReason" if data.get("reason") == "other" else "reason", maxlen=400)
    head, sold = invoice_rows(conn, code)
    sold_by_code = defaultdict(list)
    for line in sold:
        sold_by_code[line["mactsp"]].append(line)
    variants = {row["mactsp"]: row for row in rows(conn, VARIANTS)}
    returns, replacements = request_lines(data, "items"), request_lines(data, "replacements")
    if sum(q for _, q in returns.values()) != sum(q for _, q in replacements.values()):
        raise ValueError("Số hàng mang đổi và số hàng thay thế phải bằng nhau.")
    old_lines, new_lines = [], []
    for sku, (size, qty) in returns.items():
        for line in sold_by_code[sku]:
            if size != line["tenkc"] or line["available"] < 1:
                continue
            take = min(qty, line["available"])
            if take:
                old_lines.append([line, take])
                qty -= take
        if qty:
            raise ValueError(f"{sku} đã vượt số lượng còn được đổi.")
    for sku, (size, qty) in replacements.items():
        row = select_variant(variants, sku, size)
        if row["slton"] < qty:
            raise ValueError(f"{sku} không đủ tồn cho hàng thay thế.")
        new_lines.append([row, qty])
    # Find a complete matching without expanding quantities into individual items.
    old_lines.sort(key=lambda entry: -entry[0]["dongiathuctra"])
    new_lines.sort(key=lambda entry: entry[0]["giaban"])
    options = [[j for j, (new, _) in enumerate(new_lines)
                if new["mactsp"] != old["mactsp"] and
                (new["masp"] == old["masp"] or new["giaban"] >= old["dongiathuctra"])]
               for old, _ in old_lines]
    for idx, choices in enumerate(options):
        choices.sort(key=lambda j: (new_lines[j][0]["masp"] != old_lines[idx][0]["masp"],
                                    new_lines[j][0]["giaban"], new_lines[j][0]["mactsp"]))
    source, sink = ("start", 0), ("end", 0)
    residual = defaultdict(dict)

    def edge(left, right, count):
        residual[left][right] = count
        residual[right][left] = 0

    for i, (_, qty) in enumerate(old_lines):
        edge(source, ("old", i), qty)
        for j in options[i]:
            edge(("old", i), ("new", j), qty)
    for j, (_, qty) in enumerate(new_lines):
        edge(("new", j), sink, qty)

    while sum(residual[source].values()):
        parent = {source: None}
        pending = deque([source])
        while pending and sink not in parent:
            previous = pending.popleft()
            for node, qty in residual[previous].items():
                if qty and node not in parent:
                    parent[node] = previous
                    pending.append(node)
        if sink not in parent:
            raise ValueError("Không thể ghép các dòng đổi. Hàng khác mẫu phải ngang giá thực trả hoặc cao hơn.")
        path = []
        node = sink
        while parent[node] is not None:
            previous = parent[node]
            path.append((previous, node))
            node = previous
        qty = min(residual[left][right] for left, right in path)
        for left, right in path:
            residual[left][right] -= qty
            residual[right][left] += qty
    matches = [(i, j, residual["new", j]["old", i]) for i, choices in enumerate(options)
               for j in choices if residual["new", j]["old", i]]
    result_old, result_new, document = [], [], []
    for i, j, qty in matches:
        old, new = old_lines[i][0], new_lines[j][0]
        paid = old["dongiathuctra"]
        price = paid if old["masp"] == new["masp"] else new["giaban"]
        result_old.append(item(old["mactsp"], old["tensp"], old["tenkc"], qty, paid))
        result_new.append(item(new["mactsp"], new["tensp"], new["tenkc"], qty, price))
        document.append({"macthd_cu": old["macthd"], "mactsp_moi": new["mactsp"], "sldoi": qty})
    credit, charge = (sum(i["lineTotal"] for i in group) for group in (result_old, result_new))
    return {"invoiceId": str(head["sohoadon"]), "credit": credit, "replacementTotal": charge,
            "extraPaid": charge - credit, "items": result_old, "replacements": result_new,
            "condition": "resellable", "reason": reason}, document


def shift_id(conn, data):
    current = session["user"]["manv"]
    selected = core.string(data, "shiftSlot", required=False, maxlen=10)
    # Quản lý được phép bán/đổi hàng trực tiếp, không cần được phân ca.
    # Nếu giao diện cũ còn gửi một ca, vẫn kiểm tra ca đó như bình thường.
    if session["user"]["vaitro"] == "QUAN_LY" and not selected:
        return None
    found = rows(conn, """
        SELECT c.MACA FROM dbo.CA_LAM_VIEC c JOIN dbo.NHAN_VIEN n ON n.MANV=?
        WHERE c.NGAYLAM=CONVERT(date,SYSDATETIME()) AND c.GIOCHOT IS NULL
        AND (n.VAITRO=N'QUAN_LY' OR EXISTS(SELECT 1 FROM dbo.LAM_CA l WHERE l.MANV=n.MANV AND l.MACA=c.MACA))
        ORDER BY c.LOAICA,c.MACA""", current)
    if selected:
        found = [s for s in found if s["maca"] == selected]
    if len(found) != 1:
        raise ValueError("Chọn ca hôm nay đang mở và phù hợp với quyền giao dịch của bạn.")
    return found[0]["maca"]


def lock_request(conn, handle):
    result = rows(conn, """
        SET NOCOUNT ON;
        DECLARE @LockResult int;
        EXEC @LockResult=sys.sp_getapplock @Resource=?,@LockMode='Exclusive',
             @LockOwner='Transaction',@LockTimeout=5000;
        SELECT @LockResult AS Code;""", f"ATINO_ONLINE:{handle}")[0]["code"]
    if result < 0:
        raise ValueError("Giao dịch này đang được xử lý. Hãy thử lại.")


DOCUMENT_KEYS = {
    "sale": ("HOA_DON", "MAHD", "HD"), "exchange": ("PHIEU_DOI_HANG", "MAPDH", "DH"),
    "receipt": ("PHIEU_NHAP", "MAPN", "PN"), "dispatch": ("PHIEU_XUAT", "MAPX", "PX"),
}


def next_code(cursor, prefix):
    number = cursor.execute("SELECT NEXT VALUE FOR dbo.SEQ_ATINO_MA").fetchone()[0]
    return f"{prefix}{number:07d}"


def document_request(conn, data, kind):
    key = core.string(data, "requestId", maxlen=60)
    try:
        handle = UUID(key.removeprefix(kind + "-")).hex.upper()
    except ValueError as error:
        raise ValueError("Mã yêu cầu lưu không hợp lệ.") from error
    table, column, prefix = DOCUMENT_KEYS[kind]
    payload = {k: v for k, v in data.items() if k != "requestId"}
    payload["staff"] = session["user"]["manv"]
    content = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    digest = sha256(content.encode()).hexdigest().upper()
    lock_request(conn, kind + ":" + handle)
    # Legacy receipts encoded the first 24 request digits and 13 digest digits in their old key.
    found = rows(conn, f"SELECT {column} AS id,BAMYEUCAU FROM dbo.{table} WHERE KHOAYEUCAU IN (?,?)",
                 handle, handle[:24])
    if found:
        existing = found[0]
        if not existing["bamyeucau"] or not digest.startswith(existing["bamyeucau"]):
            raise ValueError("Mã yêu cầu đã dùng với nội dung khác. Hãy mở giao dịch mới.")
        if kind in ("sale","exchange"):
            existing["tongtien"] = rows(conn, """SELECT TONGTIEN FROM dbo.VW_QUAN_LY
                WHERE LOAIGIAODICH=? AND COALESCE(MAPDH,MAHD)=?""",
                "BAN" if kind=="sale" else "DOI", existing["id"])[0]["tongtien"]
        return existing["id"], existing
    cursor = conn.cursor()
    cursor.execute("EXEC sys.sp_set_session_context @key=N'ATINO_REQUEST', @value=?", handle)
    cursor.execute("EXEC sys.sp_set_session_context @key=N'ATINO_DIGEST', @value=?", digest)
    return next_code(cursor, prefix), None


def trade(data, kind):
    sale = kind == "sale"
    total_key = "total" if sale else "extraPaid"
    expected_field = "expectedTotal" if sale else "expectedExtraPaid"
    with closing(db.connect()) as conn:
        ctl = conn.cursor()
        ctl.execute("BEGIN TRANSACTION")
        try:
            check_database(conn)
            document_id, existing = document_request(conn, data, kind)
            if existing:
                public_id = sale_number(conn, existing["id"]) if sale else exchange_number(conn, existing["id"])
                ctl.execute("COMMIT TRANSACTION")
                return {"id": public_id, total_key: existing["tongtien"], "replayed": True}
            quote, lines = (sales_quote if sale else exchanges_quote)(conn, data)
            total = quote[total_key]
            if core.amount(data, expected_field) != total:
                raise ValueError("Số tiền đã thay đổi. Vui lòng kiểm tra lại.")
            who = session["user"]["manv"]
            shift = shift_id(conn, data)
            method = METHODS.get(data.get("method"))
            cash = None
            if sale or total:
                if method == "TIEN_MAT":
                    cash = core.amount(data, "cashReceived")
                    if cash < total:
                        raise ValueError("Tiền khách đưa chưa đủ.")
                elif method != "CHUYEN_KHOAN" or (total and data.get("transferConfirmed") is not True):
                    raise ValueError("Hãy chọn và xác nhận phương thức thanh toán.")
            if sale:
                customer = save_customer(conn, quote)
                result = rows(conn, """
                    EXEC dbo.SP_BAN_HANG @MANV=?,@MACA=?,@PTTT=?,@ChiTietJson=?,
                         @TIENKHACHDUA=?,@MaChungTuOnline=?,@LamTronCuoiHoaDon=1,@MAKH=?""",
                    who, shift, method, json.dumps(lines, ensure_ascii=False), cash, document_id,
                    int(customer["customerId"]) if customer["customerId"] else None)[0]
                actual = result["tongtien"]
            else:
                result = rows(conn, """
                    EXEC dbo.SP_DOI_HANG @MANV=?,@MACA=?,@MAHD=?,@LYDODOI=?,@ChiTietJson=?,
                         @PTTT=?,@DaKiemTra=1,@MaChungTuOnline=?""",
                    who, shift, sale_key(conn, quote["invoiceId"]), quote["reason"],
                    json.dumps(lines, ensure_ascii=False), method if total else None, document_id)[0]
                actual = result["tongtienbu"]
            if actual != total or result["machungtu"] != document_id:
                raise ValueError("SQL Server trả kết quả khác phiếu dự tính. Vui lòng kiểm tra lại.")
            public_id = sale_number(conn, document_id) if sale else exchange_number(conn, document_id)
            ctl.execute("COMMIT TRANSACTION")
            return {"id": public_id, total_key: total, "replayed": False}
        except Exception:
            ctl.execute("IF XACT_STATE()<>0 ROLLBACK TRANSACTION")
            raise


@contextmanager
def write_connection():
    with closing(db.connect()) as conn:
        ctl = conn.cursor()
        ctl.execute("BEGIN TRANSACTION")
        try:
            check_database(conn)
            yield conn, ctl
            ctl.execute("COMMIT TRANSACTION")
        except Exception:
            ctl.execute("IF XACT_STATE()<>0 ROLLBACK TRANSACTION")
            raise


def stock_quote(conn, data, kind, require_reason=False):
    receipt = kind == "receipt"
    if data.get("type") != kind:
        raise ValueError("Loại chứng từ không hợp lệ.")
    reason = (core.string(data, "reason", required=False, maxlen=300) or
              core.string(data, "note", required=False, maxlen=300) or "") if not receipt else ""
    if not receipt and ((require_reason and not reason) or len(reason) > 300):
        raise ValueError("Nhập lý do xuất kho, tối đa 300 ký tự.")
    variants = {row["mactsp"]: row for row in rows(conn, VARIANTS)}
    requested = request_lines(data, "lines", minimum=0 if receipt else 1)
    items, document = [], []
    for entry in data["lines"]:
        code = entry["code"].strip().upper()
        size, qty = requested[code]
        row = select_variant(variants, code, size)
        line_note = core.string(entry, "note", required=False, maxlen=350) or ""
        line = {"mactsp": code, "ghichu": line_note or None}
        view = {"code": code, "name": row["tensp"], "size": size, "qty": qty, "note": line_note}
        if receipt:
            if "unitPrice" in entry and "sellingPrice" not in entry:
                raise ValueError("Tải lại phiếu nhập để dùng giá bán niêm yết.")
            price = core.amount(entry, "sellingPrice") if "sellingPrice" in entry else row["giaban"]
            if price is None or not 1 <= price <= 1_000_000_000:
                raise ValueError("Giá bán niêm yết phải từ 1 đến 1.000.000.000 đồng.")
            planned = core.amount(entry, "plannedQty", nullable=True)
            if planned is None:
                planned = qty
            if not 1 <= planned <= 100000:
                raise ValueError("Số theo chứng từ phải lớn hơn 0.")
            line.update(sltheophieu=planned, slthucnhap=qty)
            view["plannedQty"] = planned
        else:
            price = row["giaban"]
            expected = core.amount(entry, "unitPrice", nullable=True)
            if expected is not None and expected != price:
                raise ValueError(f"Giá niêm yết của {code} đã thay đổi. Tải lại sản phẩm trước khi xuất kho.")
            if qty > row["slton"]:
                raise ValueError(f"{code} chỉ còn {row['slton']} chiếc, không đủ để xuất.")
            line["slxuat"] = qty
        line["dongia"] = view["sellingPrice" if receipt else "unitPrice"] = price
        items.append(view)
        document.append(line)
    return {"items": items, "reason": reason, "source": "Kho tổng", "destination": "Kho tổng"}, document


def stock_trade(data, kind):
    receipt = kind == "receipt"
    with write_connection() as (conn, _):
        document_id, existing = document_request(conn, data, kind)
        if existing:
            return {"id": existing["id"], "replayed": True}
        quote, document = stock_quote(conn, data, kind, require_reason=True)
        who = session["user"]["manv"]
        if receipt:
            supplier_code = core.string(data, "supplierCode", required=False, maxlen=10)
            if supplier_code:
                document_id = supplier_code.upper()
                reserved = ("OWB", "OWD", "OWN", "OWX")
                if document_id.startswith(reserved):
                    raise ValueError("Mã phiếu trùng đầu mã hệ thống dành riêng.")
                lock_request(conn, "supplier:" + document_id)
                found = rows(conn, "SELECT MAPN,MANV,TRANGTHAI FROM dbo.PHIEU_NHAP WITH (UPDLOCK,HOLDLOCK) WHERE MAPN=?",
                             document_id)
                if found:
                    fields = "SELECT MACTSP,SLTHEOPHIEU,SLTHUCNHAP,GHICHU,GIANIEMYET AS DonGia FROM dbo.CHI_TIET_PHIEU_NHAP WHERE MAPN=?"
                    recorded = rows(conn, fields, document_id)
                    sort_by_code = lambda parts: sorted(parts, key=lambda item: item["mactsp"])
                    if (found[0]["trangthai"] == "HOAN_TAT" and found[0]["manv"] == who
                            and sort_by_code(document) == sort_by_code(recorded)):
                        return {"id": found[0]["mapn"], "replayed": True}
                    raise ValueError("Mã phiếu kho tổng đã tồn tại với thông tin khác.")
            result = rows(conn, "EXEC dbo.SP_NHAP_HANG @MANV=?,@ChiTietJson=?,@MAPN=?",
                          who, json.dumps(document, ensure_ascii=False), document_id)
        else:
            result = rows(conn, """EXEC dbo.SP_XUAT_HANG @MANV=?,@LYDOXUAT=?,@ChiTietJson=?,
                                      @MaChungTuOnline=?""",
                          who, quote["reason"], json.dumps(document, ensure_ascii=False), document_id)
        if not result or result[0]["machungtu"] != document_id:
            raise ValueError("SQL Server không xác nhận được mã phiếu.")
        table, key = ("CHI_TIET_PHIEU_NHAP", "MAPN") if receipt else ("CHI_TIET_PHIEU_XUAT", "MAPX")
        priced = rows(conn, f"""
            UPDATE d SET GIANIEMYET=p.dongia OUTPUT inserted.MACTSP
            FROM dbo.{table} d JOIN OPENJSON(?)
            WITH (mactsp nvarchar(10), dongia bigint) p ON p.mactsp=d.MACTSP
            WHERE d.{key}=?""", json.dumps(document,ensure_ascii=False),document_id)
        if len(priced) != len(document):
            raise ValueError("Chưa ghi nhận đủ đơn giá cho các dòng phiếu kho.")
        return {"id": document_id, "replayed": False}


def lookup_code(conn, cursor, table, key, name_field, label, prefix):
    query = f"SELECT {key} AS Code FROM dbo.{table} WITH (UPDLOCK,HOLDLOCK) WHERE {name_field}=?"
    found = rows(conn, query, label)
    if found:
        return found[0]["code"]
    code = next_code(cursor, prefix)
    cursor.execute(f"INSERT dbo.{table}({key},{name_field}) VALUES(?,?)", code, label)
    return code


def safe_image(raw):
    if raw:
        url = urlsplit(raw)
        if url.scheme not in {"http", "https"} or not url.hostname or url.username or url.password:
            raise ValueError("Ảnh mới cần đường dẫn HTTPS hoặc HTTP hợp lệ.")
    return raw


def uploaded_photo(data):
    value = core.string(data, "uploadedPhoto", maxlen=360000)
    header, _, encoded = value.partition(",")
    if header != "data:image/webp;base64":
        raise ValueError("Định dạng ảnh sản phẩm không hợp lệ.")
    photo = base64.b64decode(encoded, validate=True)
    if (len(photo) < 20 or photo[:4] != b"RIFF" or photo[8:12] != b"WEBP"
            or photo[12:16] not in (b"VP8 ", b"VP8L", b"VP8X")
            or int.from_bytes(photo[4:8], "little") + 8 != len(photo)):
        raise ValueError("Ảnh sản phẩm bị lỗi.")
    return photo


@app.get("/online-api/product-photo/<code>")
@core.login_required
def online_product_photo(code):
    with closing(db.connect()) as conn:
        found = conn.cursor().execute("SELECT ANHTAI FROM dbo.SAN_PHAM WHERE MASP=?", code).fetchone()
    if not found or not found[0]:
        return "", 404
    return Response(bytes(found[0]), mimetype="image/webp",
                    headers={"Cache-Control":"private, no-cache","X-Content-Type-Options":"nosniff"})


@app.post("/online-api/product")
@core.manager_required
def online_product():
    data = core.payload()
    code = core.string(data, "code", required=False, maxlen=10)
    model = core.string(data, "modelCode", required=False, maxlen=10)
    raw_colors = data.get("colors", [data.get("color")])
    if not isinstance(raw_colors, list) or not 1 <= len(raw_colors) <= 30 or (code and len(raw_colors) != 1):
        raise ValueError("Chọn từ 1 đến 30 màu cho mẫu sản phẩm.")
    colors = [core.string({"color": value}, "color", maxlen=80) for value in raw_colors]
    if len({color.casefold() for color in colors}) != len(colors):
        raise ValueError("Màu bị trùng.")
    color = colors[0]
    raw_sizes = data.get("sizes")
    if raw_sizes is None:
        raw_sizes = [data.get("size")]
    if not isinstance(raw_sizes, list) or not 1 <= len(raw_sizes) <= 30 or (code and len(raw_sizes) != 1):
        raise ValueError("Chọn từ 1 đến 30 kích cỡ khi tạo sản phẩm.")
    sizes = [core.string({"size": raw}, "size", maxlen=40) for raw in raw_sizes]
    if len({size.casefold() for size in sizes}) != len(sizes):
        raise ValueError("Kích cỡ bị trùng.")
    with write_connection() as (conn, cursor):
        lock_request(conn, "catalog")
        current = []
        if code:
            current = rows(conn, """
                SELECT v.MASP,v.MAMS,v.MAKC,m.TENMS,k.TENKC
                FROM dbo.CHI_TIET_SAN_PHAM v WITH (UPDLOCK,HOLDLOCK)
                JOIN dbo.MAU_SAC m ON m.MAMS=v.MAMS JOIN dbo.KICH_CO k ON k.MAKC=v.MAKC
                WHERE v.MACTSP=?""", code)
            if not current:
                raise ValueError("Không tìm thấy biến thể cần sửa.")
            current = current[0]
            model = current["masp"]
        previous = rows(conn, """SELECT MASP,GIABAN,ANHSP,LOAISP,DVT FROM dbo.SAN_PHAM WITH (UPDLOCK,HOLDLOCK)
                                  WHERE MASP=?""", model) if model else []
        if model and not previous:
            raise ValueError("Mẫu gốc không tồn tại.")

        if not model or code or data.get("updateModelDetails") is True:
            category = core.string(data, "category", maxlen=80)
            name = core.string(data, "name", maxlen=160)
            unit = core.string(data, "unit", required=False, maxlen=30) or (previous[0]["dvt"] if previous else "Chiếc")
            price = core.amount(data, "price")
            if price % 1000 and (not previous or price != previous[0]["giaban"]):
                raise ValueError("Nhập giá bán theo nghìn đồng, ví dụ 191.000 đ.")
            image = (core.string(data, "image", required=False, maxlen=500) if "image" in data
                     else previous[0]["anhsp"] if previous else None)
            if not previous or image != previous[0]["anhsp"]:
                safe_image(image)
            if previous:
                if price != previous[0]["giaban"] and rows(conn, """
                    SELECT TOP (1) 1 AS HopLe FROM dbo.CHI_TIET_SAN_PHAM v
                    WHERE v.MASP=? AND (
                      EXISTS(SELECT 1 FROM dbo.CHI_TIET_HOA_DON d WHERE d.MACTSP=v.MACTSP)
                      OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_DOI_HANG d WHERE d.MACTSP_MOI=v.MACTSP)
                    )""", model):
                    raise ValueError("Giữ giá niêm yết của mẫu đã dùng trên chứng từ để bảo toàn số tiền lịch sử.")
                cursor.execute("UPDATE dbo.SAN_PHAM SET TENSP=?,LOAISP=?,GIABAN=?,DVT=?,ANHSP=? WHERE MASP=?",
                               name, category, price, unit, image, model)
            else:
                model = next_code(cursor, "SP")
                cursor.execute("INSERT dbo.SAN_PHAM(MASP,TENSP,LOAISP,GIABAN,DVT,ANHSP) VALUES(?,?,?,?,?,?)",
                               model, name, category, price, unit, image)

        if "uploadedPhoto" in data:
            cursor.execute("UPDATE dbo.SAN_PHAM SET ANHTAI=? WHERE MASP=?", uploaded_photo(data), model)
        if current and (current["tenms"], current["tenkc"]) != (color, sizes[0]):
            if rows(conn, """
                SELECT SLTON FROM dbo.CHI_TIET_SAN_PHAM v WHERE v.MACTSP=? AND (
                  v.SLTON<>0
                  OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_HOA_DON d WHERE d.MACTSP=v.MACTSP)
                  OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_DOI_HANG d WHERE d.MACTSP_MOI=v.MACTSP)
                  OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_PHIEU_NHAP d WHERE d.MACTSP=v.MACTSP)
                  OR EXISTS(SELECT 1 FROM dbo.CHI_TIET_PHIEU_XUAT d WHERE d.MACTSP=v.MACTSP)
                )""", code):
                raise ValueError("Biến thể đã có tồn hoặc chứng từ. Hãy tạo biến thể mới cho màu hoặc kích cỡ khác.")
        codes = []
        for color in colors:
            for size in sizes:
                if current and (current["tenms"], current["tenkc"]) == (color, size):
                    codes.append(code)
                    continue
                color_code = lookup_code(conn, cursor, "MAU_SAC", "MAMS", "TENMS", color, "MS")
                size_code = lookup_code(conn, cursor, "KICH_CO", "MAKC", "TENKC", size, "KC")
                if rows(conn, """
                    SELECT MACTSP FROM dbo.CHI_TIET_SAN_PHAM
                    WHERE MASP=? AND MAMS=? AND MAKC=? AND MACTSP<>?""",
                        model, color_code, size_code, code or ""):
                    raise ValueError("Mẫu đã có biến thể màu và kích cỡ này.")
                if code:
                    cursor.execute("UPDATE dbo.CHI_TIET_SAN_PHAM SET MAMS=?,MAKC=? WHERE MACTSP=?", color_code, size_code, code)
                    codes.append(code)
                else:
                    variant_code = next_code(cursor, "BT")
                    cursor.execute("INSERT dbo.CHI_TIET_SAN_PHAM(MACTSP,MASP,MAMS,MAKC) VALUES(?,?,?,?)",
                                   variant_code, model, color_code, size_code)
                    codes.append(variant_code)
    return jsonify(id=codes[0], ids=codes)


def promotion_details(data):
    items = data.get("details")
    if not isinstance(items, list) or not 1 <= len(items) <= 200:
        raise ValueError("Chọn ít nhất một mẫu sản phẩm.")
    details = {}
    for row in items:
        if not isinstance(row, dict):
            raise ValueError("Dòng khuyến mãi không hợp lệ.")
        product_code = core.string(row, "productCode", maxlen=10).upper()
        raw_percent = str(row.get("percent", "")).strip()
        if not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,2})?", raw_percent):
            raise ValueError("Tỷ lệ giảm cần từ 0 đến 100 với tối đa hai chữ số thập phân.")
        percent = Decimal(raw_percent)
        if not 0 <= percent <= 100 or product_code in details:
            raise ValueError("Tỷ lệ giảm ngoài khoảng 0–100 hoặc mẫu bị trùng.")
        details[product_code] = percent
    return details


@app.post("/online-api/promotion")
@core.manager_required
def online_promotion():
    data = core.payload()
    code = core.string(data, "id", required=False, maxlen=10)
    name = core.string(data, "name", maxlen=160)
    start = str(core.date_ymd(core.string(data, "startDate", maxlen=10)))
    end = str(core.date_ymd(core.string(data, "endDate", maxlen=10)))
    if start > end:
        raise ValueError("Ngày kết thúc phải từ ngày bắt đầu trở đi.")
    details = promotion_details(data)
    with write_connection() as (conn, cursor):
        lock_request(conn, "promotion")
        if code:
            existing = rows(conn, """SELECT NGAYBD,NGAYKT FROM dbo.KHUYEN_MAI WITH (UPDLOCK,HOLDLOCK)
                                      WHERE MAKM=?""", code)
            if not existing:
                raise ValueError("Không tìm thấy chương trình khuyến mãi.")
            used = rows(conn, "SELECT TOP (1) MACTHD FROM dbo.CHI_TIET_HOA_DON WITH (UPDLOCK,HOLDLOCK) WHERE MAKM=?", code)
            if used:
                original = {row["masp"]: Decimal(str(row["tylegiam"])) for row in rows(conn, """
                    SELECT MASP,TYLEGIAM FROM dbo.CHI_TIET_KHUYEN_MAI WHERE MAKM=?""", code)}
                if original != details or (existing[0]["ngaybd"], existing[0]["ngaykt"]) != (start, end):
                    raise ValueError("Chương trình đã dùng trên hóa đơn. Hãy tạo mức giảm mới để giữ đúng số tiền cũ.")
                cursor.execute("UPDATE dbo.KHUYEN_MAI SET TENKM=? WHERE MAKM=?", name, code)
                return jsonify(id=code)
            cursor.execute("UPDATE dbo.KHUYEN_MAI SET TENKM=?,NGAYBD=?,NGAYKT=? WHERE MAKM=?", name, start, end, code)
            cursor.execute("DELETE dbo.CHI_TIET_KHUYEN_MAI WHERE MAKM=?", code)
        else:
            code = next_code(cursor, "KM")
            cursor.execute("INSERT dbo.KHUYEN_MAI(MAKM,TENKM,NGAYBD,NGAYKT) VALUES(?,?,?,?)", code, name, start, end)
        for product_code, percent in details.items():
            if not rows(conn, "SELECT MASP FROM dbo.SAN_PHAM WHERE MASP=?", product_code):
                raise ValueError(f"Mẫu sản phẩm {product_code} không tồn tại.")
            cursor.execute("INSERT dbo.CHI_TIET_KHUYEN_MAI(MAKM,MASP,TYLEGIAM) VALUES(?,?,?)", code, product_code, percent)
    return jsonify(id=code)


@app.delete("/online-api/promotion/<code>")
@core.manager_required
def delete_promotion(code):
    if not code.strip() or len(code) > 40:
        return core.fail("Mã chương trình không hợp lệ.", 400)
    with write_connection() as (conn, cursor):
        lock_request(conn, "promotion")
        if not rows(conn, "SELECT MAKM FROM dbo.KHUYEN_MAI WITH (XLOCK,HOLDLOCK) WHERE MAKM=?", code):
            return core.fail("Không tìm thấy chương trình khuyến mãi.", 404)
        if rows(conn, "SELECT TOP (1) MACTHD FROM dbo.CHI_TIET_HOA_DON WHERE MAKM=?", code):
            return core.fail("Khuyến mãi đã dùng trên hóa đơn và cần giữ để đối chiếu.", 409)
        cursor.execute("DELETE dbo.CHI_TIET_KHUYEN_MAI WHERE MAKM=?", code)
        cursor.execute("DELETE dbo.KHUYEN_MAI WHERE MAKM=?", code)
    return jsonify(id=code)


def sale_key(conn, number):
    found = rows(conn, """
        SELECT MAHD FROM dbo.HOA_DON WHERE SOHOADON=TRY_CONVERT(bigint,?) OR MAHD=?
    """, number, number)
    if not found:
        raise ValueError("Không tìm thấy hóa đơn.")
    return found[0]["mahd"]


def exchange_number(conn, code):
    number=rows(conn,"SELECT SOPHIEUDOI FROM dbo.PHIEU_DOI_HANG WHERE MAPDH=?",code)[0]["sophieudoi"]
    return "PDH"+str(number).zfill(5)


def sale_number(conn, code):
    return str(rows(conn, "SELECT SOHOADON FROM dbo.HOA_DON WHERE MAHD=?", code)[0]["sohoadon"])


@app.post("/online-api/invoice/customer")
@core.manager_required
def invoice_customer():
    data = core.payload()
    code = core.string(data, "id", maxlen=10)
    with write_connection() as (conn, cursor):
        customer = save_customer(conn, customer_input(conn, data))
        cursor.execute("UPDATE dbo.HOA_DON SET MAKH=TRY_CONVERT(bigint,?) WHERE MAHD=? AND TRANGTHAI=N'HOAN_TAT'",
                       customer["customerId"] or None, sale_key(conn, code))
        if cursor.rowcount != 1:
            raise ValueError("Không tìm thấy hóa đơn đã hoàn tất.")
    return jsonify(id=code)


def correction_document(conn, code, *, lock=False):
    found = rows(conn, "SELECT MACA FROM dbo.HOA_DON WHERE MAHD=? AND TRANGTHAI=N'HOAN_TAT'", code)
    if not found:
        raise ValueError("Không tìm thấy hóa đơn bán đã thanh toán.")
    hint = "WITH (UPDLOCK,HOLDLOCK)" if lock else ""
    shift_code = found[0]["maca"]
    shift = None
    if shift_code is not None:
        matching_shifts = rows(conn, f"""
            SELECT MACA,GIOCHOT,TIENMATTHUCTE,TIENCKTHUCTE FROM dbo.CA_LAM_VIEC {hint} WHERE MACA=?
        """, shift_code)
        if not matching_shifts:
            raise ValueError("Không tìm thấy ca làm của hóa đơn.")
        shift = matching_shifts[0]
    heads = rows(conn, f"""
        SELECT h.THOIGIANLAP,k.TENKH,h.PTTT,h.TIENKHACHDUA,h.NHATKYDIEUCHINH,h.DIEUCHINHTIENMAT,h.MAKH,k.SDT AS SDTKH
        FROM dbo.HOA_DON h {hint} LEFT JOIN dbo.KHACH_HANG k ON k.MAKH=h.MAKH
        WHERE h.MAHD=? AND h.TRANGTHAI=N'HOAN_TAT'
          AND (h.MACA=? OR (h.MACA IS NULL AND ? IS NULL))
    """, code, shift_code, shift_code)
    if not heads:
        raise ValueError("Hóa đơn vừa thay đổi. Hãy mở lại để chỉnh sửa.")
    head = heads[0]
    lines = rows(conn, SALE_LINES + " WHERE MAHD=? ORDER BY MACTHD", code)
    linked = bool(rows(conn, "SELECT TOP (1) MAPDH FROM dbo.PHIEU_DOI_HANG WHERE MAHD=?", code))
    distinct = len({line["mactsp"] for line in lines}) == len(lines)
    note = ("Hóa đơn đã có phiếu đổi trả. Các mặt hàng được giữ theo hóa đơn gốc." if linked else
            "Các dòng trùng mã được giữ theo hóa đơn gốc." if not distinct else "")
    closed_shift = None
    if shift and shift["giochot"]:
        closed_shift = {**reconciliation_totals(conn, shift["maca"]), "closedAt": timestamp(shift["giochot"]),
                        "cashActual": shift["tienmatthucte"], "bankActual": shift["tienckthucte"]}
    revision = sha256(json.dumps([head, lines, linked, shift_code, closed_shift], sort_keys=True).encode()).hexdigest()
    return head, lines, shift, {"revision": revision, "canChangeItems": not linked and distinct,
                                "closedShift": closed_shift, "note": note}


def correction_quote(conn, data, head, original, access):
    method = METHODS.get(data.get("method"))
    if method is None:
        raise ValueError("Chọn phương thức thanh toán.")
    customer = customer_input(conn, data)
    buyer = customer["customerName"]
    legacy = head["dieuchinhtienmat"] is None
    detail = {}
    if data.get("lines") is None:
        items = [item(r["mactsp"], r["tensp"], r["tenkc"], r["soluong"], r["dongiathuctra"]) for r in original]
    else:
        if not access["canChangeItems"]:
            raise ValueError(access["note"])
        previous = {line["mactsp"]: line for line in original}
        variants = {row["mactsp"]: row for row in rows(conn, VARIANTS)}
        promos = sale_promotions(conn, head["thoigianlap"][:10])
        items = []
        for code, (size, qty) in request_lines(data, "lines").items():
            variant = select_variant(variants, code, size)
            old = previous.get(code)
            available = variant["slton"] + (old["soluong"] if old else 0)
            if qty > available:
                raise ValueError(f"{code} chỉ có thể ghi tối đa {available} chiếc trên hóa đơn này.")
            promo = promos.get(variant["masp"]) or {}
            price = old["dongiathuctra"] if old else sale_price(variant, promo, legacy=legacy)
            detail[code] = (qty, old["makm"] if old else promo.get("makm"), price)
            items.append(item(code, variant["tensp"], size, qty, price))
    result = {"items": items, **sale_totals(items, method, legacy=legacy),
              **customer}
    if closed := access["closedShift"]:
        old_total = sum(r["thanhtien"] for r in original) + (head["dieuchinhtienmat"] or 0)
        closing = dict(closed)
        for key, payment in (("cash", "TIEN_MAT"), ("bank", "CHUYEN_KHOAN")):
            closing[key] += (result["total"] if method == payment else 0) - (old_total if head["pttt"] == payment else 0)
        result["closing"] = closing
    return result, detail, method, buyer


def apply_line_correction(cursor, code, previous, detail):
    old = {row["mactsp"]: row for row in previous}
    deltas = []
    for product_code in sorted(old.keys() | detail.keys()):
        row = old.get(product_code)
        qty, promo, price = detail.get(product_code, (0, None, None))
        delta = (row["soluong"] if row else 0) - qty
        if delta:
            deltas.append({"code": product_code, "qty": delta})
        if row and not qty:
            cursor.execute("DELETE dbo.CHI_TIET_HOA_DON WHERE MACTHD=?", row["macthd"])
        elif row and delta:
            cursor.execute("UPDATE dbo.CHI_TIET_HOA_DON SET SOLUONG=? WHERE MACTHD=?", qty, row["macthd"])
        elif row is None:
            cursor.execute("""
                INSERT dbo.CHI_TIET_HOA_DON(MACTHD,MAHD,MACTSP,MAKM,SOLUONG,DONGIABANTHUCTE) VALUES(?,?,?,?,?,?)
            """, next_code(cursor, "CTH"), code, product_code, promo, qty, price)
    if not deltas:
        return
    cursor.execute("""
        UPDATE b SET SLTON=b.SLTON+d.qty
        FROM dbo.CHI_TIET_SAN_PHAM b JOIN OPENJSON(?)
        WITH (code nvarchar(10) '$.code',qty int '$.qty') d ON b.MACTSP=d.code
        WHERE b.SLTON+d.qty>=0
    """, json.dumps(deltas))
    if cursor.rowcount != len(deltas):
        raise ValueError("Tồn kho vừa thay đổi. Hãy kiểm tra lại số lượng.")


@app.get("/online-api/invoice/<code>/correction")
@core.manager_required
def get_invoice_correction(code):
    with closing(db.connect()) as conn:
        check_database(conn)
        head, original, _, access = correction_document(conn, sale_key(conn, code))
        history = json.loads(head["nhatkydieuchinh"] or "[]")
        return jsonify(**access, invoice={"customerName": head["tenkh"] or "Khách lẻ",
                                        "customerId": str(head["makh"] or ""), "customerPhone": head["sdtkh"] or "",
                                        "method": next(label for label, method in METHODS.items() if method == head["pttt"]),
                                        "cashReceived": head["tienkhachdua"], "items": [sale_item(row) for row in original]},
                       history=[{key: entry[key] for key in ("at", "actorName", "reason")} for entry in history])


def save_closed_correction(conn, cursor, code, shift, head, original, before, result, buyer, method, cash, actual, reason):
    user = session["user"]
    closing = result["closing"]
    history = json.loads(head["nhatkydieuchinh"] or "[]")
    history.insert(0, {
        "at": timestamp(require_database(conn)["baygio"]), "actor": user["manv"],
        "actorName": user.get("tennv") or user["manv"], "reason": reason,
        "before": {"method": head["pttt"], "cashReceived": head["tienkhachdua"],
                   "buyer": head["tenkh"], "customerId": head["makh"], "customerPhone": head["sdtkh"],
                   "cashAdjustment": head["dieuchinhtienmat"],
                   "total": sum(row["thanhtien"] for row in original) + (head["dieuchinhtienmat"] or 0),
                   "items": [{"code": row["mactsp"], "qty": row["soluong"], "paid": row["dongiathuctra"]} for row in original],
                   "closing": before},
        "after": {"method": method, "cashReceived": cash, "buyer": buyer, "total": result["total"],
                  "cashAdjustment": result["cashAdjustment"],
                  "customerId": result["customerId"], "customerPhone": result["customerPhone"],
                  "items": [{"code": row["code"], "qty": row["qty"], "paid": row["unitPrice"]} for row in result["items"]],
                  "closing": {**closing, **actual}},
    })
    cursor.execute("EXEC sys.sp_set_session_context @key=N'ATINO_HOA_DON_DIEU_CHINH', @value=?", user["manv"])
    try:
        cursor.execute("""
            UPDATE dbo.HOA_DON SET MAKH=TRY_CONVERT(bigint,?),PTTT=?,TIENKHACHDUA=?,
                                   DIEUCHINHTIENMAT=?,NHATKYDIEUCHINH=?
            WHERE MAHD=?
        """, result["customerId"] or None, method, cash, result["cashAdjustment"],
             json.dumps(history, ensure_ascii=False), code)
        if cursor.rowcount != 1:
            raise ValueError("Hóa đơn đã thay đổi. Hãy mở lại hóa đơn.")
    finally:
        cursor.execute("EXEC sys.sp_set_session_context @key=N'ATINO_HOA_DON_DIEU_CHINH', @value=NULL")
    cursor.execute("""
        UPDATE dbo.CA_LAM_VIEC SET TIENMATTHUCTE=?,TIENCKTHUCTE=? WHERE MACA=? AND GIOCHOT=?
    """, actual["cashActual"], actual["bankActual"], shift["maca"], shift["giochot"])
    if cursor.rowcount != 1 or reconciliation_totals(conn, shift["maca"]) != {key: closing[key] for key in ("cash", "bank")}:
        raise ValueError("Số liệu chốt ca không khớp. Hãy đối chiếu lại.")


def void_invoice_quote(head, original, access):
    if not access["canChangeItems"]:
        raise ValueError(access["note"])
    previous_total = sum(row["thanhtien"] for row in original) + (head["dieuchinhtienmat"] or 0)
    result = {"void": True, "total": 0, "previousTotal": previous_total,
              "quantity": sum(row["soluong"] for row in original)}
    if before := access["closedShift"]:
        closing = dict(before)
        key = "cash" if head["pttt"] == "TIEN_MAT" else "bank"
        closing[key] -= previous_total
        result["closing"] = closing
    return result


def save_void_invoice(conn, cursor, code, shift, head, access, result, data):
    reason = core.string(data, "reason", maxlen=400)
    actual = None
    if access["closedShift"]:
        actual = {"cashActual": core.amount(data, "shiftCashActual"), "bankActual": core.amount(data, "shiftBankActual")}
    user = session["user"]
    history = json.loads(head["nhatkydieuchinh"] or "[]")
    history.insert(0, {
        "action": "void", "at": timestamp(require_database(conn)["baygio"]), "actor": user["manv"],
        "actorName": user.get("tennv") or user["manv"], "reason": reason,
        "before": {"total": result["previousTotal"], "closing": access["closedShift"]},
        "after": {"total": 0, "closing": {**result["closing"], **actual} if actual is not None else None},
    })
    cursor.execute("EXEC sys.sp_set_session_context @key=N'ATINO_HOA_DON_HUY', @value=?", user["manv"])
    try:
        cursor.execute(
            "UPDATE dbo.HOA_DON SET TRANGTHAI=N'HUY',NHATKYDIEUCHINH=? WHERE MAHD=? AND TRANGTHAI=N'HOAN_TAT'",
            json.dumps(history, ensure_ascii=False), code)
        if cursor.rowcount != 1:
            raise ValueError("Hóa đơn vừa thay đổi. Hãy mở lại để kiểm tra.")
    finally:
        cursor.execute("EXEC sys.sp_set_session_context @key=N'ATINO_HOA_DON_HUY', @value=NULL")
    if actual is not None:
        cursor.execute("""
            UPDATE dbo.CA_LAM_VIEC SET TIENMATTHUCTE=?,TIENCKTHUCTE=? WHERE MACA=? AND GIOCHOT=?
        """, actual["cashActual"], actual["bankActual"], shift["maca"], shift["giochot"])
        if cursor.rowcount != 1 or reconciliation_totals(conn, shift["maca"]) != {key: result["closing"][key] for key in ("cash", "bank")}:
            raise ValueError("Số liệu chốt ca không khớp. Hãy đối chiếu lại.")


@app.post("/online-api/invoice/<code>/correction/<action>")
@core.manager_required
def invoice_correction(code, action):
    if action not in {"quote", "save"}:
        return core.fail("Thao tác không hỗ trợ.", 404)
    data = core.payload()
    voiding = data.get("lines") == []
    if action == "quote":
        with closing(db.connect()) as conn:
            check_database(conn)
            head, original, _, access = correction_document(conn, sale_key(conn, code))
            if access["revision"] != data.get("revision"):
                return core.fail("Hóa đơn hoặc ca làm đã thay đổi. Hãy mở lại hóa đơn.", 409)
            if voiding:
                return jsonify(void_invoice_quote(head, original, access))
            if access["closedShift"]:
                core.string(data, "reason", maxlen=400)
            result, _, _, _ = correction_quote(conn, data, head, original, access)
            return jsonify(result)
    expected = core.amount(data, "expectedTotal")
    with write_connection() as (conn, cursor):
        key = sale_key(conn, code)
        head, original, shift, access = correction_document(conn, key, lock=True)
        if access["revision"] != data.get("revision"):
            return core.fail("Hóa đơn hoặc ca làm đã thay đổi. Hãy mở lại hóa đơn.", 409)
        if voiding:
            if data.get("confirmVoid") is not True or expected != 0:
                return core.fail("Hãy kiểm tra và xác nhận hủy hóa đơn.", 400)
            result = void_invoice_quote(head, original, access)
            save_void_invoice(conn, cursor, key, shift, head, access, result, data)
            return jsonify(id=code, total=0, voided=True)
        result, detail, method, buyer = correction_quote(conn, data, head, original, access)
        if expected != result["total"]:
            return core.fail("Số tiền vừa thay đổi. Hãy kiểm tra lại hóa đơn.", 409)
        customer = save_customer(conn, result)
        result.update({key: customer[key] for key in ("customerId", "customerName", "customerPhone")})
        buyer = result["customerName"]
        cash = None
        if method == "TIEN_MAT":
            cash = core.amount(data, "cashReceived")
            if cash < expected:
                return core.fail("Tiền khách đưa chưa đủ.", 400)
        elif expected and data.get("transferConfirmed") is not True:
            return core.fail("Hãy xác nhận đã nhận đủ tiền chuyển khoản.", 400)
        actual = None
        if access["closedShift"]:
            reason = core.string(data, "reason", maxlen=400)
            actual = {"cashActual": core.amount(data, "shiftCashActual"), "bankActual": core.amount(data, "shiftBankActual")}
        if detail:
            apply_line_correction(cursor, key, original, detail)
        if actual is None:
            cursor.execute(
                "UPDATE dbo.HOA_DON SET MAKH=TRY_CONVERT(bigint,?),PTTT=?,TIENKHACHDUA=?,DIEUCHINHTIENMAT=? WHERE MAHD=?",
                result["customerId"] or None, method, cash, result["cashAdjustment"], key)
            if cursor.rowcount != 1:
                raise ValueError("Hóa đơn đã thay đổi. Hãy mở lại hóa đơn.")
        else:
            save_closed_correction(conn, cursor, key, shift, head, original, access["closedShift"],
                                   result, buyer, method, cash, actual, reason)
    return jsonify(id=code, total=expected)


@app.post("/online-api/invoices/<code>/print")
@core.login_required
def online_print_invoice(code):
    with closing(db.connect()) as conn:
        check_database(conn)
        state = snapshot(conn)
        sale = next((doc for doc in state["movements"] if doc["type"] == "sale" and code in (doc["id"], doc["legacyId"])), None)
        if not sale or (state["user"]["role"] != "manager" and sale["employeeId"] != state["user"]["code"]):
            return core.fail("Không tìm thấy hóa đơn bán.", 404)
        sale["lastPrintedAt"] = timestamp(require_database(conn)["baygio"])
    return jsonify(state=state)


def own_account(conn):
    result = rows(conn, """
        SELECT MANV,TENNV,TENDANGNHAP,VAITRO,SDT,DIACHI FROM dbo.NHAN_VIEN WHERE MANV=?
    """, session["user"]["manv"])
    if not result:
        raise ValueError("Không tìm thấy tài khoản đang đăng nhập.")
    person = result[0]
    return {**user_view(person), "phone": person["sdt"] or "", "address": person["diachi"] or ""}


@app.get("/online-api/account")
@core.login_required
def online_account():
    with closing(db.connect()) as conn:
        check_database(conn)
        return jsonify(profile=own_account(conn))


@app.patch("/online-api/account/profile")
@core.login_required
def online_account_profile():
    data = core.payload()
    name = core.string(data, "name", maxlen=120)
    phone = core.string(data, "phone", required=False, maxlen=25)
    address = core.string(data, "address", required=False, maxlen=250)
    with write_connection() as (conn, cursor):
        cursor.execute("UPDATE dbo.NHAN_VIEN SET TENNV=?,SDT=?,DIACHI=? WHERE MANV=?",
                       name, phone, address, session["user"]["manv"])
        profile = own_account(conn)
    session["user"] = {**session["user"], "tennv": profile["name"]}
    return jsonify(profile=profile)


@app.post("/online-api/account/password")
@core.login_required
def online_account_password():
    data = core.payload()
    current, new = data.get("password"), data.get("newPassword")
    if not isinstance(new, str) or not 8 <= len(new) <= 256:
        return core.fail("Mật khẩu mới cần từ 8 đến 256 ký tự.", 400)
    if not isinstance(current, str) or not 1 <= len(current) <= 256:
        return core.fail("Nhập mật khẩu hiện tại.", 400)
    who = session["user"]["manv"]
    with closing(db.connect()) as conn:
        check_database(conn)
        found = rows(conn, "SELECT MATKHAUHASH FROM dbo.NHAN_VIEN WHERE MANV=?", who)
    if not found or not check_password_hash(found[0]["matkhauhash"], current):
        return core.fail("Mật khẩu hiện tại chưa đúng.", 400)
    new_hash = generate_password_hash(new)
    with write_connection() as (_, cursor):
        cursor.execute("""
            UPDATE dbo.NHAN_VIEN SET MATKHAUHASH=? WHERE MANV=? AND MATKHAUHASH=?
        """, new_hash, who, found[0]["matkhauhash"])
        if cursor.rowcount != 1:
            return core.fail("Mật khẩu vừa thay đổi. Hãy thử lại.", 409)
    return jsonify(ok=True)


@app.get("/online-api/session")
def online_session():
    with closing(db.connect()) as conn:
        check_database(conn)
    return jsonify(database=DATABASE, user=user_view(session["user"]) if session.get("user") else None,
                   csrf_token=session.get("csrf_token"))


@app.post("/online-api/login")
def online_login():
    result = core.login()
    if isinstance(result, tuple):
        return result
    data = result.get_json()
    return jsonify(user=user_view(data["user"]), csrf_token=data["csrf_token"])


@app.get("/online-api/state")
@core.login_required
def online_state():
    with closing(db.connect()) as conn:
        check_database(conn)
        return jsonify(snapshot(conn))


@app.get("/online-api/catalog")
@core.login_required
def online_catalog():
    with closing(db.connect()) as conn:
        check_database(conn)
        return jsonify(catalog(conn))


@app.get("/online-api/invoice/<code>")
@core.login_required
def online_invoice(code):
    with closing(db.connect()) as conn:
        head, sold = invoice_rows(conn, code.upper())
        return jsonify(id=str(head["sohoadon"]), when=timestamp(head["thoigianlap"]),
                       items=[dict(sale_item(row), available=row["available"]) for row in sold])


@app.post("/online-api/roster")
@core.manager_required
def online_roster():
    data = core.payload()
    date = str(core.date_ymd(core.string(data, "date", maxlen=10)))
    changes = data.get("changes")
    if not isinstance(changes, list) or len(changes) > 100:
        raise ValueError("Danh sách phân ca không hợp lệ.")
    with closing(db.connect()) as conn:
        cursor = conn.cursor()
        cursor.execute("BEGIN TRANSACTION")
        try:
            check_database(conn)
            for change in changes:
                if not isinstance(change, dict) or not isinstance(change.get("working"), bool):
                    raise ValueError("Phân công không hợp lệ.")
                slot = core.string(change, "slot", maxlen=15)
                kind = next((k for k, v in SLOTS.items() if v[0] == slot), None)
                if not kind:
                    raise ValueError("Loại ca không hợp lệ.")
                employee = core.string(change, "code", maxlen=10)
                found = rows(conn, """
                    SELECT MACA,GIOCHOT FROM dbo.CA_LAM_VIEC WITH (UPDLOCK,HOLDLOCK)
                    WHERE NGAYLAM=? AND LOAICA=?""", date, kind)
                if found and found[0]["giochot"]:
                    raise ValueError("Ca đã chốt. Không thể sửa phân công.")
                if not found and not change["working"]:
                    continue
                code = found[0]["maca"] if found else next_code(cursor, "CA")
                if not found:
                    cursor.execute("INSERT dbo.CA_LAM_VIEC(MACA,NGAYLAM,LOAICA) VALUES(?,?,?)", code, date, kind)
                if change["working"]:
                    cursor.execute("""IF NOT EXISTS(SELECT 1 FROM dbo.LAM_CA WHERE MANV=? AND MACA=?)
                        INSERT dbo.LAM_CA(MANV,MACA) VALUES(?,?)""", employee, code, employee, code)
                else:
                    cursor.execute("DELETE dbo.LAM_CA WHERE MANV=? AND MACA=?", employee, code)
            cursor.execute("COMMIT TRANSACTION")
        except Exception:
            cursor.execute("IF XACT_STATE()<>0 ROLLBACK TRANSACTION")
            raise
    return jsonify(ok=True)


def reconciliation_shift(conn, data, *, for_update=False):
    date = str(core.date_ymd(data.get("date")))
    slot = data.get("slot")
    kind = next((kind for kind, info in SLOTS.items() if info[0] == slot), None)
    if kind is None:
        raise ValueError("Loại ca không hợp lệ.")
    hint = "WITH (UPDLOCK,HOLDLOCK)" if for_update else ""
    shift = rows(conn, f"""
        SELECT MACA,GIOCHOT,TIENMATTHUCTE,TIENCKTHUCTE
        FROM dbo.CA_LAM_VIEC {hint} WHERE NGAYLAM=? AND LOAICA=?
    """, date, kind)
    return shift[0] if shift else None


def reconciliation_totals(conn, code):
    return rows(conn, """
        SELECT COALESCE(SUM(CASE WHEN PTTT=N'TIEN_MAT' THEN TONGTIEN END),0) AS cash,
               COALESCE(SUM(CASE WHEN PTTT=N'CHUYEN_KHOAN' THEN TONGTIEN END),0) AS bank
        FROM dbo.VW_QUAN_LY WHERE MACA=? AND TRANGTHAI=N'HOAN_TAT'
    """, code)[0]


@app.get("/online-api/shift/summary")
@core.manager_required
def online_shift_summary():
    with closing(db.connect()) as conn:
        check_database(conn)
        shift = reconciliation_shift(conn, request.args)
        if shift is None:
            return core.fail("Chưa có ca làm này. Hãy phân ca trước khi đối chiếu.", 404)
        totals = reconciliation_totals(conn, shift["maca"])
        saved = None
        if shift["giochot"]:
            saved = {**totals, "closedAt": timestamp(shift["giochot"]),
                     "cashActual": shift["tienmatthucte"], "bankActual": shift["tienckthucte"]}
        return jsonify(id=shift["maca"], closing=saved, **totals)


@app.post("/online-api/shift/close")
@core.manager_required
def online_shift_close():
    data = core.payload()
    expected = {key: core.amount(data, key) for key in ("cash", "bank")}
    cash = core.amount(data, "cashActual")
    bank = core.amount(data, "bankActual")
    changed = "Số tiền trên hệ thống đã thay đổi. Vui lòng đối chiếu lại."
    with write_connection() as (conn, _):
        shift = reconciliation_shift(conn, data, for_update=True)
        if shift is None or shift["maca"] != data.get("id"):
            return core.fail("Ca làm đã thay đổi. Vui lòng đối chiếu lại.", 409)
        if shift["giochot"]:
            return core.fail("Ca này đã chốt. Bấm Đối chiếu để xem số tiền đã lưu.", 409)
        if reconciliation_totals(conn, shift["maca"]) != expected:
            return core.fail(changed, 409)
        result = rows(conn, """
            EXEC dbo.SP_CHOT_CA @MANVQUANLY=?,@MACA=?,@TIENMATTHUCTE=?,@TIENCKTHUCTE=?
        """, session["user"]["manv"], shift["maca"], cash, bank)[0]
        if (result["tienmatdukien"], result["tienckdukien"]) != (expected["cash"], expected["bank"]):
            raise ValueError(changed)
    return jsonify(id=result["maca"], cashDifference=result["lechtienmat"],
                   bankDifference=result["lechchuyenkhoan"])


@app.post("/online-api/<kind>/<action>")
@core.login_required
def online_trade(kind, action):
    if kind not in {"sale", "exchange", "receipt", "dispatch"} or action not in {"quote", "save"}:
        return core.fail("Thao tác không hỗ trợ.", 404)
    data = core.payload()
    if kind in {"receipt", "dispatch"}:
        if action == "save":
            return jsonify(stock_trade(data, kind))
        with closing(db.connect()) as conn:
            check_database(conn)
            quote, _ = stock_quote(conn, data, kind)
            return jsonify(quote)
    if action == "save":
        return jsonify(trade(data, kind))
    with closing(db.connect()) as conn:
        quote, _ = (sales_quote if kind == "sale" else exchanges_quote)(conn, data)
        return jsonify(quote)


app.view_functions["index"] = lambda: send_from_directory(DIST, "index.html")


@app.get("/assets/<path:filename>")
def online_assets(filename):
    return send_from_directory(DIST / "assets", filename)


if __name__ == "__main__":
    if sys.platform == "win32":
        import socket
        from werkzeug.serving import BaseWSGIServer
        # Windows SO_REUSEADDR can allow old and new servers to share this port.
        # Reserve the listener exclusively so a second launch fails safely.
        BaseWSGIServer.allow_reuse_address = False
        _server_bind = BaseWSGIServer.server_bind
        def _exclusive_server_bind(self):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            return _server_bind(self)
        BaseWSGIServer.server_bind = _exclusive_server_bind
    app.run(host="127.0.0.1", port=5001, debug=False)

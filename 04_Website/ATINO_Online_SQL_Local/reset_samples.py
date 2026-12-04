"""Explicitly requested sample reset. Back up live first; preserve staff and customers."""
from pathlib import Path, PureWindowsPath
from datetime import datetime,timedelta
from collections import Counter
import sys,os,json
import server

LIVE='ATINO_TIEU_LUAN_17BANG'
QA='ATINO_QA_MODELS_20261204'
def run(q,sql,*args):
 q.execute(sql,*args)
 while q.nextset():pass
def counts(q):
 return tuple(q.execute('SELECT (SELECT COUNT(*) FROM SAN_PHAM),(SELECT COUNT(*) FROM CHI_TIET_SAN_PHAM),(SELECT COUNT(*) FROM HOA_DON),(SELECT COUNT(*) FROM PHIEU_DOI_HANG),(SELECT SUM(SLTON) FROM CHI_TIET_SAN_PHAM)').fetchone())
def backup(q):
 folder=q.execute("SELECT CONVERT(nvarchar(500),SERVERPROPERTY('InstanceDefaultBackupPath'))").fetchval()
 file=str(PureWindowsPath(folder)/('ATINO_truoc_10_mau_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.bak'))
 run(q,f'BACKUP DATABASE [{LIVE}] TO DISK=? WITH COPY_ONLY,CHECKSUM',file)
 run(q,'RESTORE VERIFYONLY FROM DISK=? WITH CHECKSUM',file)
 Path('verified_backup.txt').write_text(file,encoding='utf-8');print('Verified backup:',file,flush=True)
 return file
def prepare(q):
 file=backup(q)
 if q.execute('SELECT DB_ID(?)',QA).fetchval():raise RuntimeError('QA name already exists')
 folder=q.execute("SELECT CONVERT(nvarchar(500),SERVERPROPERTY('InstanceDefaultDataPath'))").fetchval()
 files=list(q.execute('RESTORE FILELISTONLY FROM DISK=?',file))
 moves=[]
 for f in files:
  dest=str(PureWindowsPath(folder)/(QA+('_log.ldf' if f[2]=='L' else '.mdf')))
  moves.append("MOVE N'"+f[0].replace("'","''")+"' TO N'"+dest.replace("'","''")+"'")
 run(q,f'RESTORE DATABASE [{QA}] FROM DISK=? WITH '+','.join(moves)+',RECOVERY,CHECKSUM',file)
 print('Restored isolated QA database')
def reset(q):
 staff=[tuple(r) for r in q.execute('SELECT MANV,TENNV,TENDANGNHAP,MATKHAUHASH,VAITRO,SDT,DIACHI FROM NHAN_VIEN ORDER BY MANV')]
 customers=[tuple(r) for r in q.execute('SELECT MAKH,TENKH,SDT FROM KHACH_HANG ORDER BY MAKH')]
 models=list(q.execute('SELECT MASP,GIABAN FROM SAN_PHAM ORDER BY MASP'))
 assert len(models)==10
 sizes=list(q.execute("SELECT MAKC,TENKC FROM KICH_CO WHERE TENKC IN(N'S',N'M',N'L',N'XL',N'2XL',N'3XL')"))
 sizeids={r[1]:r[0] for r in sizes};order=['S','M','L','XL','2XL','3XL'];assert len(sizeids)==6
 actor=next((s[0] for s in staff if s[4]=='NHAN_VIEN'),staff[0][0])
 colorids=[r[0] for r in q.execute('SELECT MAMS FROM MAU_SAC ORDER BY MAMS')];assert colorids
 now=q.execute('SELECT CONVERT(date,SYSDATETIME())').fetchval()
 # Six two-line sales, then two exchanges of the first line into a different size.
 sales=[[(i%10,order[i%6]),((i+4)%10,order[(i+2)%6])] for i in range(6)]
 exchanges=[(0,(0,'M')),(1,(1,'L'))]
 delta=Counter(v for items in sales for v in items)
 for saleidx,new in exchanges:delta[sales[saleidx][0]]-=1;delta[new]+=1
 codes={(i,size):f'{model.MASP}-{size}' for i,model in enumerate(models) for size in order}
 run(q,'SET XACT_ABORT ON; BEGIN TRANSACTION;')
 try:
  run(q,Path('Cap_nhat_so_phieu_doi.sql').read_text(encoding='utf-8'))
  # Serialize the explicitly requested replacement of sample stock and history.
  q.execute('SELECT COUNT_BIG(*) FROM CHI_TIET_SAN_PHAM WITH(TABLOCKX,HOLDLOCK)').fetchval()
  q.execute('SELECT COUNT_BIG(*) FROM HOA_DON WITH(TABLOCKX,HOLDLOCK)').fetchval()
  run(q,'DISABLE TRIGGER dbo.TRG_KIEM_TRA_DOI_HANG ON dbo.PHIEU_DOI_HANG; DISABLE TRIGGER dbo.TRG_CAP_NHAT_TON_KHI_BAN ON dbo.HOA_DON;')
  for table in ['CHI_TIET_DOI_HANG','PHIEU_DOI_HANG','CHI_TIET_HOA_DON','HOA_DON','CHI_TIET_PHIEU_XUAT','PHIEU_XUAT','CHI_TIET_PHIEU_NHAP','PHIEU_NHAP','CHI_TIET_SAN_PHAM']:
   q.execute('DELETE FROM dbo.'+table)
  q.execute("DBCC CHECKIDENT ('dbo.PHIEU_DOI_HANG', RESEED, 0) WITH NO_INFOMSGS")
  run(q,'ENABLE TRIGGER dbo.TRG_KIEM_TRA_DOI_HANG ON dbo.PHIEU_DOI_HANG; ENABLE TRIGGER dbo.TRG_CAP_NHAT_TON_KHI_BAN ON dbo.HOA_DON;')
  for i,m in enumerate(models):
   for color in range(2):
    for j,size in enumerate(order):
     opening=[2,2,2,2,1,1][j]+(delta[i,size] if color==0 else 0)
     variant=codes[i,size] if color==0 else f'{m.MASP}-B-{size}'
     q.execute('INSERT CHI_TIET_SAN_PHAM(MACTSP,MASP,MAMS,MAKC,SLTON) VALUES(?,?,?,?,?)',variant,m.MASP,colorids[(i+color)%len(colorids)],sizeids[size],opening)
  q.execute("INSERT PHIEU_NHAP(MAPN,MANV,NGAYTAO,THOIGIANNHAP,TRANGTHAI) VALUES(N'PNMAU01',?,?,?,N'HOAN_TAT')",actor,datetime.combine(now-timedelta(days=20),datetime.min.time())+timedelta(hours=9),datetime.combine(now-timedelta(days=20),datetime.min.time())+timedelta(hours=9,minutes=15))
  for i,m in enumerate(models):
   for color in range(2):
    for j,size in enumerate(order):
     opening=[2,2,2,2,1,1][j]+(delta[i,size] if color==0 else 0)
     variant=codes[i,size] if color==0 else f'{m.MASP}-B-{size}'
     q.execute("INSERT CHI_TIET_PHIEU_NHAP(MAPN,MACTSP,SLTHEOPHIEU,SLTHUCNHAP,GHICHU) VALUES(N'PNMAU01',?,?,?,N'Dữ liệu mẫu 10 mẫu, 2 màu, đủ 6 size')",variant,opening,opening)
  if not customers:
   for i in range(6):q.execute('INSERT KHACH_HANG(TENKH,SDT) VALUES(?,?)','Khách mẫu '+str(i+1),'091000000'+str(i+1))
  customerids=[r[0] for r in q.execute('SELECT MAKH FROM KHACH_HANG ORDER BY MAKH')]
  touched=set()
  def shift(date):
   existing=q.execute("SELECT MACA FROM CA_LAM_VIEC WHERE NGAYLAM=? AND LOAICA=N'SANG'",date).fetchval()
   code=existing or 'CM-'+date.strftime('%Y%m%d')
   if existing:q.execute('UPDATE CA_LAM_VIEC SET GIOCHOT=NULL,TIENMATTHUCTE=NULL,TIENCKTHUCTE=NULL WHERE MACA=?',code)
   else:q.execute("INSERT CA_LAM_VIEC(MACA,NGAYLAM,LOAICA) VALUES(?,?,N'SANG')",code,date)
   q.execute('IF NOT EXISTS(SELECT 1 FROM LAM_CA WHERE MANV=? AND MACA=?) INSERT LAM_CA(MANV,MACA) VALUES(?,?)',actor,code,actor,code)
   touched.add(code);return code
  q.execute('SET IDENTITY_INSERT dbo.HOA_DON ON')
  for i,items in enumerate(sales):
   when=datetime.combine(now-timedelta(days=12-i),datetime.min.time())+timedelta(hours=10)
   ca=shift(when.date());id=f'HDMAU{i+1:02}'
   total=sum(models[ix].GIABAN for ix,size in items);cash=i%2==0
   q.execute('INSERT HOA_DON(MAHD,MANV,MACA,THOIGIANLAP,PTTT,TIENKHACHDUA,TRANGTHAI,SOHOADON,DIEUCHINHTIENMAT,MAKH) VALUES(?,?,?,?,?,?,N\'CHO\',?,0,?)',id,actor,ca,when,'TIEN_MAT' if cash else 'CHUYEN_KHOAN',total if cash else None,10001+i,customerids[i%len(customerids)])
   for j,(ix,size) in enumerate(items):q.execute('INSERT CHI_TIET_HOA_DON(MACTHD,MAHD,MACTSP,MAKM,SOLUONG,DONGIABANTHUCTE) VALUES(?,?,?,NULL,1,?)',f'CTM{i+1}-{j+1}',id,codes[ix,size],models[ix].GIABAN)
   q.execute("UPDATE HOA_DON SET TRANGTHAI=N'HOAN_TAT' WHERE MAHD=?",id)
  q.execute('SET IDENTITY_INSERT dbo.HOA_DON OFF')
  q.execute("DBCC CHECKIDENT ('dbo.HOA_DON', RESEED, 10006) WITH NO_INFOMSGS")
  for k,(saleidx,new) in enumerate(exchanges):
   when=datetime.combine(now-timedelta(days=4-k),datetime.min.time())+timedelta(hours=11)
   ca=shift(when.date());id=f'PDHMAU{k+1:02}'
   q.execute("INSERT PHIEU_DOI_HANG(MAPDH,MAHD,MANV,MACA,THOIGIANDOI,LYDODOI,PTTT,TRANGTHAI) VALUES(?,?,?,?,?,N'Đổi kích cỡ',NULL,N'CHO')",id,f'HDMAU{saleidx+1:02}',actor,ca,when)
   q.execute('INSERT CHI_TIET_DOI_HANG(MACTDH,MAPDH,MACTHD_CU,MACTSP_MOI,SLDOI) VALUES(?,?,?,?,1)',f'CTDM{k+1}',id,f'CTM{saleidx+1}-1',codes[new])
   q.execute("UPDATE PHIEU_DOI_HANG SET TRANGTHAI=N'HOAN_TAT' WHERE MAPDH=?",id)
  # Close historical sample shifts and reconcile all already closed shift totals.
  for ca in touched:
   q.execute('UPDATE CA_LAM_VIEC SET GIOCHOT=DATEADD(hour,15,CONVERT(datetime2,NGAYLAM)),TIENMATTHUCTE=0,TIENCKTHUCTE=0 WHERE MACA=?',ca)
  q.execute("""UPDATE c SET TIENMATTHUCTE=COALESCE(t.cash,0),TIENCKTHUCTE=COALESCE(t.bank,0)
    FROM CA_LAM_VIEC c OUTER APPLY(SELECT SUM(CASE WHEN v.PTTT=N'TIEN_MAT' THEN v.TONGTIEN ELSE 0 END) cash,
    SUM(CASE WHEN v.PTTT=N'CHUYEN_KHOAN' THEN v.TONGTIEN ELSE 0 END) bank FROM VW_QUAN_LY v WHERE v.MACA=c.MACA) t WHERE c.GIOCHOT IS NOT NULL""")
  assert counts(q)==(10,120,6,2,200),counts(q)
  assert not list(q.execute('SELECT MASP FROM CHI_TIET_SAN_PHAM GROUP BY MASP HAVING COUNT(*)<>12 OR SUM(SLTON)<>20'))
  assert not list(q.execute('SELECT MASP,MAMS FROM CHI_TIET_SAN_PHAM GROUP BY MASP,MAMS HAVING COUNT(*)<>6'))
  assert [tuple(r) for r in q.execute('SELECT MANV,TENNV,TENDANGNHAP,MATKHAUHASH,VAITRO,SDT,DIACHI FROM NHAN_VIEN ORDER BY MANV')]==staff
  if customers:assert [tuple(r) for r in q.execute('SELECT MAKH,TENKH,SDT FROM KHACH_HANG ORDER BY MAKH')]==customers
  assert q.execute('SELECT COUNT(*) FROM sys.triggers WHERE is_disabled=1 AND parent_class=1').fetchval()==0
  assert q.execute('SELECT COUNT(*) FROM sys.tables WHERE is_ms_shipped=0').fetchval()==18
  # Ledger check: confirmed receipts - sales + returns - replacements = actual stock.
  assert not list(q.execute("""SELECT b.MACTSP FROM CHI_TIET_SAN_PHAM b WHERE b.SLTON <>
   COALESCE((SELECT SUM(SLTHUCNHAP) FROM CHI_TIET_PHIEU_NHAP WHERE MACTSP=b.MACTSP),0)
   - COALESCE((SELECT SUM(SOLUONG) FROM CHI_TIET_HOA_DON WHERE MACTSP=b.MACTSP),0)
   + COALESCE((SELECT SUM(d.SLDOI) FROM CHI_TIET_DOI_HANG d JOIN CHI_TIET_HOA_DON h ON h.MACTHD=d.MACTHD_CU WHERE h.MACTSP=b.MACTSP),0)
   - COALESCE((SELECT SUM(SLDOI) FROM CHI_TIET_DOI_HANG WHERE MACTSP_MOI=b.MACTSP),0)"""))
  run(q,'COMMIT TRANSACTION;');print('Committed verified sample data:',counts(q),flush=True)
 except:
  run(q,'IF XACT_STATE()<>0 ROLLBACK TRANSACTION;');raise

if __name__=='__main__':
 mode=sys.argv[1];os.environ['SQL_DATABASE']=LIVE if mode in ['prepare','live'] else QA
 c=server.db.connect();q=c.cursor()
 if mode=='prepare':prepare(q)
 else:
  assert q.execute('SELECT DB_NAME()').fetchval()==(LIVE if mode=='live' else QA)
  if mode=='live':backup(q)
  reset(q)

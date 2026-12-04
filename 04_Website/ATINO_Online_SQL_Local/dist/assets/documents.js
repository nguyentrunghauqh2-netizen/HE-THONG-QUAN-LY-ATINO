/*
 * documents.js — Dựng nội dung chứng từ theo mẫu của cửa hàng.
 *  - Hóa đơn Nhập / Hóa đơn Xuất (chuyển kho): thông tin chung + bảng chi tiết dòng hàng.
 *  - Hóa đơn bán hàng: bản in nhiệt khổ hẹp (có QR, chính sách đổi hàng 30 ngày).
 * Chỉ nhận dữ liệu và trả về chuỗi HTML, không tự ghi dữ liệu.
 */
(() => {
  'use strict';

  // Thông tin cửa hàng in trên chứng từ.
  const STORE = Object.freeze({
    name: 'ATINO',
    address: '42 Bến Nghé, Huế',
    branchCode: 'MT_CH16',
    hotline: '096.728.4444',
    complaintHotline: '0979.81.8888',
    warehouse: 'Kho tổng — Công ty TNHH Thời Trang Minh AM',
    storeWarehouse: 'KHO CỬA HÀNG'
  });

  const esc = value => String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const number = new Intl.NumberFormat('vi-VN');
  const num = value => Number.isFinite(Number(value)) ? Number(value) : 0;
  const money = value => number.format(Math.round(num(value)));
  const vietnamTime = new Intl.DateTimeFormat('vi-VN', {
    timeZone: 'Asia/Ho_Chi_Minh', day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'
  });

  // Đầu vào: mili giây. Đầu ra: "dd/mm/yyyy hh:mm" (thêm giây nếu withSeconds = true).
  function dateTime(when, withSeconds = false) {
    const d = new Date(Number(when));
    if (!Number.isFinite(d.getTime()) || !when) return '—';
    const parts = Object.fromEntries(vietnamTime.formatToParts(d).map(part => [part.type, part.value]));
    const {day, month, year, hour, minute, second} = parts;
    return `${day}/${month}/${year} ${hour}:${minute}` + (withSeconds ? `:${second}` : '');
  }

  // "Mã - Tên" của một người; ưu tiên tên đã lưu trên chứng từ.
  function person(code, savedName, staff = []) {
    const name = savedName || staff.find(row => row.code === code)?.name || '';
    return [code, name].filter(Boolean).join(' - ') || 'Chưa ghi nhận';
  }

  function productOf(code, ctx) {
    return (ctx.products || []).find(row => row.code === code);
  }

  function detailRows(items, ctx) {
    return (items || []).map((item, index) => {
      const product = productOf(item.code, ctx);
      return {index:index + 1, name:item.name || product?.name || item.code,
        code:item.code, color:product?.labelInfo?.color, size:item.size,
        image:product?.image, unit:product?.unit || 'Cái', qty:num(item.qty),
        plannedQty:item.plannedQty ?? item.qty, note:item.note || '',
        price:product?.price, value:item.paidTotal ?? item.lineTotal ?? num(item.qty) * num(item.unitPrice)};
    });
  }

  function stockSummary(doc, ctx = {}) {
    const receipt = doc.type === 'receipt';
    const pending = doc.receiptStatus === 'pending';
    const rows = detailRows(doc.items, ctx);
    const store = `${STORE.address} · ${STORE.branchCode}`;
    const pairs = [
      ['Kho xuất', receipt ? doc.supplierName || STORE.warehouse : store],
      ['Kho nhập', receipt ? store : doc.destination || STORE.warehouse],
      ['Người tạo', person(doc.employeeId, doc.employeeName, ctx.staff)],
      ['Ngày tạo', dateTime(doc.createdAt || doc.when)],
      ['Trạng thái', pending ? 'Chờ xác nhận' : 'Đã xác nhận'],
    ];
    if (doc.confirmedAt) pairs.push(['Ngày xác nhận', dateTime(doc.confirmedAt)]);
    if (doc.fromReceiptId) pairs.push(['Từ phiếu nhập', doc.fromReceiptId]);
    if (!receipt && doc.reason) pairs.push(['Lý do xuất', doc.reason]);
    return {title: receipt ? 'Phiếu nhập kho' : 'Phiếu xuất kho', rows,
            qty: pending ? null : rows.reduce((sum, row) => sum + row.qty, 0), pairs};
  }

  const DOCUMENT_STYLE = `<style>
    .dv-document{color:#22344a;font-size:.9rem;line-height:1.4}
    #manager-app .am-dialog:has(.dv-document) .am-dialog-head{padding:.7rem 1.15rem}
    #manager-app .am-dialog:has(.dv-document) .am-dialog-body{padding:.8rem 1.15rem 1rem}
    #manager-app .am-dialog:has(.dv-document) .am-dialog-foot{padding:.55rem 1.15rem}
    .dv-document h3,.dv-document h4{margin:0;color:#213852;font-weight:650}
    .dv-document h3{font-size:1.1rem;margin-bottom:.65rem;overflow-wrap:anywhere}
    .dv-document h4{font-size:.9rem;margin:0 0 .4rem}
    .dv-meta{display:grid;grid-template-columns:1.12fr 1fr .9fr;gap:.5rem 1.2rem;padding:.12rem 0 .8rem;margin:0 0 .7rem;border-bottom:1px solid #dce5ee}
    .dv-meta dl{margin:0;min-width:0;line-height:1.35;display:grid;gap:.35rem;align-content:start}
    .dv-meta dl>div{display:flex;flex-wrap:wrap;align-items:baseline;gap:.05rem .4rem}
    .dv-meta dt{font-size:.86rem;color:#526981}.dv-meta dt::after{content:':'}
    .dv-meta dd{margin:0;font-weight:550;overflow-wrap:anywhere}
    .dv-meta .dv-metric{padding-left:.8rem;border-left:1px solid #e1e8ef}
    .dv-metric strong{color:#214968;font-variant-numeric:tabular-nums}
    .dv-link{background:none;border:0;color:#215c92;padding:0;cursor:pointer;font:inherit;text-align:left;text-decoration:underline;text-underline-offset:2px}
    .dv-section+.dv-section{margin-top:.9rem}
    .dv-wrap{overflow-x:auto;border:1px solid #d6e2ee;border-radius:6px}.dv-table{width:100%;border-collapse:collapse;font-size:.86rem}
    .dv-table th,.dv-table td{border-bottom:1px solid #dde7f0;padding:.42rem .5rem;vertical-align:middle;text-align:left}
    .dv-table :is(th,td)+:is(th,td){border-left:1px solid #e1eaf2}
    .dv-table th{background:#edf3f8;color:#274562;white-space:normal}.dv-table tbody tr:nth-child(even){background:#f9fbfd}
    .dv-table .dv-r{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
    .dv-table th.dv-r{white-space:normal}
    .dv-table .dv-prod{min-width:9rem}.dv-table .dv-code{overflow-wrap:anywhere;min-width:5rem;font-family:ui-monospace,monospace}
    .dv-table .dv-note{min-width:7rem;overflow-wrap:anywhere}.dv-table small{display:block;color:#556e88}
    .dv-table tfoot td{font-weight:650;background:#f2f6fa;border-bottom:0}
    .dv-thumb{display:block;width:30px;height:30px;object-fit:cover;border-radius:4px;background:#eef3f8}
    .dv-thumb-empty{display:block;width:30px;color:#63809d;text-align:center}
    .dv-table .dv-traced{background:#fff1ce}
    @media(max-width:760px){.dv-meta{grid-template-columns:repeat(2,minmax(0,1fr))}.dv-meta .dv-metric{grid-column:1/-1;border-left:0;padding:.2rem 0 0;grid-template-columns:repeat(auto-fit,minmax(8rem,1fr))}}
    @media(max-width:420px){.dv-meta{grid-template-columns:1fr}.dv-meta .dv-metric{grid-template-columns:1fr}}
    @media print{.dv-wrap{overflow:visible}.dv-table tr{break-inside:avoid}}
  </style>`;

  const units = value => value == null ? '—' : number.format(value);
  const currency = value => value == null ? '—' : money(value) + ' ₫';
  const sumRows = (rows, key) => rows.reduce((sum,row)=>sum+num(row[key]),0);
  const col = (label, render, css = '') => ({label, render, css});
  const nameColumn = col('Sản phẩm', row => '<strong>'+esc(row.name)+'</strong>'+
    (row.color ? '<small>'+esc(row.color)+'</small>' : ''), 'dv-prod');
  const baseColumns = [
    col('#',row=>row.index,'dv-r'),
    col('Ảnh',row=>/^https?:\/\//i.test(row.image || '') ?
      '<img class="dv-thumb" loading="lazy" referrerpolicy="no-referrer" src="'+esc(row.image)+'" alt="">' :
      '<span class="dv-thumb-empty" aria-hidden="true">—</span>'),
    nameColumn,
    col('Mã hàng',row=>esc(row.code),'dv-code'),
    col('Kích cỡ',row=>esc(row.size || '—')),
  ];

  function detailTable(title, rows, columns, totals, highlight, showTitle = true) {
    const cells = (tag, values) => values.map(([value,css]) =>
      '<'+tag+(tag==='th'?' scope="col"':'')+(css?' class="'+css+'"':'')+'>'+value+'</'+tag+'>').join('');
    const body = rows.map(row => '<tr'+(highlight === row.code ? ' class="dv-traced"' : '')+'>'+
      cells('td',columns.map(column=>[column.render(row),column.css]))+'</tr>').join('');
    return `<section class="dv-section">${showTitle?'<h4>'+esc(title)+'</h4>':''}<div class="dv-wrap" tabindex="0" role="region" aria-label="${esc(title)}">
      <table class="dv-table"><thead><tr>${cells('th',columns.map(column=>[esc(column.label),column.css]))}</tr></thead>
      <tbody>${body || '<tr><td colspan="'+columns.length+'">Chưa có mặt hàng.</td></tr>'}</tbody>
      <tfoot><tr><td colspan="5">Tổng cộng</td>${cells('td',totals)}</tr></tfoot></table></div></section>`;
  }

  function detailHtml(doc, title, left, middle, metrics, tables, ctx) {
    const column = (rows, className = '') => '<dl'+(className ? ' class="'+className+'"' : '')+'>'+
      rows.map(([label,value]) => '<div><dt>'+esc(label)+'</dt><dd>'+value+'</dd></div>').join('')+'</dl>';
    return `${DOCUMENT_STYLE}<section class="dv-document">
      ${ctx.inDialog?'':'<h3>'+esc(title)+' · '+esc(doc.id)+'</h3>'}
      <div class="dv-meta">${column(left)}${column(middle)}${column(metrics,'dv-metric')}</div>${tables}</section>`;
  }

  function stockHtml(doc, ctx = {}) {
    const summary = stockSummary(doc, ctx);
    const receipt = doc.type === 'receipt';
    const safePair = ([label,value])=>[label,esc(value)];
    const left = summary.pairs.filter(([label])=>['Kho xuất','Kho nhập','Từ phiếu nhập','Lý do xuất'].includes(label)).map(safePair);
    const middle = summary.pairs.filter(([label])=>['Người tạo','Ngày tạo','Ngày xác nhận','Trạng thái'].includes(label)).map(safePair);
    const planned = sumRows(summary.rows,'plannedQty');
    const metrics = [
      ...(receipt ? [['Theo chứng từ','<strong>'+units(planned)+'</strong>']] : []),
      [receipt?'Tổng thực nhận':'Tổng số xuất','<strong>'+units(summary.qty)+'</strong>'],
    ];
    const cols = [...baseColumns,
      ...(receipt ? [col('Theo chứng từ',row=>units(row.plannedQty),'dv-r')] : []),
      col(receipt?'Thực nhận':'Số lượng xuất',row=>units(summary.qty == null ? null : row.qty),'dv-r'),
      col('ĐVT',row=>esc(row.unit)),
      col('Giá bán niêm yết',row=>currency(row.price),'dv-r'),
      col('Ghi chú từng món',row=>esc(row.note || '—'),'dv-note'),
    ];
    const totals = [...(receipt ? [[units(planned),'dv-r']] : []),[units(summary.qty),'dv-r'],['',''],['',''],['','']];
    return detailHtml(doc,summary.title,left,middle,metrics,
      detailTable(receipt?'Hàng nhập':'Hàng xuất',summary.rows,cols,totals,ctx.highlightCode,false),ctx);
  }

  function exchangeHtml(doc, ctx = {}) {
    const oldRows = detailRows(doc.returnedItems,ctx), newRows = detailRows(doc.items,ctx);
    const original = doc.exchangeOf && ctx.linkOriginal
      ? '<button type="button" class="dv-link" data-dv-original="'+esc(doc.exchangeOf)+'">'+esc(doc.exchangeOf)+'</button>'
      : esc(doc.exchangeOf || '—');
    const left = [['Hóa đơn gốc',original],['Khách hàng',esc(doc.customerName || 'Khách lẻ')],
      ['Lý do đổi',esc(doc.reason || '—')]];
    const delta = doc.extraPaid ?? doc.total ?? 0;
    const actor = (ctx.staff || []).find(row=>row.code === doc.employeeId);
    const performedBy = person(doc.employeeId,doc.employeeName,ctx.staff) + (actor?.role === 'manager' ? ' · Quản lý' : '');
    const middle = [['Người thực hiện',esc(performedBy)],
      ['Ngày đổi',esc(dateTime(doc.when))],['Thanh toán',esc(delta > 0 ? doc.method || '—' : 'Không thu thêm')]];
    const metrics = [['Giá trị hàng nhận lại','<strong>'+currency(doc.credit ?? sumRows(oldRows,'value'))+'</strong>'],
      ['Giá trị hàng giao','<strong>'+currency(doc.replacementTotal ?? doc.gross ?? sumRows(newRows,'value'))+'</strong>'],
      ['Tiền bù đã thu','<strong>'+currency(delta)+'</strong>']];
    const cols = [...baseColumns,col('Số lượng',row=>units(row.qty),'dv-r'),col('ĐVT',row=>esc(row.unit)),
      col('Giá trị dòng',row=>currency(row.value),'dv-r')];
    const table = (title,rows) => detailTable(title,rows,cols,
      [[units(sumRows(rows,'qty')),'dv-r'],['',''],[currency(sumRows(rows,'value')),'dv-r']],ctx.highlightCode);
    return detailHtml(doc,'Hóa đơn đổi trả',left,middle,metrics,
      table('Hàng đem đổi',oldRows)+table('Hàng giao thay thế',newRows),ctx);
  }

  document.addEventListener('click', event => {
    const source = event.target.closest('.dv-document [data-dv-original]');
    if (source) window.AtinoManager?.showInvoice(source.dataset.dvOriginal);
  });

  function stockPairs(doc, ctx = {}) {
    return stockSummary(doc,ctx).pairs.filter(([label])=>label!=='Người tạo' && label!=='Ngày tạo');
  }

  // ---------- Hóa đơn bán hàng ----------

  // Vẽ QR thành SVG từ ma trận của AtinoLabels / createLabelQr; trả '' nếu chưa có thư viện.
  function qrSvg(text) {
    if (typeof window.createLabelQr !== 'function') return '';
    let matrix;
    try { matrix = window.createLabelQr(text); } catch { return ''; }
    if (!Array.isArray(matrix)) return '';
    const quiet = 2, size = matrix.length + quiet * 2;
    let cells = '';
    matrix.forEach((row, y) => row.forEach((on, x) => { if (on) cells += `<rect x="${x + quiet}" y="${y + quiet}" width="1" height="1"/>`; }));
    return `<svg viewBox="0 0 ${size} ${size}" width="150" height="150" role="img" aria-label="Mã QR hóa đơn" shape-rendering="crispEdges"><rect width="${size}" height="${size}" fill="#fff"/><g fill="#000">${cells}</g></svg>`;
  }

  const POLICY = [
    'Chính sách đổi hàng được áp dụng trong thời gian 30 ngày kể từ ngày mua hàng.',
    'Quý khách vui lòng mang theo hóa đơn bán lẻ.',
    'Sản phẩm phải còn nguyên tem nhãn mác.',
    'Sản phẩm còn mới như ban đầu (chưa giặt, chưa qua sử dụng, chưa qua sửa chữa, không bị rách hoặc hư hại).',
    'Vì lý do sức khỏe, đồ lót, phụ kiện, mũ, túi xách và quà tặng không được đổi hàng.',
    'Quý khách được đổi hàng tại tất cả các cửa hàng trên toàn hệ thống.',
    'Sản phẩm sau khi đổi sẽ áp dụng giá bán tại thời điểm đổi hàng.',
    'Hóa đơn sau khi đổi phải có giá trị bằng hoặc cao hơn tổng giá trị sản phẩm trước khi đổi.'
  ];

  const RECEIPT_STYLE = `<style>
    .dv-receipt{width:302px;max-width:100%;margin:0 auto;padding:8px;font:13px/1.45 Arial,sans-serif;color:#000;background:#fff}
    .dv-receipt h1{margin:0;text-align:center;font:700 26px Georgia,serif;letter-spacing:2px}
    .dv-receipt h2{margin:10px 0 0;text-align:center;font-size:15px}
    .dv-receipt p{margin:2px 0}.dv-receipt .c{text-align:center}.dv-receipt .small{font-size:11px}
    .dv-receipt hr{border:0;border-top:1px dashed #000;margin:6px 0}
    .dv-receipt table{width:100%;border-collapse:collapse;font-size:12px}
    .dv-receipt th{text-align:left;font-weight:700;padding:3px 2px}.dv-receipt td{padding:3px 2px;vertical-align:top}
    .dv-receipt .r{text-align:right}.dv-receipt .sum{display:flex;justify-content:space-between;gap:8px}
    .dv-receipt .big{font-size:16px;font-weight:700}.dv-receipt svg{display:block;margin:6px auto}
    .dv-receipt ul{margin:2px 0 0;padding-left:14px;font-size:11px}
  </style>`;

  // Dựng bản in hóa đơn bán hàng. ctx: {staff, customers}
  function saleReceiptHtml(doc, ctx = {}) {
    const items = doc.items || [];
    const customer = (ctx.customers || []).find(row => row.id === doc.customerId);
    const customerName = doc.customerName || customer?.name || 'Khách lẻ';
    const customerPhone = doc.customerPhone || customer?.phone || '';
    const employee = window.AtinoERP.documentPeople(doc,ctx.staff)[0][1];
    const gross = items.reduce((sum, item) => sum + num(item.qty) * num(item.unitPrice), 0);
    const paid = doc.total != null ? num(doc.total) : items.reduce((sum, item) => sum + num(item.paidTotal ?? item.qty * item.unitPrice), 0);
    const adjustment = num(doc.cashAdjustment);
    const subtotal = paid - adjustment;
    const discount = Math.max(0, gross - subtotal);
    const method = doc.method || (/chuyển khoản/i.test(doc.note || '') ? 'Chuyển khoản' : 'Tiền mặt');
    const methodLabel = method === 'Chuyển khoản' ? 'chuyển khoản' : 'tiền mặt';
    const rows = items.map(item => {
      const line = num(item.paidTotal ?? item.qty * item.unitPrice);
      const off = Math.max(0, num(item.qty) * num(item.unitPrice) - line);
      const size = item.size && item.size !== 'Chưa phân size' ? ' - ' + item.size : '';
      return `<tr><td>${esc(item.name)}${esc(size)}<br>${money(item.unitPrice)}</td><td class="r">${number.format(num(item.qty))}</td><td class="r">${off ? money(off) : ''}</td><td class="r">${money(line)}</td></tr>`;
    }).join('');
    const voided = doc.paymentStatus === 'voided';
    const qr = voided ? '' : qrSvg([STORE.branchCode, doc.id, paid].join('|'));
    const removed = (doc.removedItems || []).map(item => {
      const reason = ctx.showRemovalReasons && item.reason ? `<br><small>Lý do: ${esc(item.reason)}</small>` : '';
      return `<tr style="color:#a32130"><td><del>${esc(item.name || item.code)}${item.size ? ' · ' + esc(item.size) : ''}</del>${reason}</td><td class="r">${number.format(num(item.qty))}</td><td></td><td class="r">Đã xóa</td></tr>`;
    }).join('');
    return `${RECEIPT_STYLE}<div class="dv-receipt">
      <h1>${esc(STORE.name)}</h1>
      <p>Cửa hàng: ${esc(STORE.address)}, ${esc(STORE.branchCode)}</p>
      <p>Hotline: <strong>${esc(STORE.hotline)}</strong></p>
      <p>Thời gian mua hàng: <strong>${esc(dateTime(doc.when, true))}</strong></p>
      <h2>${voided ? 'HÓA ĐƠN ĐÃ HỦY' : 'HOÁ ĐƠN BÁN HÀNG'}</h2><p class="c">ID: <strong>${esc(doc.id)}</strong></p>
      <p>Khách hàng: <strong>${esc([customerName, customerPhone].filter(Boolean).join(' - '))}</strong></p>
      <p><em>Nhân viên: ${esc(employee)}</em></p>
      <hr><table><thead><tr><th>Sản phẩm</th><th class="r">Số lượng</th><th class="r">Chiết khấu</th><th class="r">Thành tiền</th></tr></thead><tbody>${rows}${removed}</tbody></table><hr>
      <p class="sum"><strong>Tổng SL sản phẩm</strong><strong>${number.format(items.reduce((sum, item) => sum + num(item.qty), 0))}</strong></p>
      <p class="sum"><span>Chiết khấu:</span><span>${discount ? money(discount) : ''}</span></p>
      ${adjustment ? `<p class="sum"><span>Tiền hàng sau giảm:</span><span>${money(subtotal)}</span></p>
      <p class="sum"><span>Làm tròn tiền mặt:</span><span>${adjustment > 0 ? '+' : ''}${money(adjustment)}</span></p>` : ''}
      <p class="sum big"><span>Tổng thanh toán:</span><span>${money(paid)}</span></p>
      ${voided ? '' : `<p class="sum"><strong>Đã thanh toán:</strong><span class="small">(+ ${methodLabel}: ${money(paid)})</span></p>`}
      ${doc.cashReceived != null ? `<p class="sum small"><span>Tiền khách đưa: ${money(doc.cashReceived)}</span><span>Tiền trả lại: ${money(Math.max(0, num(doc.cashReceived) - paid))}</span></p>` : ''}
      ${qr ? `<p class="c">Mã QR tham chiếu nội bộ</p>${qr}` : ''}
      <p class="c"><em>Cảm ơn Quý khách đã tin tưởng và lựa chọn sản phẩm <strong>${esc(STORE.name)}</strong>!</em></p>
      <p class="small">Để đảm bảo quyền lợi đổi hàng cũng như số tiền thanh toán, Quý khách vui lòng kiểm tra kỹ thông tin trên hóa đơn gồm: thời gian mua hàng, thông tin sản phẩm, số lượng sản phẩm, tổng tiền và thông tin cá nhân.</p>
      <p class="small">Nếu thông tin trên hóa đơn cần điều chỉnh, Quý khách vui lòng liên hệ hotline ${esc(STORE.complaintHotline)}.</p>
      <hr><p><strong><u>CHÍNH SÁCH 30 NGÀY ĐỔI HÀNG:</u></strong></p>
      <ul>${POLICY.map(line => `<li>${esc(line)}</li>`).join('')}</ul></div>`;
  }

  // Mở cửa sổ in hóa đơn bán hàng. Trả về false nếu trình duyệt chặn cửa sổ.
  function printSale(doc, ctx = {}) {
    const popup = window.open('', '_blank', 'width=420,height=800');
    if (!popup) return false;
    popup.document.open();
    popup.document.write(`<!doctype html><html lang="vi"><head><meta charset="UTF-8"><title>${esc(doc.id)} · ATINO</title><style>body{margin:0;background:#fff}@media print{body{margin:0}}</style></head><body>${saleReceiptHtml(doc, ctx)}<style>.dv-receipt h1,.dv-receipt h2{color:#203657}.dv-receipt th{background:#233655;color:white;padding:6px 3px}.dv-receipt tr:nth-child(even),.dv-receipt .big{background:#edf3fc}.dv-receipt td{border-bottom:1px solid #d4deed}.dv-receipt .big{padding:6px 3px}@media print{thead{display:table-header-group}tr{break-inside:avoid}}</style></body></html>`);
    popup.document.close();
    popup.focus();
    popup.print();
    return true;
  }

  window.AtinoDocuments = Object.freeze({STORE, stockSummary, stockHtml, exchangeHtml, stockPairs, saleReceiptHtml, printSale, dateTime, person});
})();

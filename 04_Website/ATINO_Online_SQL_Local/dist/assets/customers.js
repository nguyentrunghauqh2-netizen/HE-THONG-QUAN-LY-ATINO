(() => {
  'use strict';
  const escape = value => String(value ?? '').replace(/[&<>"']/g, c =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  let customers = [];

  function fields(doc = {}) {
    const id = doc.customerId || '';
    const name = doc.customerName === 'Khách lẻ' ? '' : doc.customerName || '';
    const adding = !id && Boolean(name || doc.customerPhone);
    return '<div class="am-field atino-customer-fields"><label>Khách hàng<select class="field" name="customerId" aria-label="Khách hàng" required>' +
      '<option value="" disabled hidden'+(!id && !adding?' selected':'')+'>Chọn khách hàng</option>'+
      '<option value="other"'+(adding?' selected':'')+'>+ Thêm khách hàng mới</option>' +
      customers.map(c => '<option value="'+escape(c.id)+'"'+(String(c.id)===String(id)?' selected':'')+'>'+
        escape(c.name+' · '+c.phone)+'</option>').join('')+
      '</select></label>'+
      '<div data-customer-manual'+(adding?'':' hidden')+'>'+
      '<label>Tên khách<input class="field" name="buyerName" maxlength="120" autocomplete="off" value="'+escape(name)+'"></label>'+
      '<label>Số điện thoại<input class="field" name="buyerPhone" type="tel" inputmode="tel" maxlength="30" autocomplete="off" value="'+escape(doc.customerPhone || '')+'"></label></div></div>';
  }

  function bind(root) {
    const select = root.querySelector('[name=customerId]');
    const manual = root.querySelector('[data-customer-manual]');
    if (!select || !manual) return;
    function update() {
      const other = select.value === 'other';
      manual.hidden = !other;
      for (const input of manual.querySelectorAll('input')) {
        input.disabled = !other;
        input.required = other;
      }
    }
    select.addEventListener('change', update);
    update();
  }

  function read(root) {
    const selected = root.querySelector('[name=customerId]')?.value || '';
    if (selected === 'other') return {
      customerId:'', buyerName:root.querySelector('[name=buyerName]').value.trim(),
      buyerPhone:root.querySelector('[name=buyerPhone]').value.trim()
    };
    return {customerId:selected,buyerName:'',buyerPhone:''};
  }

  function setCustomers(list) { customers = list || []; }

  function showList() {
    const M = window.AtinoManager;
    const people = M.data.customers || [];
    const returning = people.filter(c=>c.purchases >= 2).length;
    M.dialog({title:'Khách hàng',wide:true,submitLabel:null,
      body:'<p>'+people.length+' khách hàng · '+returning+' khách đã mua từ 2 lần</p>'+
        '<label class="am-field">Tìm khách hàng<input class="field" data-customer-search placeholder="Tên hoặc số điện thoại"></label>'+
        '<div style="overflow:auto"><table class="am-table"><thead><tr><th>Khách hàng</th><th>Số điện thoại</th>'+
        '<th>Số lần mua</th><th>Lần mua gần nhất</th><th>Tổng thanh toán</th></tr></thead><tbody data-customer-results></tbody></table></div>',
      onOpen(form) {
        function render() {
          const term = form.querySelector('[data-customer-search]').value.trim().toLocaleLowerCase('vi');
          const found = people.filter(c=>(c.name+' '+c.phone).toLocaleLowerCase('vi').includes(term));
          form.querySelector('[data-customer-results]').innerHTML = found.map(c=>'<tr><td>'+escape(c.name)+
            (c.purchases>=2?'<small>Khách quay lại</small>':'')+'</td><td>'+escape(c.phone)+'</td><td>'+c.purchases+
            '</td><td>'+escape(c.lastpurchase ? new Date(c.lastpurchase).toLocaleDateString('vi-VN') : '—')+
            '</td><td>'+M.money(c.spent)+'</td></tr>').join('') ||
            '<tr><td colspan="5">Chưa có khách hàng phù hợp.</td></tr>';
        }
        form.querySelector('[data-customer-search]').addEventListener('input',render);
        render();
      }
    });
  }
  window.AtinoCustomers = {fields,bind,read,setCustomers,showList};
})();

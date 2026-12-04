(() => {
  'use strict';

  const integer = new Intl.NumberFormat('vi-VN', {useGrouping: 'always', maximumFractionDigits: 0});
  const format = value => Number.isSafeInteger(value) ? integer.format(value) : '';

  function read(input) {
    const value = input?.value.trim();
    if (!value || !/^\d[\d.]*$/.test(value)) return NaN;
    const amount = Number(value.replaceAll('.', ''));
    return Number.isSafeInteger(amount) ? amount : NaN;
  }

  function set(input, amount) {
    input.value = format(amount);
    validate(input);
  }

  function validate(input) {
    const amount = read(input);
    const min = Number(input.getAttribute('min') ?? 0);
    const max = Number(input.getAttribute('max') ?? Number.MAX_SAFE_INTEGER);
    let error = '';
    if (input.value && !Number.isSafeInteger(amount)) error = 'Nhập số tiền bằng đồng, ví dụ 100.000.';
    else if (amount < min) error = 'Số tiền tối thiểu là ' + format(min) + ' đ.';
    else if (amount > max) error = 'Số tiền tối đa là ' + format(max) + ' đ.';
    input.setCustomValidity(error);
  }

  function formatInput(input) {
    const amount = read(input);
    if (Number.isSafeInteger(amount)) {
      const before=input.value;
      const start=input.selectionStart ?? before.length,end=input.selectionEnd ?? start;
      const left=before.slice(0,start).replace(/\D/g,'').length;
      const right=before.slice(0,end).replace(/\D/g,'').length;
      const direction=input.selectionDirection || 'none';
      const next=format(amount);
      if(next!==before){
        input.value=next;
        const position=count=>{
          if(count===0)return 0;
          let digits=0;for(let index=0;index<next.length;index++)if(/\d/.test(next[index])&&++digits===count)return index+1;
          return next.length;
        };
        if(document.activeElement===input)input.setSelectionRange(start===before.length?next.length:position(left),end===before.length?next.length:position(right),direction);
      }
    }
    validate(input);
  }

  const composing=new WeakSet();
  document.addEventListener('compositionstart',event=>{
    if(event.target.matches?.('[data-money]'))composing.add(event.target);
  },true);
  document.addEventListener('focusin',event=>{
    if(event.target.matches?.('[data-money]'))formatInput(event.target);
  });
  document.addEventListener('input',event=>{
    const input=event.target;
    if(!input.matches?.('[data-money]')||event.isComposing||composing.has(input))return;
    formatInput(input);
  },true);
  document.addEventListener('compositionend',event=>{
    const input=event.target;
    if(!input.matches?.('[data-money]'))return;
    composing.delete(input);formatInput(input);
    input.dispatchEvent(new Event('input',{bubbles:true}));
  },true);

  document.addEventListener('focusout', event => {
    if (event.target.matches?.('[data-money]')) formatInput(event.target);
  });
  document.addEventListener('reset', event => {
    for (const input of event.target.querySelectorAll('[data-money]')) input.setCustomValidity('');
  });

  window.AtinoMoney = {format, read, set};
})();

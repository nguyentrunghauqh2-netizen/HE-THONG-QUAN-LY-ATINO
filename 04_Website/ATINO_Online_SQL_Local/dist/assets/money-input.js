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
    input.value = document.activeElement === input && Number.isSafeInteger(amount) ? String(amount) : format(amount);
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
    if (Number.isSafeInteger(amount)) input.value = format(amount);
    validate(input);
  }

  // Keep the browser and IME in control of the caret while a value is edited.
  document.addEventListener('focusin', event => {
    const input = event.target;
    if (!input.matches?.('[data-money]')) return;
    const amount = read(input);
    if (!Number.isSafeInteger(amount)) return;
    const before = input.value;
    const start = before.slice(0,input.selectionStart ?? before.length).replace(/\D/g,'').length;
    const end = before.slice(0,input.selectionEnd ?? before.length).replace(/\D/g,'').length;
    input.value = String(amount);
    input.setSelectionRange(Math.min(start,input.value.length),Math.min(end,input.value.length));
  });

  document.addEventListener('input', event => {
    const input = event.target;
    if (!input.matches?.('[data-money]')) return;
    if (event.isComposing) return;
    validate(input);
  }, true);

  document.addEventListener('compositionend', event => {
    const input = event.target;
    if (input.matches?.('[data-money]')) validate(input);
  }, true);

  document.addEventListener('focusout', event => {
    if (event.target.matches?.('[data-money]')) formatInput(event.target);
  });
  document.addEventListener('reset', event => {
    for (const input of event.target.querySelectorAll('[data-money]')) input.setCustomValidity('');
  });

  window.AtinoMoney = {format, read, set};
})();

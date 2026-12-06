'use strict';
document.querySelectorAll('tr[data-url]').forEach(row => {
  row.addEventListener('click', event => {
    if (event.target.closest('a,button,input,select') || window.getSelection().toString()) return;
    window.location.assign(row.dataset.url);
  });
});

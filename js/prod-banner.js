(function(){
  if (window.location.pathname.startsWith('/staging/') || window.location.pathname.startsWith('/dev/')) return;
  if (!document.body) {
    document.addEventListener('DOMContentLoaded', arguments.callee);
    return;
  }
  var style = document.createElement('style');
  style.textContent = '.prod-banner{position:fixed;top:0;left:0;right:0;z-index:99999;background:#16a34a;color:#fff;text-align:center;font-size:10px;padding:2px 0;font-family:sans-serif;letter-spacing:0.5px;font-weight:600}';
  document.head.appendChild(style);
  var b = document.createElement('div');
  b.className = 'prod-banner';
  b.textContent = '🟢 AMBIENTE DE PRODUCCIÓN';
  document.body.prepend(b);
  document.body.style.paddingTop = '16px';
})();

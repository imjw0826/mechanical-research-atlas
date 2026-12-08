'use strict';
(() => {
  const root = document.documentElement;
  const media = matchMedia('(prefers-color-scheme: dark)');
  const button = document.getElementById('site-theme');
  const dark = () => root.dataset.theme ? root.dataset.theme === 'dark' : media.matches;
  function label() {
    if (!button) return;
    button.setAttribute('aria-label', `${dark() ? '밝은' : '어두운'} 화면으로 전환`);
    button.setAttribute('aria-pressed', String(dark()));
  }
  button?.addEventListener('click', () => {
    root.dataset.theme = dark() ? 'light' : 'dark';
    try { localStorage.setItem('atlas-theme', root.dataset.theme); } catch (_) { /* optional */ }
    label();
  });
  addEventListener('storage', event => {
    if (event.key !== 'atlas-theme') return;
    if (event.newValue === 'light' || event.newValue === 'dark') root.dataset.theme = event.newValue;
    else delete root.dataset.theme;
    label();
  });
  media.addEventListener('change', label);
  label();
  const header = document.querySelector('.atlas-header');
  if (header) new ResizeObserver(() => {
    root.style.setProperty('--site-header-height', `${header.offsetHeight}px`);
  }).observe(header);
})();

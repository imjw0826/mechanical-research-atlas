'use strict';
(() => {
  const search = document.getElementById('search');
  const track = document.getElementById('track');
  const presentation = document.getElementById('presentation');
  const buttons = [...document.querySelectorAll('[data-category][type="button"]')];
  const groups = [...document.querySelectorAll('.topic-group')].map(el => ({
    el, category: el.dataset.category, count: el.querySelector('.topic-count'),
    papers: [...el.querySelectorAll('.paper')].map(row => ({
      row, tracks: row.dataset.tracks.split(' '), presentations: row.dataset.presentations.split(' '),
      text: row.textContent.normalize('NFKC').toLocaleLowerCase(),
    })),
  }));
  const total = Number(document.body.dataset.total);
  const count = document.getElementById('result-count');
  const reset = document.getElementById('reset');
  let activeCategory = 'all';
  let timer;
  const format = n => n.toLocaleString('en-US');

  function filter() {
    const presentationValue = presentation?.value || 'all';
    const words = search.value.normalize('NFKC').toLocaleLowerCase().trim().split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const group of groups) {
      let groupVisible = 0;
      for (const paper of group.papers) {
        const matchesCategory = activeCategory === 'highlights'
          ? paper.row.hasAttribute('data-highlight')
          : activeCategory === 'all' || activeCategory === group.category;
        const show = matchesCategory
          && (track.value === 'all' || paper.tracks.includes(track.value))
          && (presentationValue === 'all' || paper.presentations.includes(presentationValue))
          && words.every(word => paper.text.includes(word));
        if (paper.row.hidden === show) paper.row.hidden = !show;
        if (show) groupVisible++;
      }
      group.el.hidden = groupVisible === 0;
      group.count.textContent = `${format(groupVisible)}편`;
      visible += groupVisible;
    }
    const active = words.length || activeCategory !== 'all' || track.value !== 'all' || presentationValue !== 'all';
    count.textContent = active ? `${format(visible)} / ${format(total)}편` : `전체 ${format(total)}편`;
    reset.hidden = !active;
    document.getElementById('empty').hidden = visible !== 0;
    for (const button of buttons) button.setAttribute('aria-pressed', String(button.dataset.category === activeCategory));
  }

  function clear() {
    clearTimeout(timer);
    search.value = '';
    track.value = 'all';
    if (presentation) presentation.value = 'all';
    activeCategory = 'all';
    filter();
  }

  search.addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(filter, 100);
  });
  track.addEventListener('change', filter);
  presentation?.addEventListener('change', filter);
  for (const button of buttons) button.addEventListener('click', () => {
    activeCategory = button.dataset.category;
    filter();
  });
  reset.addEventListener('click', clear);
  document.getElementById('empty-reset').addEventListener('click', clear);
  window.addEventListener('keydown', event => {
    if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey
        && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)
        && !document.activeElement.isContentEditable) {
      event.preventDefault(); search.focus();
    }
  });
  function revealHash() {
    const target = document.getElementById(location.hash.slice(1));
    if (target?.classList.contains('paper')) {
      if (target.hidden || target.closest('.topic-group').hidden) clear();
      target.scrollIntoView();
    }
  }
  window.addEventListener('hashchange', revealHash);
  if (location.hash) requestAnimationFrame(revealHash);

  // The complete list is already in HTML. Never fetch a truncated first page.
  document.body.dataset.ready = 'true';
})();

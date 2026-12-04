'use strict';
const search = document.getElementById('search');
const type = document.getElementById('type');
const venues = [...document.querySelectorAll('.venue')];
function filterVenues() {
  const words = search.value.toLocaleLowerCase().trim().split(/\s+/).filter(Boolean);
  let visible = 0;
  for (const venue of venues) {
    venue.hidden = (type.value !== 'all' && venue.dataset.type !== type.value)
      || !words.every(word => venue.dataset.search.includes(word));
    if (!venue.hidden) visible += 1;
  }
  document.getElementById('count').textContent = `${visible}곳 표시`;
  document.getElementById('no-results').hidden = visible > 0;
}
search.addEventListener('input', filterVenues);
type.addEventListener('change', filterVenues);
// A venue link must work even when a prior search hid its target.
function revealHashTarget() {
  const id = location.hash.slice(1);
  const target = document.getElementById(id);
  if (target?.classList.contains('venue') && target.hidden) {
    search.value = '';
    type.value = 'all';
    filterVenues();
    target.scrollIntoView();
  }
}
window.addEventListener('hashchange', revealHashTarget);
document.querySelector('.contents').addEventListener('click', event => {
  const anchor = event.target.closest('a');
  if (anchor?.hash === location.hash) revealHashTarget();
});

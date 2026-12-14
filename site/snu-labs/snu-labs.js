(() => {
  const search = document.getElementById('search');
  const area = document.getElementById('area');
  const industry = document.getElementById('industry');
  const count = document.getElementById('count');
  const empty = document.getElementById('empty');
  const labs = [...document.querySelectorAll('.lab')];
  const params = new URLSearchParams(location.search);
  if (params.get('q')) search.value = params.get('q');
  if (params.get('area')) area.value = params.get('area');
  if (params.get('industry')) industry.value = params.get('industry');
  function apply() {
    const terms = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const lab of labs) {
      const ok = (area.value === 'all' || lab.dataset.area === area.value)
        && (industry.value === 'all' || lab.dataset.industry === industry.value)
        && terms.every((t) => lab.dataset.search.includes(t));
      lab.hidden = !ok;
      if (ok) shown++;
    }
    count.textContent = `${shown}개 연구실 표시`;
    empty.hidden = shown > 0;
    const next = new URLSearchParams();
    if (search.value.trim()) next.set('q', search.value.trim());
    if (area.value !== 'all') next.set('area', area.value);
    if (industry.value !== 'all') next.set('industry', industry.value);
    const qs = next.toString();
    try { history.replaceState(null, '', qs ? `?${qs}${location.hash}` : location.pathname + location.hash); } catch (err) { /* framed preview */ }
  }
  search.addEventListener('input', apply);
  area.addEventListener('change', apply);
  industry.addEventListener('change', apply);
  apply();
})();

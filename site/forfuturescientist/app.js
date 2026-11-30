const $ = selector => document.querySelector(selector);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const safe = url => /^https?:\/\//i.test(url || '') ? url : null;
const params = new URLSearchParams(location.search);
const state = {view:params.get('view') === 'classics' ? 'classics' : 'latest', q:params.get('q') || '', shown:16};
let feed, classics, loadVersion = 0;
const date = iso => new Date(iso).toLocaleDateString('ko-KR', {year:'numeric',month:'long',day:'numeric',timeZone:'UTC'});
const title = paper => paper.headline || paper.title;
const readingURL = paper => `#paper=${encodeURIComponent(paper.id || paper.url)}`;
const stage = paper => paper.kind === 'preprint' ? '프리프린트' : '학술지 논문';
function metadata(paper) {
  return `<div class="paper-meta"><span class="stage">${stage(paper)}</span><span>${esc(paper.venue || paper.source)}</span>${paper.time ? `<time datetime="${esc(paper.time)}">${esc(date(paper.time))}</time>` : ''}${paper.source === 'HF Papers' && paper.points != null ? `<span>HF 추천 ${Number(paper.points).toLocaleString()}</span>` : ''}</div>`;
}
function sync() {
  const p = new URLSearchParams();
  if (state.view === 'classics') p.set('view','classics');
  if (state.q && state.view === 'latest') p.set('q',state.q);
  history.replaceState(null,'',location.pathname + (p.size ? '?' + p : '') + location.hash);
}
function movePill() {
  const selected = $(`.seg button[data-view="${state.view}"]`);
  document.querySelectorAll('.seg button').forEach(b => b.setAttribute('aria-selected',String(b === selected)));
  const pill = $('.seg .pill');
  pill.style.width = selected.offsetWidth + 'px';
  pill.style.transform = `translateX(${selected.offsetLeft}px)`;
}
function paperRow(paper) {
  return `<li class="paper-row"><a class="paper-link" href="${esc(readingURL(paper))}">${metadata(paper)}<h3>${esc(title(paper))}</h3>${paper.headline ? `<div class="original-title" lang="en">${esc(paper.title)}</div>` : ''}${paper.blurb ? `<p>${esc(paper.blurb)}</p>` : ''}<span class="read-label">${paper.explainer ? '논문 해설 읽기' : '논문과 원문 초록 읽기'}</span></a></li>`;
}
function filteredPapers() {
  const q = state.q.toLocaleLowerCase();
  return feed.stories.filter(p => !q || [p.title,p.headline,p.by,p.blurb,p.venue,p.source,p.explainer?.summary].join(' ').toLocaleLowerCase().includes(q));
}
function renderList() {
  const all = filteredPapers();
  const list = state.q ? all : all.filter(p => !state.featured.has(p.id));
  $('#paper-list').innerHTML = list.slice(0,state.shown).map(paperRow).join('') || '<li class="empty">검색 결과가 없습니다. 다른 제목이나 저자 이름으로 찾아보세요.</li>';
  $('#more').innerHTML = list.length > state.shown ? `<button class="btn" id="morebtn">논문 더 보기 · ${list.length-state.shown}편</button>` : '';
  $('#result-count').textContent = state.q ? `${all.length}편의 검색 결과` : '논문 더 읽기';
}
function renderLatest() {
  document.title = 'forfuturescientist — 요즘 주목받는 논문';
  const explained = feed.stories.filter(p => p.explainer);
  const lead = explained[0] || feed.stories[0];
  const side = (explained.length > 1 ? explained : feed.stories).filter(p => p !== lead).slice(0,2);
  state.featured = new Set([lead,...side].filter(Boolean).map(p => p.id));
  $('#main').innerHTML = `<div class="view-in"><div class="reading-intro"><div><h1>요즘, 어떤 논문이 재밌을까?</h1><p>눈길을 끄는 질문에서 시작해, 연구가 밝힌 것과 아직 모르는 것까지.</p><p class="feed-note">한국어 해설 ${explained.length}편 · 최근 논문 ${feed.stories.length}편 · <a href="process.html?doc=collection">수집·선정 기준</a></p></div><time class="edition-date" datetime="${esc(feed.generated)}">${esc(date(feed.generated))}</time></div>
    ${lead ? `<section class="paper-lead" aria-label="최근 주목받는 논문"><a class="spotlight paper-link" href="${esc(readingURL(lead))}"><span class="paper-label">지금 읽어볼 논문</span><h2>${esc(title(lead))}</h2><p class="summary">${esc(lead.blurb || '')}</p>${metadata(lead)}<span class="read-label">${lead.explainer ? '논문 해설 읽기' : '원문 초록 읽기'}</span></a><div class="featured-papers">${side.map(p => `<a class="paper-link" href="${esc(readingURL(p))}">${metadata(p)}<h3>${esc(title(p))}</h3><p>${esc(p.blurb || '')}</p></a>`).join('')}</div></section>` : '<p class="empty">최근 논문을 준비하고 있습니다.</p>'}
    <div class="paper-toolbar"><h2 id="result-count">논문 더 읽기</h2><label class="search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="q" type="search" aria-label="논문 검색" placeholder="제목, 저자, 궁금한 연구 검색" autocomplete="off" value="${esc(state.q)}"></label></div><ol class="paper-list" id="paper-list"></ol><div class="more" id="more"></div></div>`;
  renderList();
  $('#q').addEventListener('input', e => {state.q=e.target.value.trim();state.shown=16;sync();renderList();});
}
function renderPaper(paper) {
  document.title = `${title(paper)} — forfuturescientist`;
  const e = paper.explainer;
  const abstract = paper.abstract || ((paper.blurb || '').length > 180 ? paper.blurb : '');
  const blocks = e?.sections || [{title:abstract ? '원문 초록' : '논문 정보',body:abstract || '아래 논문 원문에서 연구의 초록과 실험 조건을 확인할 수 있습니다.'}];
  $('#main').innerHTML = `<article class="reader view-in"><a class="back-link" href="#">논문 목록으로</a>${metadata(paper)}<h1>${esc(title(paper))}</h1>${paper.headline ? `<p class="original-title" lang="en">${esc(paper.title)}</p>` : ''}${paper.by ? `<p class="original-title">${esc(paper.by)}</p>` : ''}${e ? `<p class="standfirst">${esc(e.summary)}</p>` : ''}
    ${blocks.map(block => `<section><h2>${esc(block.title)}</h2>${(Array.isArray(block.body) ? block.body : [block.body]).map(p => `<p>${esc(p)}</p>`).join('')}</section>`).join('')}
    ${paper.kind === 'preprint' ? '<p class="preprint-note">프리프린트로 공개된 연구입니다. 동료 심사와 후속 검증에 따라 해석이나 결과가 달라질 수 있습니다.</p>' : ''}
    <div class="paper-reference"><h2>이 글이 소개한 논문</h2><p lang="en">${esc(paper.title)}</p><p>${esc(paper.by || '')}${paper.time ? ' · '+esc(date(paper.time)) : ''}</p>${safe(paper.url) ? `<a href="${esc(paper.url)}" target="_blank" rel="noopener">논문 원문 읽기</a>` : ''}${safe(paper.discussion) ? `<a href="${esc(paper.discussion)}" target="_blank" rel="noopener">연구자들의 반응 보기</a>` : ''}${(e?.sources || []).filter(s => safe(s.url) && s.url !== paper.url).map(s => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a>`).join('')}${e?.checked_at ? `<p>원문 확인 ${esc(date(e.checked_at))} · 수치와 조건은 논문이 보고한 범위입니다.</p>` : ''}</div></article>`;
}
const ERAS=[['1949년까지','연구의 기초',0,1949],['1950년대','계산의 시작',1950,1959],['1960년대','새로운 방법',1960,1969],['1970–80년대','현대 공학의 틀',1970,1989],['1990년 이후','데이터와 지능',1990,9999]];
function renderClassics() {
  document.title = '고전 논문 — forfuturescientist';
  const sorted = [...classics].sort((a,b)=>a.year-b.year);
  $('#main').innerHTML = `<div class="view-in"><div class="reading-intro"><div><h1>지금도 읽히는 이유가 있는 논문.</h1><p>새로운 연구를 이해하는 데 도움이 되는 고전 ${classics.length}편.</p></div></div>${ERAS.map(([label,sub,a,b])=>{const list=sorted.filter(p=>p.year>=a&&p.year<=b);return list.length ? `<section class="era"><h3><b>${label}</b><span>${sub}</span></h3><div class="cgrid">${list.map(p=>`<details class="ccard" style="--tc:var(--brand)"><summary><div class="top"><span class="yr">${esc(p.year)}</span><span class="cites">인용 ${Number(p.cited_by||0).toLocaleString()}</span></div><h4>${esc(p.headline)}</h4><div class="en">${esc(p.title)} · ${esc(p.venue)}</div></summary><div class="body"><p>${esc(p.summary)}</p><p class="why"><b>왜 아직 중요한가</b>${esc(p.why)}</p><div class="links">${(p.sources||[]).filter(s=>safe(s.url)).map(s=>`<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a>`).join('')}</div></div></details>`).join('')}</div></section>` : '';}).join('')}</div>`;
}
async function readJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error('데이터를 가져오지 못했습니다. 잠시 후 다시 시도해주세요.');
  return response.json();
}
async function show() {
  const version = ++loadVersion;
  movePill();sync();
  try {
    if (state.view === 'classics') {
      classics ??= await readJSON('feed/classics.json');
      if(version===loadVersion) renderClassics();
    } else {
      feed ??= await readJSON('feed/latest.json');
      if(version!==loadVersion)return;
      const hash = new URLSearchParams(location.hash.slice(1));
      const selected = hash.get('paper');
      const paper = selected && feed.stories.find(p => (p.id || p.url) === selected);
      if(paper)renderPaper(paper);
      else if(selected)$('#main').innerHTML='<div class="reader"><a class="back-link" href="#">논문 목록으로</a><p>이 논문은 최근 목록에 없습니다. 목록에서 다른 논문을 읽어보세요.</p></div>';
      else renderLatest();
    }
  } catch(error) {if(version===loadVersion)$('#main').innerHTML=`<p class="empty" role="alert">${esc(error.message)}</p>`;}
}
$('.seg').addEventListener('click', e => {
  const button=e.target.closest('button[data-view]');if(!button)return;
  state.view=button.dataset.view;history.replaceState(null,'',location.pathname);scrollTo(0,0);show();
});
document.addEventListener('click', e => {if(e.target.id==='morebtn'){state.shown+=16;renderList();}});
addEventListener('hashchange',()=>{state.view='latest';scrollTo(0,0);show();});
document.addEventListener('keydown',e=>{const q=$('#q');if(e.key==='/'&&q&&!/INPUT|TEXTAREA/.test(document.activeElement.tagName)){e.preventDefault();q.focus();}});
$('#theme').addEventListener('click',()=>{
  const root=document.documentElement;const dark=root.dataset.theme ? root.dataset.theme==='dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  root.dataset.theme=dark?'light':'dark';try{localStorage.setItem('ffs-theme',root.dataset.theme);}catch{}
});
try{const theme=localStorage.getItem('ffs-theme');if(theme)document.documentElement.dataset.theme=theme;}catch{}
addEventListener('resize',movePill);document.fonts?.ready.then(movePill);show();

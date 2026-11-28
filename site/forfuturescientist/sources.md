# forfuturescientist — 정보원 조사 (sources)

- 확인일: **2026-11-24** (모든 검증은 이 날짜에 curl로 실제 호출)
- 방법: `curl -g -s -L -A "EngineeringPulse-research/0.1" --max-time 30` 로 호출해 HTTP 상태·Content-Type·본문을 확인. 본문까지 파싱해 최신 항목 날짜를 확인한 경우 "내용 확인"으로 표시. 찾기 어려운 RSS URL(JFM, ASME, engrXiv, ICRA/IROS 수상 페이지)은 Aside 브라우저로 사이트를 직접 탐색해 찾은 뒤 curl로 다시 검증.
- API 키 없이 동작하는 것만 "성공"으로 셈. 요청에는 개인정보(이메일 등)를 넣지 않음. OpenAlex·Crossref는 `mailto=` 파라미터를 넣으면 polite pool을 쓸 수 있으나, 운영 시 프로젝트 공용 주소를 따로 정해 넣을 것.
- 스키마 연결: `kind`(latest/classic/trend/brief), `area`, `paper{doi,cited_by}`, `signals[]`, `sources[]` — `docs/forfuturescientist/SCHEMA.md` 참고.

**집계: 시도 엔드포인트 95개 → 성공 61개 (항목이 1개뿐인 ASME RSS 2개 포함) / 실패·제한 34개** (실패도 아래 표에 모두 기재)

신뢰도 기준: **A** = 1차 출처(출판사·학회·공식 API) / **B** = 신뢰할 만한 2차(언론·보도자료·대형 집계) / **C** = 참고 신호(소셜·커뮤니티, 사실 확인 필요)

---

## 1. 논문 메타데이터 API

| 이름 | URL / 엔드포인트 | 접근방식 | 검증결과 (2026-11-24) | 뉴스 용도 | 신뢰도 |
|---|---|---|---|---|---|
| OpenAlex works (토픽+기간+인용순) | `https://api.openalex.org/works?filter=from_publication_date:2026-10-25,topics.id:T10586&sort=cited_by_count:desc&per-page=5` | REST JSON, 키 불필요 (일 10만 호출) | ✅ 200, 915건, 최상위 "Control Barrier Functions for Collision Avoidance…" (2026-11-02, 인용 20). T10586 = Robotic Path Planning Algorithms | `latest` 후보 선정: 최근 30일 분야별 인용 상위. `paper.cited_by` 채움 | A |
| OpenAlex works (키워드 검색) | `https://api.openalex.org/works?search=soft%20robot&filter=from_publication_date:2026-11-01&sort=cited_by_count:desc&per-page=5` | REST JSON | ✅ 200, 내용 확인 | 키워드별 `latest`; `publication_year` 필터+인용순으로 `classic` 후보 | A |
| Crossref works (ISSN+기간) | `https://api.crossref.org/works?filter=from-pub-date:2026-11-01,issn:0022-1120&sort=published&order=desc&rows=5` | REST JSON, 키 불필요 | ✅ 200, JFM 64건 (예: "Dynamic mixed turbulence modelling…") | 저널 RSS가 막힌 곳(JFM 등)의 대체 최신호. DOI 확정 | A |
| Crossref journals (IJHMT) | `https://api.crossref.org/journals/0017-9310/works?sort=published&order=desc&rows=3` | REST JSON | ✅ 200 | 열전달 `thermal` 최신 | A |
| Crossref journals (ASME J. Mech. Des.) | `https://api.crossref.org/journals/1050-0472/works?sort=published&order=desc&rows=3` | REST JSON | ✅ 200, "Spectral Clustering for Large-Scale Design Structure…" | ASME 저널 최신 (ASME RSS 빈약하므로 이쪽이 주력) | A |
| Crossref journals (Science Robotics) | `https://api.crossref.org/journals/2470-9476/works?sort=published&order=desc&rows=3` | REST JSON | ✅ 200 | RSS 보조 | A |
| Semantic Scholar bulk search | `https://api.semanticscholar.org/graph/v1/paper/search/bulk?query=turbulence&publicationDateOrYear=2026-11-01:&fields=title,citationCount&sort=citationCount:desc` | REST JSON, 키 없이 공용 풀 | ✅ 200, 586건 | 인용수·TLDR 보조, 다른 소스 교차검증 | A |
| Semantic Scholar relevance search | `https://api.semanticscholar.org/graph/v1/paper/search?query=soft+robotics&year=2026&fields=title,citationCount&limit=5` | REST JSON | ❌ 429 (3회 시도 모두, 키 없는 공용 풀 한도 초과) | 키 받기 전엔 쓰지 말 것 (bulk 쪽 사용) | A |
| arXiv API (cs.RO) | `http://export.arxiv.org/api/query?search_query=cat:cs.RO&sortBy=submittedDate&sortOrder=descending&max_results=5` | Atom XML, 키 불필요 (3초 간격 권장) | ✅ 200, 최신 "Tacinf: A Unified Tactile Infrastructure…" (2026-11-24) | 프리프린트 `latest` (robotics) | A |
| arXiv API (다중 카테고리) | `https://export.arxiv.org/api/query?search_query=cat:eess.SY+OR+cat:physics.flu-dyn+OR+cat:cond-mat.mtrl-sci&sortBy=submittedDate&sortOrder=descending&max_results=5` | Atom XML | ✅ 200 | dynamics / fluids / materials | A |
| arXiv RSS (cs.RO) | `https://rss.arxiv.org/rss/cs.RO` | RSS | ✅ 200, 125건, 2026-11-23자 | 매일 신규 목록 일괄 수집 | A |
| arXiv RSS (physics.flu-dyn) | `https://rss.arxiv.org/rss/physics.flu-dyn` | RSS | ✅ 200 | fluids 일일 목록 (eess.SY, cond-mat.mtrl-sci, physics.app-ph도 동일 패턴) | A |
| bioRxiv details API | `https://api.biorxiv.org/details/biorxiv/2026-11-17/2026-11-24/0` | REST JSON | ✅ 200, 1561건 (category 필드로 bioengineering 필터 필요) | `bio` 영역 프리프린트 | A |
| bioRxiv 주제 RSS (추정 URL) | `https://connect.biorxiv.org/biorxiv_xml/bioengineering` | RSS | ❌ 404 | — (API 사용) | — |
| Europe PMC search | `https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=%22soft%20robot%22%20AND%20FIRST_PDATE:[2026-11-01%20TO%202026-11-24]&format=json&pageSize=5` | REST JSON | ✅ 200, 9건 ("Adaptive dual-programming magnetic soft robot…") | 의공학·바이오메카닉스 보조 (curl `-g` 필수: 대괄호) | A |
| engrXiv RSS (현 플랫폼) | `https://engrxiv.org/gateway/plugin/WebFeedGatewayPlugin/rss2` | RSS (Aside로 발견) | ✅ 200, 최신 2026-11-23 (데이터센터 냉각, EHD 추진기 등) | 기계공학 프리프린트 — 이 프로젝트와 가장 직접 관련 | B (동료심사 전) |
| engrXiv OAI-PMH | `https://engrxiv.org/index.php/engrxiv/oai?verb=Identify` | OAI-PMH XML | ✅ 200, repositoryName "Engineering Archive" | `ListRecords&metadataPrefix=oai_dc&from=` 로 증분 수집 | B |
| engrXiv (구 OSF) | `https://api.osf.io/v2/preprints/?filter[provider]=engrxiv&page[size]=5` | REST JSON | ⚠️ 200이지만 최신 항목이 2022-01 → **이전 종료, 사용 금지** | — | — |
| engrXiv OAI (추정 URL) | `https://engrxiv.org/api/oai/?verb=ListRecords&metadataPrefix=oai_dc` | — | ❌ 404 | — | — |
| OpenReview API | `https://api2.openreview.net/notes?invitation=ICLR.cc/2026/Conference/-/Submission&limit=1` | REST JSON | ❌ 403 (비로그인 차단) | — | — |
| dblp search API | `https://dblp.org/search/publ/api?q=venue:ICRA%20year:2026&format=json&h=3` | REST JSON | ❌ 202 + "Making sure you're not a bot!" 챌린지 페이지 | 학회 논문 목록용이었으나 현재 자동화 불가 | — |

## 2. 저널 최신호 RSS

| 이름 | URL / 엔드포인트 | 접근방식 | 검증결과 (2026-11-24) | 뉴스 용도 | 신뢰도 |
|---|---|---|---|---|---|
| Nature | `https://www.nature.com/nature.rss` | RSS | ✅ 200, 75건, 2026-11-23 | 최상위 저널 `latest` + 뉴스 기사 혼재 | A |
| Nature Energy | `https://www.nature.com/nenergy.rss` | RSS | ✅ 200, 2026-11-23 | thermal / 에너지 | A |
| Nature Materials | `https://www.nature.com/nmat.rss` | RSS | ✅ 200 | materials | A |
| Communications Engineering | `https://www.nature.com/commseng.rss` | RSS | ✅ 200 | 공학 전반 | A |
| Nature Machine Intelligence | `https://www.nature.com/natmachintell.rss` | RSS | ✅ 200 | ai / robotics | A |
| Nature 주제: Engineering | `https://www.nature.com/subjects/engineering.rss` | RSS | ✅ 200 | 포트폴리오 전체에서 공학 주제만 | A |
| Nature 주제: Mechanical engineering | `https://www.nature.com/subjects/mechanical-engineering.rss` | RSS | ✅ 200 | 기계공학 주제 직행 — 우선순위 높음 | A |
| Nature News (추정 URL) | `https://www.nature.com/nature/articles?type=news&format=rss` | — | ❌ 200이지만 HTML 반환 (RSS 아님) | nature.rss 안의 news 항목으로 대체 | — |
| Science | `https://www.science.org/action/showFeed?type=etoc&feed=rss&jc=science` | RSS | ✅ 200, 35건, 2026-11-19 (주간) | 주간 `latest` | A |
| Science Robotics | `https://www.science.org/action/showFeed?type=etoc&feed=rss&jc=scirobotics` | RSS | ✅ 200, 6건, 2026-11-11 (월간) | robotics | A |
| Science Advances | `https://www.science.org/action/showFeed?type=etoc&feed=rss&jc=sciadv` | RSS | ✅ 200 | 공학 전반 | A |
| PNAS | `https://www.pnas.org/action/showFeed?type=etoc&feed=rss&jc=pnas` | RSS | ✅ 200 | 공학·응용물리 | A |
| Int. J. Heat Mass Transfer | `https://rss.sciencedirect.com/publication/science/00179310` | RSS (ScienceDirect, ISSN 숫자) | ✅ 200, 100건 | thermal | A |
| J. Mech. Phys. Solids | `https://rss.sciencedirect.com/publication/science/00225096` | RSS | ✅ 200 | solids (Elsevier 저널은 같은 패턴으로 ISSN만 바꿈) | A |
| IEEE T-RO | `https://ieeexplore.ieee.org/rss/TOC8860.XML` | RSS | ✅ 200, 50건 | robotics | A |
| IEEE RA-L | `https://ieeexplore.ieee.org/rss/TOC7083369.XML` | RSS | ✅ 200, 50건 | robotics | A |
| Advanced Materials | `https://onlinelibrary.wiley.com/feed/15214095/most-recent` | RSS | ✅ 200, 2026-11-23 (2.7 MB, 크다) | materials | A |
| ASME J. Mech. Des. (Open Issue) | `https://asmedigitalcollection.asme.org/rss/site_1000029/LatestOpenIssueArticles_1000016.xml` | RSS (Aside로 발견) | ⚠️ 200이지만 항목 1개뿐 | 빈약함 → Crossref ISSN 1050-0472 사용 | A |
| ASME J. Heat Mass Transfer (Open Issue) | `https://asmedigitalcollection.asme.org/rss/site_1000025/LatestOpenIssueArticles_1000014.xml` | RSS (Aside로 발견) | ⚠️ 200, 항목 1개 | Crossref로 대체 | A |
| ASME (추정 URL) | `https://asmedigitalcollection.asme.org/rss/site_1000143/1000097.xml` | — | ❌ 404 | — | — |
| J. Fluid Mechanics (Cambridge) | `https://www.cambridge.org/core/rss/product/id/1F51BCFAA50101CAF5CB9A20F8DEA3E4` | RSS (Aside로 URL 확인) | ❌ 403 (curl·봇 UA 차단; 브라우저에서도 503 발생) | Crossref `issn:0022-1120` 로 대체 (✅ 검증됨) | A |
| J. Fluid Mechanics (추정 URL) | `https://www.cambridge.org/core/rss/product/id/D8D2E8A7…` | — | ❌ 403 | — | — |

## 3. 트렌드 신호

| 이름 | URL / 엔드포인트 | 접근방식 | 검증결과 (2026-11-24) | 뉴스 용도 | 신뢰도 |
|---|---|---|---|---|---|
| Hugging Face Daily Papers API | `https://huggingface.co/api/daily_papers?limit=5` | REST JSON, 키 불필요 | ✅ 200, 2026-11-21 항목, upvotes 포함 | `ai`/robotics 화제 논문, upvotes → `signals` | B |
| Hugging Face Papers 페이지 | `https://huggingface.co/papers` | HTML | ✅ 200 | 사람이 보는 확인용 | B |
| Papers with Code | `https://paperswithcode.com/api/v1/papers/` | — | ❌ HF "Trending Papers"로 리다이렉트 (API 종료) | HF API로 대체 | — |
| Altmetric API v1 | `https://api.altmetric.com/v1/doi/10.1038/nature14539` | REST | ❌ 403: "As of 10 November 2025, all users need an API key" | 키 받으면 주목도 점수용. 지금은 불가 | — |
| Altmetric API (arXiv ID) | `https://api.altmetric.com/v1/arxiv/2401.00001` | REST | ❌ 403 (같은 이유) | — | — |
| Altmetric details 페이지 | `https://www.altmetric.com/details/doi/10.1038/nature14539` | HTML | ✅ 200 | 사람이 확인하는 링크로 `sources`에 넣는 정도 (스크래핑 X) | B |
| Google Scholar Metrics (Robotics) | `https://scholar.google.com/citations?view_op=top_venues&hl=en&vq=eng_robotics` | HTML, API 없음 | ✅ 200, 상위 venue 표 확인 | 연 1회 갱신 → venue 비중 판단 참고. 자동 스크래핑은 약관상 피하고 수동 확인 | B |
| Google Scholar Metrics (Mech. Eng.) | `https://scholar.google.com/citations?view_op=top_venues&hl=en&vq=eng_mechanicalengineering` | HTML | ✅ 200 | 위와 같음 | B |
| Nature Index Research Leaders | `https://www.nature.com/nature-index/research-leaders` | HTML, API 없음 | ✅ 200 | 기관 랭킹 기사(분기 1회 `brief`) | B |
| Wikimedia Pageviews top | `https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/2026/11/23` | REST JSON | ✅ 200 | 상위는 일반 화제라 그대로는 못 씀. `per-article` 엔드포인트로 특정 개념(예: "Soft robotics") 조회수 급증 감지용 | C |
| Hacker News (Algolia) 점수 필터 | `https://hn.algolia.com/api/v1/search?query=robot&tags=story&numericFilters=created_at_i%3E1763400000,points%3E50` | REST JSON | ✅ 200, 232건 (예: "Gemini Robotics 2…" 620점) | 기술 커뮤니티 화제도 → `signals` | C |
| Hacker News (Algolia) 미인코딩 | 위와 같으나 `>` 를 인코딩하지 않음 | — | ❌ 400 (`%3E` 로 인코딩해야 함) | — | — |
| ICRA 2026 Awards | `https://2026.ieee-icra.org/awards/` | HTML (Aside로 발견) | ✅ 200, Best Paper 결선 목록 | 학회 수상작 `trend`/`brief` (연 1회) | A |
| IROS 2026 Awards | `https://2026.ieee-iros.org/program/awards` | HTML (Aside로 발견) | ✅ 200, 부문·결선 목록 | 같음 | A |

## 4. 뉴스

| 이름 | URL / 엔드포인트 | 접근방식 | 검증결과 (2026-11-24) | 뉴스 용도 | 신뢰도 |
|---|---|---|---|---|---|
| IEEE Spectrum 전체 | `https://spectrum.ieee.org/feeds/feed.rss` | RSS | ✅ 200, 2026-11-23 | 공학 뉴스 → `signals: "IEEE Spectrum 보도"` | B |
| IEEE Spectrum Robotics | `https://spectrum.ieee.org/feeds/topic/robotics.rss` | RSS | ✅ 200 | robotics | B |
| MIT News 기계공학과 | `https://news.mit.edu/rss/topic/mechanical-engineering` | RSS | ✅ 200, 2026-11-20 ("physically consistent AI models of chaotic systems") | 연구실 발 보도 → 원 논문 DOI 추적 | B |
| MIT News 공대 | `https://news.mit.edu/rss/school/engineering` | RSS | ✅ 200 | 같음 | B |
| TechXplore 전체 | `https://techxplore.com/rss-feed/` | RSS | ✅ 200, 30건, 2026-11-23 | 공학 보도자료 집계 | B |
| TechXplore Robotics | `https://techxplore.com/rss-feed/robotics-news/` | RSS | ✅ 200 | robotics | B |
| Phys.org 기술 | `https://phys.org/rss-feed/technology-news/` | RSS | ✅ 200 | 같음 | B |
| Phys.org 전체 | `https://phys.org/rss-feed/` | RSS | ✅ 200 | materials/fluids 물리 쪽 | B |
| Phys.org engineering (추정 URL) | `https://phys.org/rss-feed/technology-news/engineering/` | — | ❌ 404 | TechXplore로 대체 | — |
| ScienceDaily Engineering | `https://www.sciencedaily.com/rss/matter_energy/engineering.xml` | RSS | ✅ 200, 62건, 2026-11-23 | 보도자료 기반 | B |
| ScienceDaily Robotics | `https://www.sciencedaily.com/rss/computers_math/robotics.xml` | RSS | ✅ 200 | robotics | B |
| Quanta Magazine | `https://api.quantamagazine.org/feed/` | RSS | ✅ 200, 2026-11-23 | 해설형 기사 (`trend` 배경 자료) | B |
| EurekAlert! (4개 URL 시도) | `/rss/technology_engineering.xml`, `/rss.xml`, `/rss/technology_engineering`, `/news-releases/browse/all/technology_engineering/rss` | — | ❌ 모두 404. Aside로 사이트·FAQ를 탐색했지만 공개 RSS 링크 없음 | 현재 사용 불가 (Phys.org/ScienceDaily가 대부분 다시 실음) | — |
| HelloDD 대덕넷 | `https://www.hellodd.com/rss/allArticle.xml` | RSS | ✅ 200, 2026-11-24 | 국내 출연연·KAIST 연구 성과 | B |
| ZDNet Korea | `https://feeds.feedburner.com/zdkorea` | RSS | ✅ 200 | 국내 로봇·제조 산업 동향 | B |
| 동아사이언스 (3개 URL 시도) | `/rss` (404), `/feed` (404), `/news.php?rss` (200이지만 HTML) | — | ❌ 공개 RSS 없음 (Aside 탐색에서도 못 찾음) | 수동 참고만 | — |
| 사이언스타임즈 (2개 URL 시도) | `https://www.sciencetimes.co.kr/feed/`, `/rss/` | — | ❌ 404 (Aside 탐색에서도 못 찾음) | — | — |
| 연합뉴스 IT/과학 (추정 URL) | `https://www.yna.co.kr/rss/it.xml` | — | ❌ 404 | — | — |

## 5. 소셜 (비로그인 접근 가능 여부)

| 이름 | URL / 엔드포인트 | 비로그인 접근 | 검증결과 (2026-11-24) | 뉴스 용도 | 신뢰도 |
|---|---|---|---|---|---|
| Bluesky 검색 (api.bsky.app) | `https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?q=robotics&limit=5` | **가능** | ✅ 200, 5건 | 키워드·DOI 언급 수 → `signals` | C |
| Bluesky 검색 (public.api) | `https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts?q=arxiv%20robotics&limit=5` | 불가 (이 호스트만 막힘) | ❌ 403 | api.bsky.app 사용 | — |
| Bluesky 작성자 피드 | `https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor=nature.com&limit=3` | **가능** | ✅ 200, 2026-11-23 게시물 | 저널·언론 공식 계정 모니터링 | B |
| Bluesky 프로필 | `https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor=sciencemagazine.bsky.social` | **가능** | ✅ 200 | 계정 확인 | — |
| Mastodon 해시태그 | `https://mastodon.social/api/v1/timelines/tag/robotics?limit=5` | **가능** | ✅ 200, 2026-11-24 | 연구자 커뮤니티 보조 신호 | C |
| Hacker News Algolia (최신순) | `https://hn.algolia.com/api/v1/search_by_date?query=arxiv.org&tags=story&hitsPerPage=5` | **가능** | ✅ 200, 2026-11-24 | arXiv 링크가 걸린 화제 글 | C |
| Reddit JSON (www) | `https://www.reddit.com/r/robotics/top.json?t=day&limit=5` | 불가 | ❌ 403 | — | — |
| Reddit JSON (old) | `https://old.reddit.com/r/robotics/top.json?t=day&limit=5` (r/engineering도 같음) | 불가 | ❌ 200이지만 "Welcome to Reddit" 차단 페이지 (2개 서브레딧) | OAuth 앱 등록 필요 | — |
| Reddit RSS | `https://www.reddit.com/r/MechanicalEngineering/top/.rss?t=week` (r/robotics도 같음) | 불가 | ❌ 404 (2건) | — | — |
| X API v2 | `https://api.x.com/2/tweets/search/recent?query=arxiv` | 불가 (유료 Bearer 토큰) | ❌ 401 | — | — |
| X syndication 타임라인 | `https://syndication.twitter.com/srv/timeline-profile/screen-name/NatureNews` | 사실상 불가 | ❌ 200이지만 내용 없는 JS 껍데기 | — | — |
| Nitter RSS | `https://nitter.net/NatureNews/rss` | 불가 | ❌ 410 Gone | — | — |

> 소셜 결론: 키 없이 쓸 수 있는 건 **Bluesky(api.bsky.app), Mastodon, Hacker News**뿐. X와 Reddit은 비로그인으로 막혀 있다. "X에서 화제" 같은 신호는 자동 수집할 수 없으니 사람이 확인했을 때만 적는다.

---

## 매일 수집 우선순위 Top 10

| # | 소스 | 이유 | 채우는 필드 |
|---|---|---|---|
| 1 | OpenAlex (분야 토픽 × 최근 30일 × 인용순) | 무료, 9개 area 전부 커버, 인용수 제공 | `latest` 후보, `paper.*`, `cited_by` |
| 2 | arXiv RSS (cs.RO, eess.SY, physics.flu-dyn, cond-mat.mtrl-sci, physics.app-ph) | 매일 새 프리프린트 | `latest` (프리프린트) |
| 3 | Nature 주제 RSS (mechanical-engineering, engineering) + nature.rss | 최상위 저널 + Nature 뉴스 보도 여부 | `latest`, `signals` |
| 4 | Science / Science Robotics / Science Advances eTOC RSS | 최상위 저널 | `latest` |
| 5 | Crossref (저널 ISSN 목록: JFM 0022-1120, IJHMT 0017-9310, JMPS 0022-5096, ASME JMD 1050-0472 …) | RSS가 막히거나 빈약한 핵심 기계공학 저널을 한 방식으로 처리 | `latest`, DOI 확정 |
| 6 | IEEE T-RO / RA-L RSS | 로보틱스 핵심 저널 | `latest` (robotics) |
| 7 | MIT News 기계공학 + TechXplore + IEEE Spectrum RSS | 일반 독자용 보도 = 기사 헤드라인 소재 + 화제성 근거 | `signals`, `sources` |
| 8 | Hugging Face Daily Papers API | AI·로봇 학습 화제 논문 + upvotes | `ai` area, `signals` |
| 9 | engrXiv RSS | 기계공학 전용 프리프린트 | `latest` (B 신뢰도 표기) |
| 10 | HN Algolia + Bluesky 검색 (DOI/arXiv ID로 조회) | 논문 단위 소셜 화제도 | `signals` |

`classic`(오늘의 고전)은 매일 수집하지 않아도 된다: OpenAlex `filter=publication_year:<1990,topics.id:…&sort=cited_by_count:desc` 결과를 한 번 받아 풀로 쌓아 두고 돌려 쓴다.

### 예시 curl / 쿼리

```bash
UA="EngineeringPulse/0.1"
SINCE=$(date -v-30d +%F)   # macOS; Linux는 date -d '30 days ago' +%F

# 1) OpenAlex: 로봇 경로계획 토픽, 최근 30일, 인용순
curl -s -A "$UA" "https://api.openalex.org/works?filter=from_publication_date:$SINCE,topics.id:T10586&sort=cited_by_count:desc&per-page=10&select=id,doi,title,publication_date,cited_by_count,primary_location,authorships"

# 1b) 오늘의 고전 후보 풀
curl -s -A "$UA" "https://api.openalex.org/works?filter=publication_year:1950-1990,topics.id:T10586&sort=cited_by_count:desc&per-page=25"

# 2) arXiv 일일 RSS (카테고리는 + 로 묶을 수 있음)
curl -s -A "$UA" "https://rss.arxiv.org/rss/cs.RO+eess.SY+physics.flu-dyn+cond-mat.mtrl-sci"

# 3) Nature 기계공학 주제
curl -s -A "$UA" "https://www.nature.com/subjects/mechanical-engineering.rss"

# 4) Science Robotics
curl -s -A "$UA" "https://www.science.org/action/showFeed?type=etoc&feed=rss&jc=scirobotics"

# 5) Crossref: JFM 이번 달 논문
curl -s -A "$UA" "https://api.crossref.org/works?filter=issn:0022-1120,from-pub-date:$SINCE&sort=published&order=desc&rows=20&select=DOI,title,author,published,container-title"

# 6) IEEE RA-L
curl -s -A "$UA" "https://ieeexplore.ieee.org/rss/TOC7083369.XML"

# 7) MIT News 기계공학
curl -s -A "$UA" "https://news.mit.edu/rss/topic/mechanical-engineering"

# 8) Hugging Face Daily Papers (날짜 지정 가능)
curl -s -A "$UA" "https://huggingface.co/api/daily_papers?date=2026-11-21&limit=50"

# 9) engrXiv
curl -s -A "$UA" "https://engrxiv.org/gateway/plugin/WebFeedGatewayPlugin/rss2"

# 10) 특정 논문의 소셜 화제도 (arXiv ID 또는 DOI로 검색)
curl -s -A "$UA" "https://hn.algolia.com/api/v1/search?query=2611.12345&tags=story"
curl -s -A "$UA" "https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?q=2611.12345&limit=25"
```

### 운영 시 주의
- `[ ]` 가 들어간 URL(Europe PMC, OSF)은 curl에 `-g` 를 붙여야 한다. 안 붙이면 glob으로 해석돼 요청이 실패한다.
- HN Algolia `numericFilters` 의 `>` 는 `%3E` 로 인코딩해야 한다 (안 하면 400).
- Semantic Scholar 일반 검색은 키 없이는 계속 429가 난다. bulk 엔드포인트를 쓰거나 무료 키를 신청할 것.
- Advanced Materials RSS는 2.7 MB라 하루 한 번만 받을 것. arXiv는 요청 간 3초 이상 간격을 둘 것.
- Altmetric은 2025-11-10부터 모든 API에 키가 필요하다. 키 없이는 주목도 점수를 쓸 수 없다.

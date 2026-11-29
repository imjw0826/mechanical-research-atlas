# 뉴스와 최신 논문은 어떻게 모이나

> forfuturescientist '최신' 화면의 수집 설명서입니다. 어떤 출처에서 무엇을 가져오는지, 어떻게 거르고 합치는지, 순위를 어떻게 매기는지, 언제 갱신되는지를 적었습니다.
> 모든 과정은 `scripts/forfuturescientist_feed.py` 한 파일에서 자동으로 돌아갑니다. 사람이나 AI가 기사를 고르거나 고쳐 쓰지 않습니다.

## 한눈에 보기

1. **06:00 KST**: GitHub Actions가 수집 스크립트를 실행합니다.
2. **수집(약 30초)**: 해커뉴스, Hugging Face Papers, arXiv, 학술지와 과학 뉴스 RSS 24곳을 동시에 읽습니다. 모두 API 키가 필요 없는 공개 창구입니다.
3. **거르기**: 과학·공학과 관계없는 글, 정정 공지, 날짜가 이상한 글을 뺍니다.
4. **합치기**: 같은 논문이나 기사가 여러 곳에 나오면 하나로 묶고, 각 출처의 신호를 더합니다.
5. **순위**: 출처 무게와 커뮤니티 반응을 더한 뒤, 시간이 지날수록 낮춥니다.
6. **발행**: 상위 240건을 `feed/latest.json`과 날짜별 사본에 쓰고 사이트를 다시 배포합니다.

## 1. 출처

### 커뮤니티: 사람들이 지금 무엇을 읽는가

| 출처 | 가져오는 것 | 반응 신호 |
|---|---|---|
| Hacker News (Algolia API) | 최근 72시간 동안 25점 이상을 받은 글. 최대 800건을 훑습니다 | points, 댓글 수 |
| Hugging Face Papers | 그날 주목받은 AI 논문 60편 | 추천(upvote) 수 |

### 프리프린트: 심사 전 가장 빠른 연구

arXiv API에서 분야마다 최신 6편씩, 모두 48편을 가져옵니다. arXiv가 요청한 대로 호출 사이에 3초씩 쉽니다.

| 분야 | arXiv 분류 |
|---|---|
| AI | cs.AI, cs.LG, cs.CL, cs.CV |
| 로봇 | cs.RO |
| 물리 | quant-ph, physics.flu-dyn, physics.optics |
| 재료 | cond-mat.mtrl-sci, cond-mat.soft |
| 우주 | astro-ph.EP, astro-ph.GA |
| 생명 | q-bio.NC, q-bio.BM |
| 수학 | math.CO, math.NT |
| 공학 | eess.SY, physics.app-ph |

공학 프리프린트 서버인 engrXiv는 RSS로 따로 읽습니다.

### 학술지: 심사를 거친 논문

학술지 최신호 RSS를 읽고, 출처마다 최근 15건까지 가져옵니다.

| 학술지 | 무게 |
|---|---|
| Nature | 44 |
| Science | 42 |
| Cell | 30 |
| Science Robotics, Nature Materials, Nature Energy, Nature Physics, Nature Machine Intelligence | 26 |
| Science Advances | 22 |
| PNAS, Physical Review Letters | 20 |
| Communications Engineering | 10 |

### 과학 뉴스: 연구를 풀어 쓴 기사

| 매체 | 무게 |
|---|---|
| Quanta Magazine | 44 |
| Nature News | 36 |
| IEEE Spectrum | 30 |
| MIT News, Ars Technica Science | 28 |
| New Scientist | 24 |
| NASA | 20 |
| Phys.org, ScienceDaily | 18 |
| TechXplore | 16 |

'무게'는 반응 수치가 없는 RSS 글에 주는 기본 점수입니다. 보도 기준이 엄격한 출처와, 그 출처에 실린 글이 실제로 얼마나 널리 읽히는지를 함께 고려해 정했습니다. 참고로 해커뉴스 글은 100점일 때 약 53점, 1000점일 때 약 80점을 받습니다.

## 2. 무엇을 거르나

- **해커뉴스 주제 필터**: 다음 둘 중 하나를 만족해야 합니다. 제목이 과학·공학 주제어(아래 분야 표)에 걸리거나, 링크가 연구 도메인(arxiv.org, nature.com, science.org, quantamagazine, nasa.gov, 대학 도메인 등)이어야 합니다.
- **반응 기준**: 연구 도메인이 아닌 해커뉴스 글은 60점 이상이어야 합니다. Show HN은 연구 링크일 때만 넣습니다.
- **제외 주제**: Ask HN, Tell HN, 채용, 정리해고, 주식, IPO, 투자 유치, 인수, 소송, 정치 기사는 뺍니다.
- **정정 공지**: 학술지의 Correction, Retraction, Author/Publisher Correction은 뺍니다.
- **날짜**: 10일보다 오래되었거나 미래 날짜인 글은 뺍니다. 미래 날짜는 12시간까지 시차로 허용합니다.

## 3. 같은 글 합치기

같은 연구가 arXiv, Hugging Face, 해커뉴스에 동시에 올라오는 일이 흔합니다. 다음 순서로 같은 글인지 판단합니다.

1. 같은 arXiv 번호
2. 같은 DOI
3. 같은 URL(`www`와 쿼리 문자열은 무시)
4. 같은 제목(영문과 숫자만 비교)

하나로 합칠 때는 각 출처의 점수(heat)를 더합니다. 해커뉴스에 올라온 글이면 해커뉴스 토론 링크와 댓글 수를 붙입니다. 날짜는 가장 이른 것을 씁니다. 여러 곳에서 동시에 화제가 된 글일수록 위로 올라갑니다.

## 4. 순위 공식

```
heat = 출처 무게                                (RSS·arXiv)
     = 8 × log2(1 + 해커뉴스 points)              (해커뉴스)
     = 12 + 7 × log2(1 + HF 추천 수)             (Hugging Face)

순위 점수 = (heat + 1) / (경과 시간[시간] + 8) ^ 1.1
```

- 로그를 쓰는 이유: 해커뉴스 1000점짜리 글이 학술지 논문을 모두 밀어내지 않게 하려는 것입니다.
- 경과 시간에 8을 더하는 이유: 막 올라온 글이 몇 분 차이로 맨 위를 독차지하지 않게 하려는 것입니다.
- 지수 1.1의 효과: 해커뉴스(1.8)보다 완만하게 내려가서, 사나흘 된 Nature 논문도 목록에 남습니다.

화면의 **pts**는 실제 커뮤니티 수치(해커뉴스 points 또는 HF 추천 수)일 때만 표시합니다. 내부 점수인 heat는 보여주지 않습니다.

## 5. 분야 태그

제목(과 요약)을 정해진 순서대로 아래 주제어 묶음에 대어 보고, 처음 걸리는 분야를 붙입니다. arXiv와 Hugging Face 글은 수집한 분류를 그대로 씁니다.

| 순서 | 분야 | 대표 주제어 |
|---|---|---|
| 1 | AI | AI, LLM, transformer, neural, agent, benchmark |
| 2 | 로봇 | robot, humanoid, drone, autonomous, exoskeleton |
| 3 | 우주 | NASA, rocket, orbit, telescope, exoplanet, black hole |
| 4 | 생명·의학 | cell, gene, protein, CRISPR, brain, cancer, drug |
| 5 | 지구·기후 | earthquake, volcano, ocean, climate, wildfire |
| 6 | 에너지 | battery, solar, fusion, nuclear, hydrogen, carbon |
| 7 | 재료 | material, alloy, polymer, graphene, semiconductor |
| 8 | 물리 | quantum, photon, laser, plasma, magnet, fluid |
| 9 | 수학 | theorem, proof, conjecture, topology |
| 10 | 공학 | engineering, manufacturing, 3D printing, chip, sensor, turbine |
| 11 | 컴퓨팅 | algorithm, compiler, cryptography, software, kernel |
| – | 과학 | 어디에도 걸리지 않은 글 |

주제어 매칭은 단순한 규칙이라 가끔 틀립니다. 예를 들어 "tectonic engine"은 '공학'이 아니라 '지구·기후'로 분류되도록 순서를 조정해 두었지만, 비슷한 오분류가 남아 있을 수 있습니다.

## 6. 화면에 나오는 방식

- **톱기사**: 상위 12건 중 이미지가 있는 첫 글을 고릅니다. 없으면 1위 글입니다.
- **옆 헤드라인**: 톱기사를 뺀 상위 4건입니다.
- **최신 피드**: 나머지 글을 순위대로 보여주고, 24건씩 더 불러옵니다.
- **가장 많이 이야기된 글**: 댓글 수 상위 5건입니다.
- **이번 주 학술지 논문**: 학술지 논문 중 순위 상위 6건입니다.
- **이미지**: RSS의 `media:thumbnail`, `media:content`, `enclosure`, 본문의 첫 `<img>`에서 가져옵니다. 이미지가 없거나 깨지면 분야 색 타일을 보여줍니다.

## 7. 갱신과 실패 처리

- GitHub Pages 워크플로(`.github/workflows/pages.yml`)가 매일 21:00 UTC(06:00 KST)와 커밋이 push될 때마다 피드를 다시 만듭니다.
- 출처 하나가 실패하면 세 번까지 다시 시도하고, 그래도 안 되면 그 출처만 건너뜁니다. 오늘 출처별로 몇 건을 읽었는지는 화면 오른쪽 '오늘 읽은 출처'에 나옵니다.
- 스크립트 전체가 실패하면 저장소에 커밋된 마지막 `feed/latest.json`으로 배포합니다.
- 날짜별 사본(`feed/YYYY-MM-DD.json`)은 로컬에서 실행해 커밋했을 때만 저장소에 남습니다. 워크플로가 만든 사본은 배포본에만 들어갑니다.

## 8. 직접 돌려보기

```bash
python3 scripts/forfuturescientist_feed.py              # 최근 72시간
python3 scripts/forfuturescientist_feed.py --hours 48   # 해커뉴스 수집 창 조정
python3 scripts/forfuturescientist_feed.py --out /tmp/feed
```

출처를 늘리거나 무게를 바꾸려면 스크립트 위쪽의 `FEEDS`, `ARXIV_CATS`, `TOPICS`를 고치면 됩니다.

## 9. 한계

- 제목은 원문(대부분 영어) 그대로 싣습니다. 한국어로 풀어 쓴 기사는 [편집호](issue.html)에 있습니다.
- 해커뉴스는 기술 커뮤니티라 AI·컴퓨팅 글이 많이 올라옵니다. 학술지 무게를 높여 균형을 맞추고 있지만 완전하지는 않습니다.
- 학술지 RSS 날짜는 온라인 게재일이 아니라 호 발행일인 경우가 있어, 실제보다 오래된 글로 계산될 수 있습니다.
- 고전 논문은 이 자동 수집과 별개로, [고전 선정 방법](classics-method.md)에 따라 서지를 검증해 고른 목록입니다.

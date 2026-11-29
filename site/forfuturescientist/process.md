# forfuturescientist 제작 과정

> 기계공학 연구 아틀라스의 두 번째 프로젝트. 매일 아침, 공학계에서 나온 새 논문과 오래 남을 고전 논문을 뉴스 한 호로 묶어 전합니다.
> 이 문서는 편집자(Claude)가 매일 따르는 절차이자 독자가 "이 기사가 어디서 왔는지" 확인하는 공개 기준입니다.

## 첫 화면: 자동 순위 피드

첫 화면은 해커뉴스처럼 한 줄에 글 하나씩 순위대로 보여줍니다. 기계공학에 한정하지 않고 AI, 로봇, 물리, 우주, 생명·의학, 지구·기후, 에너지, 재료, 수학, 컴퓨팅을 함께 다룹니다.

- **수집**: `scripts/forfuturescientist_feed.py`가 해커뉴스(Algolia), Hugging Face Papers, arXiv(분야별 최신), 학술지 RSS(Nature, Science, Cell, PNAS, PRL 등), 과학 뉴스 RSS(Quanta, IEEE Spectrum, MIT News, Phys.org, New Scientist, Ars Technica, NASA 등)를 읽습니다. 하루 약 240건이 모입니다.
- **필터**: 해커뉴스 글은 제목이 과학·공학 주제어에 걸리거나 연구 도메인(arxiv, nature.com 등)으로 연결될 때만 넣습니다. 그렇지 않은 글은 60점 이상이어야 하고, 정치·소송·투자 기사는 뺍니다.
- **중복 합치기**: 같은 arXiv id, DOI, URL, 제목을 가진 글은 하나로 묶고, 여러 출처의 신호를 더합니다.
- **순위**: `(heat + 1) / (경과 시간 + 8)^1.1`. heat는 출처 가중치(Nature·Quanta 44 … arXiv 5)에 커뮤니티 점수(해커뉴스 points, HF 추천 수)의 로그 값을 더한 것입니다.
- **갱신**: GitHub Pages 워크플로가 매일 06:00 KST에 피드를 다시 만들어 배포합니다. 수집이 실패하면 저장소에 커밋된 피드를 그대로 씁니다.

자세한 기준은 [수집 설명서](collection.md)에 있습니다. 아래의 편집 절차는 기사로 풀어 쓴 **편집호**(`issue.html`)를 만드는 과정입니다.

## 한눈에 보기

| 단계 | 시간 | 하는 일 | 도구 / 산출물 |
|---|---|---|---|
| 0. 수집 | 06:00 KST | 공개 API·RSS·커뮤니티에서 후보를 모아 점수화 | `scripts/forfuturescientist_collect.py` → `data/forfuturescientist/candidates/<날짜>.json` |
| 1. 스캔 | +10분 | 분야별 상위 후보, 저널 최신호, 과학 뉴스, HN·Reddit 화제 확인 | 후보 파일 + Aside 브라우저 |
| 2. 선별 | +20분 | 편집 기준(아래)으로 6~8개 기사 확정 | 메모 |
| 3. 확인 | +30분 | 원문 초록·그림을 직접 읽고, DOI·저자·저널·날짜를 API로 대조 | OpenAlex / Crossref |
| 4. 작성 | +50분 | 한국어 기사 작성: 무엇을, 어떻게, 왜 중요한가 | `site/forfuturescientist/issues/<날짜>.json` |
| 5. 검증·발행 | +60분 | 스키마·DOI 자동 검증 후 목차 갱신, 커밋하면 GitHub Pages 배포 | `scripts/forfuturescientist_publish.py --check-links` |

## 1. 어디서 정보를 가져오는가

자세한 엔드포인트와 검증 결과는 [`sources.md`](sources.md)에 있습니다. 역할별로 나누면 다음과 같습니다.

**① 새 논문의 1차 출처 — "무엇이 나왔나"**
- **OpenAlex**: 최근 30일 출판 논문을 아틀라스의 9개 분야(로보틱스, 바이오, 제조, 유체, 열, 고체, 동역학, 재료, AI)에 맞춘 OpenAlex 하위분야(subfield)로 거릅니다. 키 없이 쓸 수 있고 DOI·저자·소속·초록이 함께 옵니다.
- **arXiv**: `cs.RO`, `eess.SY`, `physics.flu-dyn`, `cond-mat.mtrl-sci` 등의 최신 프리프린트. 저널보다 몇 달 빠른 신호입니다. 동료심사 전이므로 기사에 "프리프린트"라고 반드시 적습니다.
- **저널 최신호 RSS**: Nature, Science, Science Robotics, Nature Energy/Materials, JFM, IEEE T-RO, Advanced Materials 등 (`data/forfuturescientist/feeds.json`).

**② 중요도 신호 — "그중 무엇이 중요한가"**
- **게재처 등급**: 아틀라스가 이미 조사한 학회·저널 등급(core/major)과 h-index를 그대로 씁니다. 이 지점이 아틀라스 본 사이트와 이 뉴스를 잇는 연결고리입니다.
- **초기 인용·주목도**: OpenAlex `cited_by_count`, Altmetric(가능한 경우), 대학·학회의 보도자료.
- **커뮤니티 반응**: Hacker News(Algolia API), Reddit 공개 JSON, Bluesky 공개 검색. X(트위터)는 비로그인으로 안정적으로 볼 수 없어 참고만 하며, 인용할 때는 원 게시물 링크를 답니다.

**③ 맥락 — "왜 지금 이게 뉴스인가"**
- 과학 뉴스: IEEE Spectrum, MIT News, TechXplore/Phys.org, EurekAlert, Nature News, Quanta. 국내는 동아사이언스 등.
- 아틀라스 내부 데이터: 같은 주제를 연구하는 연구실(`site/data.json`의 labs·topics). 기사에 "국내외 어느 연구실이 이 분야를 하는가"를 덧붙일 수 있습니다.

**④ 고전 — "오늘의 고전"**
- [`classics-method.md`](classics-method.md)의 방법으로 만든 시드 목록 `data/forfuturescientist/classics.json`에서 매일 한 편을 고릅니다. 최근 기사와 같은 분야의 고전을 고르면, 오늘 나온 연구가 어떤 계보에 있는지 함께 보여줄 수 있습니다.

## 2. 무엇을 기사로 고르는가 (편집 기준)

후보 점수(`score`)는 출발점일 뿐이고, 최종 선택은 아래 기준으로 판단합니다.

1. **새로움**: 기존 방법보다 무엇이 처음으로 가능해졌는가. 성능을 조금 개선한 정도면 단신(brief)으로 돌립니다.
2. **기계공학과의 거리**: 아틀라스 9개 분야와 직접 맞닿아야 합니다. 이론물리·순수 화학은 공학적 함의가 분명할 때만 고릅니다.
3. **신뢰도**: core/major 게재처 또는 주요 기관의 프리프린트를 우선합니다. 출처를 확인할 수 없거나 약탈적 학술지로 의심되면 제외합니다.
4. **다양성**: 한 호에 같은 분야는 최대 2건까지만 싣고, 지역(국내 연구 포함)도 고루 담습니다.
5. **흐름**: 같은 주제의 논문이 일주일 사이 3편 이상 보이면 '흐름 읽기'(trend) 칼럼으로 묶습니다.

**한 호의 구성 (6~8건)**: 톱기사 1, 최신 논문 3~4, 흐름 읽기 1, 오늘의 고전 1, 단신 1~2.

## 3. 어떻게 쓰는가 (작성 원칙)

- **원문 확인**: 초록만 보고 쓰지 않습니다. 가능하면 본문의 그림과 결론을 읽습니다. 확인하지 못한 수치는 쓰지 않습니다.
- **구조**: 제목(무엇이 가능해졌나) → 본문 3~5문장(문제, 방법, 결과) → "왜 중요한가" 1~2문장.
- **과장 금지**: "세계 최초", "혁명" 같은 표현은 논문이 직접 주장하고 근거를 제시한 경우에만 따옴표와 함께 씁니다.
- **표시 의무**: 프리프린트는 "동료심사 전"이라고 적고, 보도자료를 참고했으면 출처에 함께 표기합니다.
- **용어**: 한국어 용어를 먼저 쓰고 처음 나올 때만 영어 원어를 괄호로 덧붙입니다.

## 4. 검증과 발행

```sh
python3 scripts/forfuturescientist_collect.py            # 오늘 후보 수집
# … 편집자가 site/forfuturescientist/issues/YYYY-MM-DD.json 작성 …
python3 scripts/forfuturescientist_publish.py site/forfuturescientist/issues/YYYY-MM-DD.json --check-links
git add site/forfuturescientist data/forfuturescientist && git commit -m "forfuturescientist YYYY-MM-DD" && git push
```

`forfuturescientist_publish.py`는 다음 경우 발행을 거부합니다: 필수 필드 누락, 잘못된 분야·기사 종류, 최신 논문이 없는 호, OpenAlex에서 확인되지 않는 DOI.

## 5. 한계

- OpenAlex는 키 없이 쓰면 하루 공용 예산이 작아서, 수집이 많아지면 `.env`에 `OPENALEX_API_KEY`가 필요합니다.
- 갓 나온 논문은 인용 수가 0에 가깝기 때문에 중요도는 주로 게재처와 편집 판단에 기댑니다.
- 기사는 AI 편집자가 작성합니다. 사실관계는 원문과 DOI로 확인하지만, 해석에는 오류가 있을 수 있으니 중요한 판단을 내리기 전에는 원문을 읽어 주세요.

# '오늘의 고전' 명논문 발굴 방법

forfuturescientist의 `kind: "classic"` 항목 후보를 찾고 검증하는 방법을 정리한다.
모든 예시는 2026-11-24에 실제로 실행해 확인했다. 실행 방식은 curl(API)과 Aside 브라우저(웹 페이지) 두 가지다.
산출 데이터: `data/forfuturescientist/classics.json`. 9개 분야에 44편이 있고, 44편 모두 OpenAlex에서 DOI를 조회해 인용수를 확인했다.

## 요약: 어떤 방법을 언제 쓰나

| 방법 | 역할 | 신뢰도 | 자동화 |
|---|---|---|---|
| 1. OpenAlex 최다 인용 정렬 | 후보 대량 발굴 + 인용수 실측 | 중 (노이즈 있음) | ◎ API |
| 2. Crossref | DOI·서지 교차검증 | 높음 (서지) | ◎ API |
| 3. Semantic Scholar 'highly influential' | 영향의 '질' 보조 지표 | 중 | ○ API (속도 제한) |
| 4. 학회 고전·Test-of-time 상 | 전문가가 고른 목록 | 높음 | △ 수작업 |
| 5. 저널 기념 컬렉션 (ASME Foundational Papers 등) | 분야별 큐레이션 | 높음 | △ 수작업 |
| 6. Garfield Citation Classics | '왜 유명해졌나' 저자 회고 | 높음 (역사) | △ 수작업 |
| 7. 노벨상 등 대상 과학 배경 문서 | 수상 근거 논문 확정 | 매우 높음 | △ 수작업 |
| 8. Wikipedia 중요 출판물 목록 | 분야 개관, 후보 힌트 | 낮음~중 | △ |
| 9. 교과서·리뷰의 반복 인용 | 교육적 고전 확인 | 높음 | × |

실무 순서는 이렇다. **(4)~(9)로 후보를 고른다 → (1)·(2)로 DOI와 인용수를 실측 검증한다 → 검증되지 않은 항목은 제외한다.**
(1)만 쓰면 교과서·소프트웨어·리뷰가 상위를 차지하고, (4)~(9)만 쓰면 인용수 근거가 없다. 그래서 둘을 반드시 함께 쓴다.

---

## 1. OpenAlex: 분야별 최다 인용 정렬

**방법.** `sort=cited_by_count:desc`에 topic, concept, 연도 필터를 조합한다.

```bash
# (a) 분야 topic 찾기
curl -s "https://api.openalex.org/topics?search=turbulence&per_page=3&select=id,display_name,field"
#  → T10360 "Fluid Dynamics and Turbulent Flows" (field: Engineering, subfield: Computational Mechanics)

# (b) 해당 topic에서 2000년 이전 최다 인용 논문
curl -s "https://api.openalex.org/works?filter=topics.id:T10360,publication_year:<2000&sort=cited_by_count:desc&per_page=8&select=title,publication_year,cited_by_count,doi"
#  실행 결과 상위: Menter 1994 SST(24,637) / Lorenz 1963(23,149) / Launder–Spalding 1974(15,250) /
#            Takens 1981(11,763) / Spalart–Allmaras 1992(11,057) / 교과서 3권 …

# (c) (구) concept 필터
curl -s "https://api.openalex.org/concepts?search=fluid%20mechanics&per_page=2"   # → C43133876
curl -s "https://api.openalex.org/works?filter=concepts.id:C43133876&sort=cited_by_count:desc&per_page=8"
#  실행 결과 상위: Ferziger CFD 교과서(6,583), OpenFOAM 논문(6,324), Arnold 교과서 … → 단행본 위주로 노이즈가 큼

# (d) 단건 검증 (모든 항목에 적용)
curl -s "https://api.openalex.org/works/doi:10.1115/1.3662552"   # Kalman 1960 → cited_by_count 39,978
```

**장점**
- 무료 API이고 전 분야를 다룬다. `cited_by_count`와 `id`(W…)를 바로 얻을 수 있어 자동화가 쉽다.
- topic, 연도, 문서유형(`type:article`) 필터로 분야별 "Top-N"을 바로 만들 수 있다.

**단점과 주의점**
- topic 분류가 자동이라 오분류가 있다. 예를 들어 Lorenz 1963은 유체 topic에 들어가 있다.
- 교과서, 소프트웨어, 리뷰가 상위를 차지한다. `filter=type:article`을 쓰고 사람이 걸러내야 한다.
- 오래된 논문은 인용수가 과소 집계되고, 번역판·재수록판이 따로 집계된다. Kolmogorov 1941은 1991년 영역판(10.1098/rspa.1991.0075)으로, Dittus–Boelter 1930은 1985년 재수록판으로 잡힌다.
- DOI가 없는 논문은 검증할 수 없다. Prandtl 1904(경계층), Taylor 1907, Hertz 1882 등이 그렇다. 그래서 이번 목록에서 제외했다.
- 출판연도가 온라인 공개 연도로 잡히기도 한다. PINN은 OpenAlex에 2018년으로, 게재 권호는 2019년이다.
- **API 키가 없으면 IP당 일일 무료 예산(약 $0.10)을 공유한다**(2026-11 응답의 `meta.notice`). 대량 조회에는 API 키를 쓰는 편이 좋다. 키를 발급하려면 이메일이 필요하므로 사용자 동의를 받아야 한다.

## 2. Crossref: 서지 교차검증

```bash
curl -s "https://api.crossref.org/works/10.1115/1.3662552"
#  → title "A New Approach to Linear Filtering and Prediction Problems", container "Journal of Basic Engineering",
#    is-referenced-by-count 24,460  (OpenAlex 39,978과 다름)
```
- 장점: 출판사가 등록한 공식 서지(권, 호, 쪽, 저널명)를 준다. DOI가 실제로 존재하는지 확인하는 기준이 된다.
- 단점: 인용수는 Crossref 회원 출판물 사이의 인용만 센다. OpenAlex보다 대체로 작다. 그래서 **우리 데이터의 `cited_by`는 OpenAlex 값으로 통일한다.**

## 3. Semantic Scholar: highly influential citations

```bash
curl -s "https://api.semanticscholar.org/graph/v1/paper/DOI:10.1038/323533a0?fields=title,citationCount,influentialCitationCount"
#  → citationCount 33,515 / influentialCitationCount 1,009  (Rumelhart 1986 역전파)
```
웹 페이지에서도 같은 수치를 확인했다(Aside 브라우저, 2026-11-24 12:43 KST):
https://www.semanticscholar.org/paper/Learning-representations-by-back-propagating-errors-Rumelhart-Hinton/052b1d8ce63b07fec3de9dbb583772d860b7c769

- 장점: 본문에서 방법을 실제로 계승한 인용만 따로 센다. 단순 언급과 구분되는 '질' 지표다.
- 단점: 알고리즘 판정이라 원문 전문을 구할 수 있는지에 따라 값이 달라진다. 키 없이 쓰면 속도 제한이 엄격하다. 공식적인 '고전' 지정도 아니다.

## 4. 학회 고전·Test-of-time 상

- **IEEE ICRA Most Influential Paper Award** (Aside 브라우저로 확인):
  https://www.ieee-ras.org/awards-recognition/society-awards/ieee-international-conference-on-robotics-and-automation-most-influential-paper-award
  - 18~22년 전 ICRA 논문을 대상으로 한다. 2026년 수상작은 *Reciprocal Velocity Obstacles*(2008), 2025년 수상작은 *A Multi-State Constraint Kalman Filter for Vision-aided Inertial Navigation*(2007)이다. 예전 이름은 Milestone Award였다.
  - 별도의 'Test of Time' 상표를 단 RAS 페이지는 찾지 못했다. ICRA에서는 이 상이 그 역할을 한다.
- 장점: 전문가 위원회가 지속적인 영향을 직접 평가한다.
- 단점: 해당 학회 논문으로 한정되고, 선정 사유가 짧다. 기계공학 고전 분야(유체, 고체)에서는 학회 상으로 찾을 수 있는 것이 적다.
- 참고: ieee-ras.org와 ASME 사이트는 curl 요청에 403(봇 차단)을 반환한다. 사람용 브라우저(Aside)로만 확인할 수 있었다.

## 5. 저널 기념·큐레이션 컬렉션

- **ASME Digital Collection – Foundational Papers** (Aside 브라우저로 확인):
  https://asmedigitalcollection.asme.org/journals/pages/foundational_papers
  - 역사적으로 많이 인용된 ASME 논문 모음이다. Rice의 J-적분(1968), Miner의 'Cumulative Damage in Fatigue' 등이 들어 있다.
  - 각 저널 홈의 *Most Cited* 탭(예: https://asmedigitalcollection.asme.org/appliedmechanics)에서는 동적 목록을 볼 수 있지만 수치 순위는 나오지 않는다.
- 장점: 기계공학에 특화되어 있고 논문 레코드로 바로 연결된다.
- 단점: 선별 목록이라 빠진 논문이 많다. 일부는 원문이 유료다.
- 같은 방식으로 JFM, Annual Review of Fluid Mechanics, Proc. R. Soc. 기념호 등도 참고할 수 있다(이번 작업에서는 미확인).

## 6. Eugene Garfield 'Citation Classics'

- https://garfield.library.upenn.edu/classics.html (curl 200, Aside로 내용 확인)
- 1977~1993년 Current Contents에 실린 약 4,000편의 'Citation Classic' 해설이 공개되어 있다. 대부분 원저자가 직접 쓴 회고다.
- 장점: **왜** 그 논문이 많이 인용되었는지 저자의 말로 들을 수 있어서 `summary`/`why` 작성에 좋다.
- 단점: 원문이 아니라 해설(PDF)이다. 인용수 수치가 1990년대 기준에 머물러 있다. 색인이 해설 저자 기준이라 검색이 불편하다.

## 7. 노벨상 등 대상의 과학 배경 문서

- 2010 노벨 물리학상(그래핀) Scientific Background PDF:
  https://www.nobelprize.org/uploads/2018/06/advanced-physicsprize2010.pdf
  → **참고문헌 1번이 Novoselov et al., Science 306, 666 (2004)**, DOI 10.1126/science.1102896 (Aside로 확인, curl 200).
- 이번 목록에서 수상 근거로 연결한 항목: Hodgkin–Huxley 1952(1963 생리의학상), Novoselov 2004(2010 물리학상), Rumelhart–Hinton–Williams 1986(Hinton, 2024 물리학상), Iijima 1991(2008 카블리상 나노과학).
- 장점: 공신력이 가장 높고, 선행·후속 연구와의 관계를 설명해 준다.
- 단점: 대상 분야가 기초과학에 쏠려 있다. 기계공학 고유의 고전(FEM, 파괴역학 등)은 거의 다루지 않는다.

## 8. Wikipedia 'List of important publications'

- 물리: https://en.wikipedia.org/wiki/List_of_important_publications_in_physics → 현재 *List of publications in physics*로 리다이렉트되고, 내용은 주로 교과서와 서지 목록이다.
  예전 판(논문 목록): https://web.archive.org/web/20231128123119/https://en.wikipedia.org/wiki/List_of_important_publications_in_physics
  유체 항목으로 Bernoulli, Euler, Navier, Stokes, Reynolds, Prandtl, Kolmogorov가 실려 있다.
- 컴퓨터과학: 원 문서는 2024-06-07에 삭제되었다(404). 보관본: https://web.archive.org/web/20240324074212/https://en.wikipedia.org/wiki/List_of_important_publications_in_computer_science
  AI 항목에 Turing, Dartmouth 제안서, Pearl, 역전파, Sutton TD 학습, Zadeh 'Fuzzy sets' 등이 있다.
- 장점: 분야를 넘나드는 개관이고 짧은 해설이 붙어 있다.
- 단점: 커뮤니티가 편집하므로 문서가 바뀌거나 사라질 수 있다(실제로 둘 다 바뀌었다). 책과 논문이 섞여 있고, 기계공학 응용 분야(제조, 열, 로봇)는 거의 없다. **후보를 떠올리는 힌트로만** 쓴다.
- 개별 개념 문서(예: Reynolds number, J-integral)는 원 논문을 확인하는 보조 출처로 유용하다. classics.json의 Wikipedia 링크 42개는 모두 HTTP 200임을 확인했다.

## 9. 교과서·리뷰에서 반복되는 인용

- 기계공학 표준 교과서(유체: White/Pope, 고체: Anderson 파괴역학, 동역학: Ogata 등)에 '원 논문'으로 반복 등장하는 문헌은 교육적 고전일 가능성이 높다. 예: Dittus–Boelter, Ziegler–Nichols, Newmark, Merchant.
- 장점: 인용수가 적어도 교육적으로 중요한 논문을 건질 수 있다. Merchant 1945는 OpenAlex 인용 1,589회로 다른 고전보다 적지만 교과서 표준이다.
- 단점: 자동화할 수 없다. 교과서 판본마다 다르다.

---

## 검증 절차 (classics.json 작성 규칙)

1. 후보 DOI 목록을 만든다(분야, DOI). 이번에는 78개 후보를 만들어 **78개 모두 OpenAlex에서 해석**되었다.
2. `GET https://api.openalex.org/works/doi:<DOI>`에서 `title`, `authorships`, `primary_location.source`, `publication_year`, `cited_by_count`, `id`를 받아 그대로 기록한다. 손으로 쓴 서지는 쓰지 않는다.
3. 분야별로 4~5편을 고른다. 고르는 기준은 역사적 중요성, 분야 대표성, 인용 규모이고, 같은 주제가 겹치지 않게 한다. 최종 44편이다.
4. 연도 예외: 게재 권호 연도를 따른다. DebRoy et al.은 2018, PINN은 2019이다(OpenAlex에는 각각 2017, 2018). 번역판·재수록판(Kolmogorov, Dittus–Boelter)은 요약 본문에 원 발표 연도를 밝힌다.
5. 보조 출처 URL(Wikipedia, Nobel, Clay 등)은 curl로 HTTP 200인지 확인했다. 봇을 차단하는 사이트(ASME)는 Aside 브라우저로 확인했다.
6. DOI가 없거나 OpenAlex에서 해석되지 않는 논문(Prandtl 1904, Hertz 1882, Taylor 1907, Vaswani 2017 NeurIPS 판 등)은 넣지 않았다.
7. `cited_by`는 2026-11-24 시점 값이다. 각 항목의 `verified.openalex`에 확인 날짜를 적었다. 주기적으로 같은 API로 갱신하면 된다.

## 재현 스크립트(요지)

```python
import json, urllib.request, urllib.parse
def oa(doi):
    u = "https://api.openalex.org/works/doi:" + urllib.parse.quote(doi, safe="/:().;-")
    j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "forfuturescientist-verify"})))
    return dict(title=j["title"], year=j["publication_year"], cited_by=j["cited_by_count"],
                openalex_id=j["id"].rsplit("/", 1)[1],
                authors=[a["author"]["display_name"] for a in j["authorships"]],
                venue=(j["primary_location"] or {}).get("source", {}).get("display_name"))
```
DOI에 `<`, `>`, `;`가 들어 있어도(예: Lorenz 1963 `10.1175/1520-0469(1963)020<0130:DNF>2.0.CO;2`) 위처럼 인코딩하면 정상적으로 조회된다.

# 기계공학 학회 논문 아카이브

기준일: **2026-12-08**. 기계공학에는 AI처럼 합의된 ‘3대 학회’가 없으므로, ASME의 분야별 대표 국제학술대회 여섯 곳을 골랐습니다. 순위나 인용 수 기반 선정이 아닙니다. 설계·메커니즘, 기계공학 전반, 열·터보기계, 제조, 해양, 유체를 고르게 탐색하기 위한 구성입니다. 다른 학회의 중요성이 낮다는 뜻은 아닙니다.

## 공개 출판본 범위

| 학회 | 분야 | 최신 공개 논문집 | 권수 | 연구 논문 | 제외한 전면부 |
|---|---|---:|---:|---:|---:|
| [IDETC/CIE](https://asmedigitalcollection.asme.org/IDETC-CIE) | 설계·메커니즘·정보공학 | 2025 | 8 | 516 | 8 |
| [IMECE](https://asmedigitalcollection.asme.org/IMECE) | 기계공학 전반 | 2025 | 9 | 700 | 9 |
| [Turbo Expo](https://asmedigitalcollection.asme.org/GT) | 터보기계·열·에너지 | 2026 | 13 | 852 | 13 |
| [MSEC](https://asmedigitalcollection.asme.org/MSEC) | 제조·생산 | 2026 | 2 | 210 | 2 |
| [OMAE](https://asmedigitalcollection.asme.org/OMAE) | 해양·해양구조·극지 | 2026 | 14 | 1,014 | 14 |
| [FEDSM](https://asmedigitalcollection.asme.org/FEDSM) | 유체역학 | 2026 | 2 | 160 | 2 |
| **합계** | | | **48** | **3,452** | **48** |

‘최신’은 **ASME Digital Collection에 공개된 최신 보존 논문집**입니다. 개최 연도, 다음 회차의 모집 페이지, 발표 예정 목록과 구분합니다. IDETC/CIE와 IMECE의 2026년 행사는 이미 열렸지만, 기준일의 공식 출판 목록과 연도 선택기에 공개된 최신 논문집은 2025년입니다. 따라서 출판되지 않은 논문을 만들어 넣거나 2025년 논문에 2026년 표시를 붙이지 않습니다. 워크숍·초청강연·프로그램에만 있는 미출판 발표는 이 출판본 전수 목록의 범위 밖입니다.

## 출처와 완전성

1. ASME Digital Collection의 공식 시리즈 페이지에서 최신 회차를 확인하고, 해당 회차의 모든 권별 목차를 대조합니다. ASME 사이트는 일반 HTTP 요청에 403을 반환해 정상 브라우저로 공개 목차를 열었습니다. 접근 제한을 우회하거나 유료 PDF를 내려받지 않았습니다.
2. ASME가 [Crossref REST API](https://api.crossref.org/works?filter=prefix:10.1115,type:proceedings-article)로 직접 등록한 공개 메타데이터에서 DOI·제목·저자·권·초록을 수집합니다. `prefix:10.1115`, `type:proceedings-article`, 2025/2026 출판일 범위에 대해 커서를 끝까지 순회합니다. 등록 시점이 아니라 논문 출판일로 조회합니다.
3. 정확한 `event.acronym`으로 회차를 구분합니다. 논문 제목에 연도가 들어 있다는 이유만으로 포함하지 않습니다. DOI를 소문자로 정규화해 식별하며, 제목이 같아도 다른 DOI인 논문을 임의 통합하지 않습니다.
4. 총 3,500개 출판 레코드 중 48개 `Front Matter`만 이유를 기록해 제외합니다. 저자·초록이 없는 연구 논문을 조용히 누락하거나 제목만으로 요약을 만들지 않습니다. 현재 연구 논문 3,452편 모두 저자·초록 발췌를 갖습니다.
5. 각 JSON의 `volumes`에는 목차 URL·출처 DOI·수록 DOI·제외 DOI가 들어 있습니다. `coverage`는 권수·전체 레코드·제외 사유·분류·요약 누락을 기록합니다. 원본 응답의 SHA-256과 조회 URL은 `snapshot`에 있습니다. 공식 목차 대조 결과는 `toc-verification.json`에 보관합니다. **48권 각각의 공식 목차 DOI 집합 해시가 수집 결과와 모두 일치**하며, 단순히 총 논문 수만 맞춘 검사가 아닙니다. 해시는 전면부를 포함한 소문자 DOI를 정렬하고 줄바꿈으로 연결한 UTF-8 문자열(마지막 줄바꿈 없음)에 대해 계산합니다. 빌드 시 다시 대조합니다.

이는 **출판 목록 전수 수록**이며, 수천 편의 본문을 모두 정독하거나 실험을 재현했다는 뜻은 아닙니다. 유료 원문은 원문 링크에서 이용 권한에 따라 열립니다.

## 한 줄 소개와 주제

- 영어 소개는 저자가 쓴 초록의 기여 문장을 우선 고른 **최대 55단어의 발췌**입니다. 해당 문장이 없으면 첫 문장을 사용합니다. 별도 생성 모델로 번역·재서술하지 않으며, 길이를 줄인 경우 말줄임표를 붙입니다. 모든 `summary_kind`는 `abstract_excerpt`입니다.
- JATS의 ‘Abstract’ 표제와 마크업만 제거하고 텍스트·수식 글자는 보존합니다. 전체 초록을 사이트에 재게시하지 않습니다.
- 큰 주제 12개는 제목 키워드, 논문집 권의 주제, 학회 분야 순으로 정하는 탐색용 규칙입니다. 공식 학회의 논문별 주제 배정과 동일하지 않으며 다학제 논문은 대표 주제 한 곳에만 들어갑니다. 각 논문에 `category_source`와 원래 권 제목을 남깁니다. 권 필터는 출판사의 공식 논문집 구분입니다.
- 모든 논문은 처음부터 HTML에 들어 있습니다. JavaScript는 기존 목록을 필터링할 뿐 일부만 추가로 불러오지 않습니다.

## 재생성과 검증

```sh
# 데이터 갱신을 명시적으로 요청할 때만 네트워크 재수집
python3 scripts/mechanical_conferences.py --refresh
# 현재 데이터로 페이지 생성
python3 scripts/build_mechanical_conferences.py
# 생성 결과와 수록·제외·권별 DOI 검사
python3 scripts/build_mechanical_conferences.py --check
python3 scripts/check_site_design.py
python3 -m unittest discover -s scripts -p 'test_*.py' -v
```

원본 캐시는 `.cache/`에 저장하며 Git에 올리지 않습니다. 이미 커밋된 JSON/HTML은 API 키나 네트워크 수집 없이 배포할 수 있습니다. 새로운 출판 회차를 추가할 때는 최신 연도 확인·모든 권 목차 대조와 `toc-verification.json` 갱신이 필요합니다. 예약된 자동 수집은 추가하지 않았습니다.

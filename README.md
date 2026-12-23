# 기계공학 연구 아틀라스

## 1. 프로젝트 소개

세계 주요 대학과 국내 대학의 기계공학 연구실, 연구 분야, 학회·저널을 한곳에서 탐색하는 한국어 정적 웹사이트입니다. 공개 논문 데이터(OpenAlex)와 연구실 공식 사이트의 논문 목록을 모아, 어느 대학의 어떤 연구실이 무슨 연구를 하는지 비교해 볼 수 있게 하는 것이 목적입니다.

## 2. 기술 스택

- **웹사이트:** HTML, CSS, JavaScript (데이터가 포함된 단일 정적 페이지)
- **데이터 수집·가공:** Python 3 스크립트, OpenAlex API
- **배포:** GitHub Pages (GitHub Actions 자동 배포)
- **공통 디자인:** `site/assets/design.css`와 `scripts/site_design.py`에서 모든 페이지의 색상·Geist/Pretendard 글꼴·메뉴를 관리합니다. 테마 설정은 전체 페이지에서 공유합니다. 페이지 추가·수정 후 `python3 scripts/check_site_design.py`로 공통 메뉴와 자산 경로를 검사합니다.

## 3. 이용 방법

**웹사이트:** https://imjw0826.github.io/mechanical-research-atlas/

- 대학별 연구실과 연구 분야를 탐색하고, 연구실 상세 화면에서 게시 논문 목록을 확인합니다.
- 연구실 상세 화면의 별 버튼으로 관심 연구실과 논문을 저장하고 **저장** 탭에서 모아 봅니다. 저장 목록은 이 브라우저에만 남고, 논문 목록은 텍스트로 복사할 수 있습니다.
- 분야별 주요 학회·저널을 살펴봅니다. 등급은 이 조사 안의 지표이며 공식 순위가 아닙니다.
- **forfuturescientist** (`/forfuturescientist/`): 최근 주목받는 논문을 질문형 제목과 한국어 해설로 읽고, 역사적인 고전 논문도 함께 살펴보는 자매 프로젝트입니다. 제작 절차와 정보원은 사이트의 ‘제작 과정’ 페이지(`site/forfuturescientist/process.md`)에 공개합니다.
- **학회·저널별 논문 읽기** (`/venue-review/`): 대표 학회 17곳·저널 23곳의 최신 공개판에서 논문을 선별한 2026-12-03 기준 조사입니다. 선정 근거, 읽은 범위와 한계를 표시하며 전수 정독 결과는 아닙니다. [조사 데이터와 재생성 방법](data/venue-review/README.md)을 참고하세요.
- **AI 3대 학회 논문 아카이브** (`/ai-conferences/`): NeurIPS·ICML·ICLR 2026의 공식 Papers 목록을 모두 수록합니다. 발표 중복을 통합한 21,144편을 주제별로 분류하고 저자 영어 초록의 짧은 발췌와 연결합니다. [수집 범위·대조 방법](data/ai-conferences/README.md)을 참고하세요.
- **기계공학 학회 논문 아카이브** (`/mechanical-conferences/`): ASME의 IDETC/CIE·IMECE·Turbo Expo·MSEC·OMAE·FEDSM 최신 공개 출판본 48권의 연구 논문 3,452편을 수록합니다. 주제·논문집 권별 필터, 제목·저자 검색, 저자 영어 초록 발췌와 원문 링크를 제공합니다. [선정 기준·출처·대조 방법](data/mechanical-conferences/README.md)을 참고하세요.
- **서울대 기계공학부 연구실** (`/snu-labs/`): 기계공학부 전임교수 34명의 연구실별 연구 주제, 최근 논문 4~6편과 연구 방향, 기업 연관 연구(공동연구·산학과제·공동연구센터·창업 등)를 출처와 함께 정리한 2026-12-14 기준 조사입니다. 분야·기업 연계·검색어로 걸러 볼 수 있습니다. [조사 범위와 방법](data/snu-labs/README.md)을 참고하세요.
- 조사 범위와 집계의 한계는 사이트의 ‘조사 방법과 한계’에서 확인할 수 있습니다.

로컬에서 실행하려면 Python 3만 있으면 됩니다. API 키나 별도 서버는 필요 없습니다.

```sh
git clone https://github.com/imjw0826/mechanical-research-atlas.git
cd mechanical-research-atlas
python3 -m http.server 8000 --directory site
```

브라우저에서 http://localhost:8000 을 엽니다. 뉴스 한 호는 `python3 scripts/forfuturescientist_collect.py`로 후보를 모으고, `site/forfuturescientist/issues/<날짜>.json`을 작성한 뒤 `python3 scripts/forfuturescientist_publish.py site/forfuturescientist/issues/<날짜>.json --check-links`로 검증·등록합니다. 데이터를 다시 수집할 때만 `.env.example`을 `.env`로 복사해 OpenAlex API 키를 넣고 `scripts/`의 스크립트를 실행합니다.

## 4. 최근 업데이트

2026-11-15

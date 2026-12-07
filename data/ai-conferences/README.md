# AI 3대 학회 전체 논문 아카이브

2026-12-07 기준 최신 공개 시즌인 NeurIPS·ICML·ICLR 2026의 공식 **Papers 색인 전체**를 수록합니다. 임의로 선정한 유명 논문 목록이 아닙니다. 저자 제공 영어 설명을 사용하라는 사용자 선택에 따라 영어 초록에서 짧은 기여 문장을 발췌했습니다. 본문 전수 정독이나 결과의 독립 검증을 한 해설은 아닙니다.

| 학회 | 원본 프로그램 항목 | 비논문 제외 | 중복 발표 통합 | 고유 논문 |
| --- | ---: | ---: | ---: | ---: |
| NeurIPS 2026 | 9,275 | 36 | 133 | 9,106 |
| ICML 2026 | 6,797 | 1 | 168 | 6,628 |
| ICLR 2026 | 5,691 | 58 | 223 | 5,410 |
| 합계 | 21,763 | 95 | 524 | 21,144 |

## 공식 출처와 범위

각 도메인의 다음 공개 자료를 사용합니다.

- `https://neurips.cc/virtual/2026/papers.html` (ICML/ICLR도 해당 공식 도메인의 같은 경로)
- `/static/virtual/data/{slug}-2026-orals-posters.json`: 전체 항목·저자·분야·트랙·원문 링크
- `/static/virtual/data/{slug}-2026-abstracts.json`: event ID별 저자 초록
- `/Downloads/2026`: 별도의 다운로드 목차와 포스터 ID 집합 대조

색인에 수록된 본 학회, 데이터셋·평가, 포지션 페이퍼, 저널 연계 및 재현성 논문을 포함합니다. 저널 연계는 이 시즌의 발표이며 논문 최초 발행 연도가 모두 2026년이라는 뜻은 아닙니다. **워크숍 논문, 블로그, 초청강연, 튜토리얼, 별도 Creative AI·대회·교육 프로그램까지 모두 수록했다는 의미는 아닙니다.** 수집 범위와 집계 기준은 이 문서 및 공개 데이터에 기록합니다.

NeurIPS의 Bridging the Future 교육·커뮤니티 활동 36항목, ICLR Blog Track 58건, ICML 세션 제목 `Oral Presentations` 1건은 비논문으로 구분했습니다. ID·제목·제외 이유는 공개 manifest에 남깁니다. 세션의 발표 수와 논문 수를 혼동하지 않습니다. 현재 공개 프로그램 수량은 최초 채택 발표 통계와 트랙 범위·수정 시점 등에 따라 다를 수 있습니다.

ICLR은 공식 Downloads 목차에 없는 두 포스터 `10011665`, `10020875`도 Papers JSON 및 초록에 있어 포함했습니다. 프로그램에서만 발견한 ID를 누락으로 숨기지 않습니다. 원본 JSON에 `next`가 있거나 선언된 `count`와 실제 길이가 다르면 수집을 중단합니다. Downloads에만 있는 포스터 ID가 발견돼도 게시 전에 대조하도록 실패 처리합니다.

2027년 자료로 조용히 바뀌지 않는 스냅샷입니다. 예를 들어 [ICLR 2027 공식 일정](https://iclr.cc/Conferences/2027/Dates)은 2026-12-16 최종 결정을 명시하므로 수집 기준일에는 아직 2027년 채택 시즌이 공개되지 않았습니다.

## 중복 제거와 보존

실제 원문 URL 또는 정규화한 동일 제목+겹치는 저자를 연결해 같은 논문의 Oral/Poster 항목을 합칩니다. `uid`와 submission number는 원본에서 재사용되거나 빈 값일 수 있어 고유 식별자로 쓰지 않습니다. ICLR의 `2026-Oral-*` OpenReview 가상 링크도 실제 forum ID로 취급하지 않습니다. 제목은 같은데 저자가 겹치지 않으면 자동 삭제하지 않고 수집을 실패시켜 검토를 요구합니다.

원본의 모든 event ID는 정확히 한 논문의 `event_ids` 또는 사유가 기록된 제외 목록에 속해야 합니다. 발표 유형·제목 변형·원래 분야·원문 URL을 보존합니다. `coverage.missing_source_event_ids`와 `missing_summaries`는 모두 0이어야 합니다.

## 영어 한 줄 설명과 주제

공식 자료에 저자 TL;DR이 있으면 우선 사용하도록 수집기를 구성했습니다. **이번 공식 내려받기에는 TL;DR 필드가 없어 21,144편 모두 `abstract_excerpt`입니다.** 저자의 제안·기여 문장을 우선 추출하고, 없으면 초록 첫 문장을 사용합니다. 55단어를 넘으면 `…`로 표시합니다. 원문에서 그대로 뽑은 발췌이지 새로 생성한 요약이 아니며, TL;DR이라고 잘못 표기하지 않습니다. 공개 초록이 없는 연구 논문은 제목으로 내용을 만들어내지 않고 실패 처리합니다.

공식 분야를 11개 큰 주제로 묶습니다. 분야 미기재 항목만 제목 키워드 규칙으로 보완하고, 판단이 어려우면 기타·분야 미기재로 남깁니다. 원래 분야와 `category_source`를 보존하므로 편집 분류와 학회 공식 분류를 구별할 수 있습니다. 현재 공식 분야 기반 19,228편, 제목 보완 1,472편, 기타·분야 미기재 444편입니다.

## 실행과 산출물

```sh
python3 scripts/ai_conferences.py --year 2026 --as-of 2026-12-07
python3 scripts/build_ai_conferences.py
python3 -m unittest discover -s scripts -p 'test_ai_conferences.py' -v
python3 scripts/build_ai_conferences.py --check
python3 -m http.server 8000 --directory site
```

수집 원본은 로컬 `.cache/`에 보관하며 Git에는 포함하지 않습니다. `--refresh`로 다시 수집할 수 있지만 다른 날짜로 갱신할 때는 `--as-of`와 최신 공개 시즌을 함께 확인해야 합니다. 공식 API/목차 접근 제한을 우회하지 않습니다. OpenReview API는 이번 세션에서 challenge-required 403을 반환해 별도 TL;DR 보강에 사용하지 않았습니다.

정규화한 전체 데이터와 원본 URL·SHA-256·바이트 수·수량 대조표는 `site/ai-conferences/data/`에 있습니다. HTML에는 각 학회의 모든 논문을 미리 넣습니다. JavaScript는 필터만 담당하며, API 첫 페이지만 표시하거나 무한 스크롤로 일부를 숨기지 않습니다. 기본 화면에서 전체 목록을 읽을 수 있고 JS 없이도 제목·초록 발췌·링크가 모두 존재합니다.

페이지: `/ai-conferences/` (NeurIPS), `/ai-conferences/icml/`, `/ai-conferences/iclr/`. GitHub Pages 배포 워크플로에서 디렉터리 전체를 복사합니다. 이번 작업은 외부 AI API나 인증 키를 사용하지 않습니다.

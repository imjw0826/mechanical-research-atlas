# forfuturescientist 주간 논문 작업 설명서

매주 월요일 아침 Orca 봇이 이 문서를 따라 지난주(월–일, KST)의 중요하거나 화제가 된 논문을 골라 한국어 해설을 쓰고 사이트에 올린다.
이 문서가 자동화 프롬프트의 본문이다. 절차를 바꾸려면 이 파일을 고친다.

## 0. 작업 공간

- 저장소: `~/dev/mechanical-research-atlas` (GitHub `imjw0826/mechanical-research-atlas`, 기본 브랜치 `main`)
- 메인 체크아웃에는 커밋하면 안 되는 변경(`data/direct-publications*`)이 있다. **메인 체크아웃에서 작업하지 말고** 임시 worktree를 쓴다.

```bash
cd ~/dev/mechanical-research-atlas
git fetch origin
W=$(mktemp -d /tmp/ffs-weekly.XXXX)
git worktree add --detach "$W" origin/main
cd "$W"
```

끝나면(성공이든 실패든) `git -C ~/dev/mechanical-research-atlas worktree remove --force "$W"`로 지운다.

## 1. 후보 수집

```bash
python3 scripts/forfuturescientist_weekly.py          # 지난주 ISO 주간, 상위 40개
```

`data/forfuturescientist/weekly/<주>-candidates.json`이 생긴다. 각 후보에는 이번 주 관심 신호(`signals`: HN points·댓글, HF 추천, 학술지 게재), `heat`, 공개일, 초록, `already_explained`, `published_before_week`가 있다.
공개일과 상관없이 **이번 주에 이야기된 논문**이 후보다. 예전에 나왔지만 이번 주에 화제가 된 논문도 고를 수 있다.

## 2. 고르기 (6–8편)

1. `already_explained: true`인 논문은 뺀다.
2. 연구 논문만 고른다. 블로그·뉴스·의견 글·제품 소개는 뺀다(eprint, arXiv, 학술지 DOI 페이지만).
3. heat 순서를 출발점으로 삼되, 다음 균형을 맞춘다.
   - AI·머신러닝은 최대 4편. 후보에 있으면 물리·생명·재료·수학·로봇·공학 같은 다른 분야를 최소 2편 넣는다.
   - 학술지 논문(Nature, Science 등)이 후보에 있으면 최소 1편.
   - 같은 연구 그룹·같은 주제(예: 벤치마크 두 편)는 1편만.
4. 자극적인 제목만 있고 내용이 얇은 논문보다 무엇이 새로 가능해졌는지가 분명한 논문을 고른다.

## 3. 원문 확인

고른 논문마다 원문을 직접 읽는다. arXiv는 `https://arxiv.org/html/<id>`(없으면 PDF), 학술지는 DOI 페이지와 공개된 초록·그림을 읽는다.

- 최초 공개일(arXiv는 v1 제출일, 학술지는 온라인 공개일), 저자, 게재처를 확인한다.
- 본문에 쓸 숫자는 원문의 표·그림에서 확인한 것만 쓰고, 실험 조건을 함께 적는다.
- 유료라 초록만 볼 수 있으면 해설에 그 범위를 밝힌다. 내용을 확인할 수 없으면 그 논문은 빼고 다음 후보로 넘어간다.

## 4. 해설 쓰기

`data/forfuturescientist/explainers.json`의 `papers` 배열 **맨 앞에** 추가한다. 기존 항목은 고치지 않는다.

```json
{
  "title": "원문 영어 제목",
  "url": "https://arxiv.org/abs/XXXX.XXXXX  (학술지는 DOI 또는 nature.com/articles/... 주소)",
  "published": "2026-11-25T09:30:49Z",
  "checked_at": "YYYY-MM-DD (오늘)",
  "week": "2026-W48 (후보 파일의 week)",
  "picked_at": "YYYY-MM-DD (오늘)",
  "trend": "HN 512점·댓글 230개, HF 추천 140으로 이번 주 가장 많이 이야기된 물리 논문. (실제 신호를 숫자로)",
  "kind": "preprint 또는 paper",
  "venue": "arXiv 또는 학술지 이름",
  "authors": "제1저자, 제2저자, 제3저자 외",
  "headline": "독자가 궁금해할 질문형 한국어 제목",
  "summary": "두 문장 요약: 무슨 문제이고, 무엇을 했나.",
  "sections": [
    {"title": "문제", "body": "..."},
    {"title": "접근", "body": "..."},
    {"title": "결과", "body": "..."},
    {"title": "한계와 남은 질문", "body": "..."}
  ],
  "sources": [{"name": "논문 전체와 실험 표", "url": "https://arxiv.org/html/..."}]
}
```

작성 원칙(`site/forfuturescientist/collection.md`와 같다):

- 섹션은 4개, 각 3–5문장. 섹션 제목은 내용을 말하는 짧은 문장으로 쓴다(위의 "문제" 같은 단어 하나가 아니라 "긴 글을 읽는 AI에도 기억 관리가 필요하다"처럼).
- 한국어 용어를 먼저 쓰고, 처음 나올 때만 영어 원어를 괄호로 붙인다.
- 시뮬레이션 결과를 실물 결과처럼, 한 벤치마크 개선을 전체 능력 향상처럼 쓰지 않는다. "세계 최초", "혁명"은 논문이 근거를 들어 주장할 때만 따옴표로 쓴다.
- 마지막 섹션에는 반드시 아직 검증되지 않은 범위를 쓴다.
- `trend`에는 왜 이번 주에 화제였는지를 후보 파일의 실제 신호로 쓴다. 예전 논문이면 언제 나왔는데 이번 주에 왜 다시 이야기됐는지 쓴다.

## 5. 검증

```bash
python3 -c "import json;json.load(open('data/forfuturescientist/explainers.json'))"
(cd scripts && python3 -m unittest test_forfuturescientist_feed)
python3 scripts/forfuturescientist_feed.py --from-cache
python3 -c "import json;d=json.load(open('site/forfuturescientist/feed/latest.json'));print(d['week'], d['explained_count'], d['count'])"
```

`week.count`가 이번에 쓴 편수와 같아야 한다. 다르면(예: URL 형식 때문에 빠짐) 원인을 고친다.

## 6. 발행

이번 작업으로 바뀐 파일만 커밋한다.

```bash
git add data/forfuturescientist/explainers.json data/forfuturescientist/weekly/ site/forfuturescientist/feed/
git commit -m "forfuturescientist weekly picks <주>

Co-Authored-By: Claude <noreply@anthropic.com>"
git push origin HEAD:main || { git pull --rebase origin main && git push origin HEAD:main; }
```

GitHub Pages 워크플로가 배포한다. `gh run list --limit 1`로 성공을 확인하고, 실패하면 로그 원인을 보고한다.

## 7. 보고

봇 채팅에 한국어로 짧게 남긴다.

- 이번 주(날짜 범위)에 고른 논문: 질문형 제목, 분야, 화제가 된 이유 한 줄
- 후보 중 일부러 뺀 눈에 띄는 논문과 이유(있으면)
- 사이트: https://imjw0826.github.io/mechanical-research-atlas/forfuturescientist/
- 실패한 단계가 있으면 무엇이 안 됐는지 그대로

## 하지 말 것

- 메인 체크아웃에서 커밋하거나 `data/direct-publications*`를 건드리지 않는다.
- 원문을 확인하지 못한 수치나 내용을 쓰지 않는다.
- 기존 해설, 사이트 디자인, 스크립트를 고치지 않는다. 고칠 점을 발견하면 보고에만 적는다.

# forfuturescientist (공학 뉴스) 데이터 스키마

게시 위치: `site/forfuturescientist/` (GitHub Pages에서 `/forfuturescientist/`)

## site/forfuturescientist/issues/index.json
```json
{"updated":"2026-11-24","issues":[{"date":"2026-11-24","title":"오늘의 헤드라인","lede":"한 줄 요약","count":6}]}
```
최신 날짜가 앞에 온다.

## site/forfuturescientist/issues/YYYY-MM-DD.json
```json
{
  "date": "2026-11-24",
  "title": "이슈 제목(헤드라인)",
  "lede": "오늘 호 요약 2~3문장",
  "items": [
    {
      "id": "2026-11-24-1",
      "kind": "latest | classic | trend | brief",
      "area": "robotics | bio | manufacturing | fluids | thermal | solids | dynamics | materials | ai",
      "headline": "기사 제목(한국어)",
      "summary": "3~5문장 한국어 기사 본문",
      "why": "왜 중요한가 1~2문장",
      "paper": {"title":"원제","authors":["A","B"],"venue":"저널/학회","year":2026,"doi":"10.xxxx/...","url":"https://...","cited_by":0},
      "signals": ["예: Nature 뉴스 보도", "X에서 화제"],
      "sources": [{"name":"출처명","url":"https://..."}]
    }
  ]
}
```
- `latest`: 최근 30일 내 출판/프리프린트
- `classic`: 역사적으로 유명한 논문 ("오늘의 고전")
- `trend`: 여러 논문을 묶은 흐름 분석 (paper는 생략 가능, sources 필수)
- `brief`: 짧은 단신
area id는 아틀라스 본 사이트(site/data.json areas)와 같다.

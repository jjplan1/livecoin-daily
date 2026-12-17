# livecoin-daily — 매일 코인 수급 카드 만들기

이 저장소는 LiveCoin(livecoin.co.kr) 공개 데이터로 '오늘의 코인 수급' 카드뉴스를 만들어
인스타그램(live_coin_service)과 스레드에 올리는 용도다.

흐름: Claude(클라우드)가 posts/<id>/ 에 content.json과 이미지를 만들어 main에 push
→ GitHub Actions `publish` 워크플로가 메타 API로 게시 (approval 환경 승인 후).

## 매일 할 일

1. 데이터 읽기 (WebFetch, 숫자를 페이지 그대로 옮기게 요청)
   - https://livecoin.co.kr/coin-data/today (시장 점수·날씨·위험도·요약·이벤트·상승 초기 신호, 기준 시각)
   - https://livecoin.co.kr/coin-data/upbit/net-buy
   - https://livecoin.co.kr/coin-data/bithumb/net-buy
   - 각 페이지의 기준 시각을 따로 기록한다. 시각이 다르면 카드 footer에 나눠 적는다.
2. 그날의 이야기 하나를 고른다. 예: 거래소별 반대 흐름, 추세와 순매수의 엇갈림, 점수 급변, 공통 신호.
   직전 게시물(posts/ 최신 폴더)과 주제·용어가 겹치지 않게 한다.
3. posts/YYYY-MM-DD-HHMM/content.json 작성 (아래 형식). 카드는 6장.
4. `python generator/render.py posts/<id>` 로 렌더. preview.jpg를 Read로 열어 눈으로 확인.
   글자 넘침이 있으면 렌더러가 멈춘다 → 문장을 줄인다.
5. 검증: 카드·캡션·스레드 글에 나온 모든 숫자를 1번에서 받은 원본과 하나씩 대조.
   계산으로 만든 숫자(예: 점수 차이)는 다시 계산해 확인.
6. status를 "ready"로 바꾸고 commit, push. 커밋 메시지: `post <id>`.
7. 사용자에게 알림: 주제 한 줄, 카드 미리보기, "GitHub에서 승인하면 게시됩니다".

## 콘텐츠 규칙 (반드시)

- 이모티콘 금지. 카드, 캡션, 스레드 글 모두.
- 매수·매도 추천 금지. "오를 코인", "지금 사라", "급등 예상" 같은 표현 금지.
  사실(숫자)과 그 숫자를 읽는 법만 쓴다. 신호 점수는 "상승 확률이 아님"을 유지.
- 페이지에 없는 해석·수치를 지어내지 않는다. 정의는 LiveCoin 용어 사전
  (https://livecoin.co.kr/topics/metric-glossary)과 사이트 안내 문구를 근거로 한다.
- 모든 카드 footer에 기준 시각과 "최근 15분 · 출처 LiveCoin" 표기.
- 어투: 정보를 제공하는 존댓말("~예요", "~입니다"). 첫 카드에 날짜와 시각.
- 마지막 카드에 CTA: "실시간 수급은 프로필 링크 LiveCoin에서".
- 캡션 끝에 고지: "...기준 참고 데이터이며 매수·매도 추천이 아닙니다. 모든 투자 판단과 책임은 본인에게 있습니다."
- 스레드 글은 500자 이내, 대화체 짧은 글 + 질문 하나.
- 오늘의 용어는 매일 바꾼다. 지난 용어 목록은 posts/*/content.json 의 glossary로 확인.

## content.json 형식

```json
{
  "id": "2026-12-17-1239",
  "status": "draft | ready",
  "data_time": {"market_summary": "...", "upbit_net_buy": "...", "bithumb_net_buy": "..."},
  "topic": "한 줄 주제",
  "glossary": "오늘의 용어",
  "instagram": {"caption": "..."},
  "threads": {"text": "...", "image_card": 3},
  "youtube": {"title": "... #shorts", "description": "..."},
  "cards": [{"body": "<h1>...</h1>...", "footer": "순매수 12.17 12:39 기준 · 최근 15분 · 출처 LiveCoin"}]
}
```

카드 body에는 브랜드 줄과 footer가 자동으로 붙는다. body만 쓴다.
쓸 수 있는 클래스는 generator/style.css 참고. 예시는 posts/2026-12-17-1239/content.json.

자주 쓰는 블록
- 제목: `<h1>` (표지, margin-top:110px), `<h2>` (나머지)
- 부제: `<div class="sub">`
- 점수 두 칸: `<div class="grid"><div class="box"><div class="label">업비트</div><div class="big blue">32</div><div class="wx">비</div><div class="small">위험도 보통</div></div>...</div>`
- 순위: `<div class="tight"><div class="box"><div class="label">매수 우위 TOP 3</div><div class="row"><span class="rk">1</span><span class="nm">테더</span><span class="val red">+1.49억 원</span></div>...</div></div>`
- 거래소 비교표: `<div class="box"><div class="vs hd"><span class="c">종목</span><span class="e">업비트</span><span class="e">빗썸</span></div><div class="vs">...</div></div>`
- 키-값: `<div class="kv"><span>거래대금</span><b>6.03억</b></div>`
- 알아두기: `<div class="tip"><b class="t">알아두기 · 제목</b>본문 두 줄</div>`
- CTA: `<div class="cta">실시간 수급은 프로필 링크 LiveCoin에서</div>`
- 색: 매수 우위·플러스 `red`, 매도 우위·마이너스 `blue`, 강조 `mint`, 용어 강조 `style="color:#F5C451"`

## 하지 말 것

- 토큰이나 비밀값을 파일에 쓰지 않는다. 비밀값은 GitHub Secrets에만 있다.
- 이미 게시된 폴더(published.json 있음)는 수정하지 않는다.

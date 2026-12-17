# livecoin-daily

LiveCoin 공개 데이터로 만든 '오늘의 코인 수급' 카드뉴스를 인스타그램과 스레드에 올리는 저장소.

- `posts/<id>/` 게시물 하나 (content.json, card_1~6.jpg, shorts.mp4, preview.jpg)
- `generator/render.py` content.json → 카드 이미지·세로 영상
- `publish/publish.py` 인스타 캐러셀 + 스레드 게시 (Meta 공식 API)
- `.github/workflows/publish.yml` posts/*/content.json이 올라오면 승인 후 게시
- `.github/workflows/refresh-tokens.yml` 토큰 60일 만료 전 자동 갱신 (매월 1일, 15일)

## 필요한 GitHub Secrets

| 이름 | 내용 |
|---|---|
| IG_USER_ID | 인스타그램 계정 ID (Instagram API with Instagram Login) |
| IG_ACCESS_TOKEN | 인스타그램 장기 액세스 토큰 |
| THREADS_USER_ID | 스레드 사용자 ID |
| THREADS_ACCESS_TOKEN | 스레드 장기 액세스 토큰 |
| GH_PAT | 이 저장소의 Secrets 쓰기 권한이 있는 GitHub 토큰 (토큰 자동 갱신용) |

## 승인

Settings → Environments → `approval` 에 Required reviewers를 걸어두면,
게시 전에 GitHub(앱 알림)에서 승인 버튼을 눌러야 올라간다. 완전 자동으로 바꾸려면 reviewer를 빼면 된다.

데이터 출처: https://livecoin.co.kr — 참고용 데이터이며 매수·매도 추천이 아닙니다.

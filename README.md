# 주식 가이드 (국내 저점 매수 후보 PWA · v7)

국내 주식(KOSPI·KOSDAQ) 중 **매출·성장성은 있는데 아직 덜 알려지고 주가가 크게 눌린 종목**을 업종 카테고리별로 정리해 보여 주는 독립 웹앱(PWA)입니다. 뀨앱(물때·바다날씨)과 같은 방식 — GitHub Pages 정적 배포, 별도 서버·로그인 없음, 오프라인 동작.

- 주소: https://terror7940.github.io/stock-guide/
- 저장소: https://github.com/terror7940/stock-guide

## v7에서 달라진 것

- **현재가·전일 대비 등락 반영**: GitHub Actions가 평일 장중 30분마다(09:00~15:30, 15:40 마감, 20:05 애프터마켓 마감 후) 네이버 증권 공개 시세로 `data/stocks.json`·`data/charts.json`을 갱신해 커밋합니다. 앱은 그 JSON을 읽어 보여 줍니다(브라우저가 네이버 API를 직접 부르지 않음 — **초 단위 호가창 실시간은 아니고, 마지막 자동 갱신 시각 기준**입니다).
- **🔄 새로고침 버튼**: 누르면 `data/stocks.json?t=...`, `data/charts.json?t=...`를 새로 받아 즉시 다시 그립니다(페이지 새로고침 없음). 당겨서 새로고침도 같은 동작.
- **등락 표시**: 종목 카드·상세·시장 상황(KOSPI/KOSDAQ)에 `▲ 800 (+3.68%)` / `▼ 800 (-3.68%)` — 한국 증시 관례대로 상승 빨강, 하락 파랑, 보합 회색. 장중/장마감 배지(`market_status`) 포함.
- **차트**: 종목 상세 탭 맨 위 **30분 · 60분 · 일 · 주 · 월** 탭 차트(순수 SVG, 외부 라이브러리 없음). 구간 등락 배지·시작가→현재가·고가·저가를 보여 주고 그래프를 훑으면 그 시점 가격·시각이 뜹니다.
  - 30분/60분봉은 네이버 1분 체결 시세(정규장+시간외)를 30·60분 단위로 묶어(resample) 계산 — 시가=첫 1분 종가, 고가·저가=구간 내 1분 종가 최대·최소, 종가=마지막 1분 종가.
  - 일봉 최근 60거래일 · 주봉 최근 52주 · 월봉 최근 24개월은 네이버 일/주/월봉.
  - 데이터가 없으면 숫자를 지어내지 않고 "차트 데이터를 아직 불러오지 못했어요"로 표시합니다.
- **미니 스파크라인**: 추천 종목 카드 오른쪽에 일봉 최근 20일 선 그래프 + 20일 등락률(색상 = 상승 빨강/하락 파랑).
- **네이버 증권 바로가기**: 추천 종목 카드의 `네이버 증권 ↗` 버튼과 상세 탭의 `네이버 증권에서 보기 ↗` 버튼 모두 `https://m.stock.naver.com/domestic/stock/{코드}/total`(모바일·PC 모두 해당 종목 페이지로 바로 열림)로 새 탭에서 엽니다.

## 화면 구성 (탭 4개)

1. **🔥 추천 종목** (신규 배지) — 업종 카테고리 칩 + 검색 + 정렬 칩(기본순 / 낙폭 큰 순 / PER 낮은 순 / 성장률 높은 순), '경우의 수로 본 추천 3'. 카드에 현재가·전일 대비·시세 시각·시총, 미니 스파크라인, 52주 고점 대비 낙폭, 최근 3개월 수익률, PER/PBR, 매출·영업이익 성장률, 평균 거래대금, 한 줄 이유, 핵심 리스크, 네이버 증권 버튼.
2. **📋 종목 상세** — 현재가·등락, **30분/60분/일/주/월 가격 차트**, 핵심 리스크 배너, 눌림 정도(52주 고점 대비), 1/3/6개월 수익률, 실적 성장, 밸류에이션·유동성 표, 사업 개요, 이유, 네이버 증권 바로가기.
3. **⭐ 관심** — 카드의 ☆로 담아 둔 관심 종목 목록. 기기(브라우저 localStorage)에만 저장.
4. **⚖️ 기준** — 스크리닝 기준 5가지, 시장 상황(KOSPI·KOSDAQ 현재 지수·등락), 용어 풀이, 데이터 출처·기준일(재무 기준일과 시세 기준 시각 분리), 투자 유의 안내.

상단 헤더에 `12-28 18:23 기준 · 평일 장중 30분 자동 갱신` 배지와 `🔄 새로고침` 버튼이 있고, 하단에 `시세 … 기준 · 평일 장중 30분마다 자동 갱신 · 투자 판단은 본인 몫이며 정보 정리 도구입니다.` 문구가 표시됩니다.

## 데이터 파일

- `data/stocks.json` — 종목·시장 데이터. 재무·스크리닝 필드(성장률·PER·PBR·이유·리스크 등)는 2026-12-24 스크리닝 값 그대로이고, 시세 필드(`price`, `change`, `change_pct`, `market_status`, `price_date`, `market_cap_eok`, `high_52w`, `low_52w`, `drawdown_52w`, `updated_at`, `market[].close/change/change_pct/drawdown_52w`)를 스크립트가 갱신합니다. `drawdown_52w = (현재가 ÷ 52주 고가 − 1) × 100`.
- `data/charts.json` — 종목 코드별 5개 구간 시계열.
  ```json
  {
    "updated_at": "2026-12-28 18:23",
    "charts": {
      "272110": {
        "name": "케이엔제이",
        "30m": { "bars": 40, "first_time": "2026-12-24 09:00", "last_time": "2026-12-28 17:30",
                 "start_price": 22050, "end_price": 20950, "change": -1100, "change_pct": -4.99,
                 "high": 22100, "low": 20950,
                 "points": [["2026-12-24 09:00", 22050, 22100, 21800, 21850], "..."] },
        "60m": {}, "day": {}, "week": {}, "month": {}
      }
    }
  }
  ```
  각 point는 `[시각, 시가, 고가, 저가, 종가]`. 실패한 구간은 이전 차트를 `stale: true`로 유지하거나 표시하지 않습니다(숫자를 지어내지 않음).

## 자동 갱신 (GitHub Actions)

`.github/workflows/update-prices.yml` — 평일(월~금) KST 기준:

| KST | UTC cron | 설명 |
|---|---|---|
| 09:00~15:30 30분 간격 | `0,30 0-6 * * 1-5` | 장중 정기 갱신 |
| 15:40 | `40 6 * * 1-5` | 장 마감 후 정리 |
| 20:05 | `5 11 * * 1-5` | 애프터마켓 마감 후 |

- `workflow_dispatch`로 수동 실행 가능.
- `python3 scripts/update_prices.py` 실행 후 `data/stocks.json`·`data/charts.json`에 실제 변경이 있을 때만 커밋·푸시합니다.
- GitHub cron은 정시에 몇 분~십몇 분 늦게 실행될 수 있습니다.
- 이 워크플로는 `push` 이벤트로 트리거되지 않으므로 커밋 루프가 없고, Pages 빌드가 돌도록 `[skip ci]`는 넣지 않았습니다.

## 스크립트 (`scripts/update_prices.py`, Python 표준 라이브러리만)

- 현재가: `https://m.stock.naver.com/api/stock/{code}/basic` → `closePrice`, `compareToPreviousClosePrice`, `fluctuationsRatio`, `marketStatus`, `localTradedAt`
- 종합정보: `https://m.stock.naver.com/api/stock/{code}/integration` → 시가총액·52주 최고/최저
- 지수: `https://m.stock.naver.com/api/index/KOSPI|KOSDAQ/basic`
- 일/주/월봉: `https://api.stock.naver.com/chart/domestic/item/{code}?periodType=dayCandle|weekCandle|monthCandle`
- 1분 체결: `https://fchart.stock.naver.com/sise.nhn?symbol={code}&timeframe=minute&count=500&requestType=0` (EUC-KR XML) → 30분·60분봉으로 리샘플
- 개별 요청 실패 시 기존 값을 유지하고 `WARN`만 출력. 모든 시세가 실패하면 파일을 쓰지 않고 종료 코드 1.

## 파일 목록

- `index.html` — 앱 전체(HTML·CSS·JS 단일 파일, 외부 의존 없음)
- `manifest.webmanifest` — PWA 이름·아이콘·테마(진한 에메랄드 `#0a5447`)
- `sw.js` — 서비스워커, 캐시 이름 `stock-guide-v7` (HTML·`data/stocks.json`·`data/charts.json`은 쿼리스트링 포함 network-first, 아이콘은 cache-first)
- `icon-192.png` · `icon-512.png` — 앱 아이콘
- `data/stocks.json` · `data/charts.json` — 시세·차트 데이터
- `scripts/update_prices.py` — 시세·차트 갱신 스크립트
- `.github/workflows/update-prices.yml` — 자동 갱신 워크플로

## 캐시 버전 관리

`index.html`의 `APP_VERSION`과 `sw.js`의 `CACHE_NAME`을 함께 올리면(예: `stock-guide-v6` → `v7`) 설치된 앱도 새 버전을 받습니다. 데이터(`stocks.json`, `charts.json`)는 버전과 무관하게 network-first로 항상 최신을 읽습니다.

## 설치

폰 크롬/삼성 인터넷으로 https://terror7940.github.io/stock-guide/ 를 열고 메뉴 → **앱 설치**(또는 홈 화면에 추가).

# 주식 가이드 (국내 저점 매수 후보 PWA)

국내 주식(KOSPI·KOSDAQ) 중 **매출·성장성은 있는데 아직 덜 알려지고 주가가 크게 눌린 종목**을 업종 카테고리별로 정리해 보여 주는 독립 웹앱(PWA)입니다. 뀨앱(물때·바다날씨)과 같은 방식 — GitHub Pages 정적 배포, 별도 서버·로그인 없음, 오프라인 동작.

- 주소: https://terror7940.github.io/stock-guide/
- 저장소: https://github.com/terror7940/stock-guide

## 화면 구성 (탭 4개)

1. **🔥 추천 종목** (신규 배지) — 기준일 2026-12-24(목) 종가 기준 기계적 스크리닝으로 새로 뽑힌 12종목. 업종 카테고리 칩 + 검색 + 정렬 칩(기본순 / 낙폭 큰 순 / PER 낮은 순 / 성장률 높은 순), '경우의 수로 본 추천 3'(가장 많이 눌림·가장 싼 PER·성장률 1위). 카드에 현재가·기준일·시총, 52주 고점 대비 낙폭, 최근 3개월 수익률, PER/PBR, 매출·영업이익 성장률, 평균 거래대금, 한 줄 이유, 핵심 리스크.
2. **📋 종목 상세** — 선택한 종목의 맨 위 핵심 리스크 배너, 눌림 정도(52주 고점 대비), 1/3/6개월 수익률, 실적 성장, 밸류에이션·유동성 표, 사업 개요, 이유, 네이버 금융 바로가기.
3. **⭐ 관심** — 카드의 ☆로 담아 둔 관심 종목 목록. 기기(브라우저 localStorage)에만 저장.
4. **⚖️ 기준** — 스크리닝 기준 5가지, 시장 상황(KOSPI·KOSDAQ), 용어 풀이(PER·PBR·52주 고점 대비·영업이익률·ROE·부채비율), 데이터 출처·기준일, 투자 유의 안내.

화면 상단에 기준일과 "기계적 스크리닝 결과이며 추천·보장이 아닙니다" 안내, 하단에 "기준일 · 다음 갱신은 스크리닝을 새로 돌릴 때 · 투자 판단은 본인 몫" 문구가 항상 표시됩니다.

## 데이터 (data/stocks.json)

앱은 실행 시 `data/stocks.json`을 읽어 화면을 그립니다. 목록을 갱신하려면 이 파일만 바꿔 커밋하면 됩니다(서비스워커가 network-first라 새 JSON이 바로 반영됩니다).

```json
{
  "updated_at": "2026-12-25",
  "base_date": "2026-12-24",
  "market_note": "헤더에 표시할 한 줄 시장 메모",
  "source": "네이버 금융 · KRX · DART 등 공개 데이터",
  "categories": [
    { "id": "bio", "name": "바이오", "emoji": "🧬" }
  ],
  "stocks": [
    {
      "id": "123456",
      "name": "종목명",
      "code": "123456",
      "market": "KOSDAQ",
      "category": "bio",
      "price": 12300,
      "price_date": "2026-12-24",
      "market_cap_eok": 3456,
      "drawdown_52w": -42.5,
      "return_1m": -8.2,
      "return_3m": -21.0,
      "return_6m": -33.5,
      "revenue_growth": "+18.2% (2024)",
      "operating_growth": "+25.0% (2024)",
      "per": 12.3,
      "pbr": 0.85,
      "avg_trade_value_eok": 12.0,
      "reason": "한 줄 이유",
      "risk": "핵심 리스크"
    }
  ]
}
```

- `market_cap_eok` · `avg_trade_value_eok` 단위는 **억원**입니다.
- `drawdown_52w` · `return_*`는 **퍼센트 숫자**(예: `-42.5`)입니다.
- 값이 없거나 조회되지 않으면 `null`로 두면 화면에 `-`로 표시됩니다(숫자를 지어내지 않음).
- 선택 필드: `sector`, `op_margin`, `debt_ratio`, `extra`(`[{k, v}]`), `source_note`.

## 파일 목록

- `index.html` — 앱 전체(HTML·CSS·JS 단일 파일, 외부 의존 없음)
- `manifest.webmanifest` — PWA 이름·아이콘·테마(진한 에메랄드 `#0a5447`)
- `sw.js` — 서비스워커, 캐시 이름 `stock-guide-v5` (HTML·JSON은 network-first, 아이콘은 cache-first)
- `icon-192.png` · `icon-512.png` — 앱 아이콘(차트 + 상승 화살표)
- `data/stocks.json` — 후보 종목 데이터

## 캐시 버전 관리

`index.html`의 `APP_VERSION`과 `sw.js`의 `CACHE_NAME`을 함께 올리면(예: `stock-guide-v1` → `v2`) 설치된 앱도 새 버전을 받습니다. 데이터(`stocks.json`)는 버전과 무관하게 network-first로 항상 최신을 읽습니다.

## 설치

폰 크롬/삼성 인터넷으로 https://terror7940.github.io/stock-guide/ 를 열고 메뉴 → **앱 설치**(또는 홈 화면에 추가).

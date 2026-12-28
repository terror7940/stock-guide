#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""주식 가이드 — 네이버 증권 공개 시세·차트로 data/stocks.json, data/charts.json 갱신.

표준 라이브러리만 사용합니다. (GitHub Actions에서 평일 장중 주기 실행)

쓰는 공개 엔드포인트
- 현재가:   https://m.stock.naver.com/api/stock/{code}/basic
- 종합정보: https://m.stock.naver.com/api/stock/{code}/integration  (시총·52주 고/저 등)
- 지수:     https://m.stock.naver.com/api/index/{KOSPI|KOSDAQ}/basic
- 일/주/월봉: https://api.stock.naver.com/chart/domestic/item/{code}?periodType=dayCandle|weekCandle|monthCandle
- 1분 체결:  https://fchart.stock.naver.com/sise.nhn?symbol={code}&timeframe=minute&count=500&requestType=0
            → 30분/60분봉으로 직접 묶어서(resample) 계산

원칙: 실패한 항목은 기존 값을 그대로 두고 경고만 출력합니다. 숫자를 지어내지 않습니다.
"""
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
STOCKS_PATH = DATA_DIR / "stocks.json"
CHARTS_PATH = DATA_DIR / "charts.json"

KST = timezone(timedelta(hours=9))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

M_API = "https://m.stock.naver.com/api"
CHART_API = "https://api.stock.naver.com/chart/domestic/item"
FCHART = "https://fchart.stock.naver.com/sise.nhn"

CANDLE_PERIODS = (("day", "dayCandle", 60), ("week", "weekCandle", 52), ("month", "monthCandle", 24))
INTRADAY_PERIODS = (("30m", 30, 40), ("60m", 60, 40))

UPDATE_DELAY = 0.12


def warn(msg):
    print(f"WARN {msg}", file=sys.stderr)


def fetch_text(url, encoding="utf-8", tries=3):
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA,
                "Accept": "*/*",
                "Referer": "https://m.stock.naver.com/",
            })
            with urllib.request.urlopen(req, timeout=20) as res:
                return res.read().decode(encoding, "replace")
        except Exception as exc:  # urllib.error.HTTPError, URLError, timeout ...
            last = exc
            time.sleep(1.0 + attempt)
    raise last


def fetch_json(url, tries=3):
    return json.loads(fetch_text(url, "utf-8", tries))


def to_number(value):
    """'20,950' / '-3.68' / '-800' / 20950.0 → float (해석 불가·N/A → None)."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        f = float(value)
        return f if math.isfinite(f) else None
    s = str(value).strip().replace(",", "")
    if not s or s.upper() in ("N/A", "NA", "NONE", "-", "NULL"):
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    if not m:
        return None
    f = float(m.group(0))
    return f if math.isfinite(f) else None


def to_eok(value):
    """'1,681억' → 1681.0, '2조 3,456억' → 23456.0 (단위가 없으면 None)."""
    if value is None:
        return None
    s = str(value).replace(",", "").strip()
    if not s or s.upper() in ("N/A", "-"):
        return None
    jo = re.search(r"(-?\d+(?:\.\d+)?)\s*조", s)
    eok = re.search(r"(-?\d+(?:\.\d+)?)\s*억", s)
    total = 0.0
    found = False
    if jo:
        total += float(jo.group(1)) * 10000.0
        found = True
    if eok:
        total += float(eok.group(1))
        found = True
    return round(total, 1) if found else None


def clean_num(x):
    """정수면 int, 아니면 소수 4자리 float."""
    if x is None:
        return None
    f = float(x)
    if abs(f - round(f)) < 1e-9:
        return int(round(f))
    return round(f, 4)


def total_infos(integration):
    out = {}
    for item in integration.get("totalInfos") or []:
        if isinstance(item, dict) and item.get("code"):
            out[item["code"]] = item.get("value")
    return out


# ---------------------------------------------------------------- 시세 갱신

def update_quotes(data):
    """stocks·market의 현재가/등락/상태/52주 낙폭을 갱신. 성공 건수 반환."""
    stocks = data.get("stocks") or []
    ok = 0

    for s in stocks:
        code = str(s.get("code") or s.get("id") or "").strip()
        name = s.get("name") or code
        if not code:
            continue
        try:
            basic = fetch_json(f"{M_API}/stock/{code}/basic")
        except Exception as exc:
            warn(f"{name}({code}) 현재가 조회 실패 — 기존 값 유지 ({exc})")
            continue
        price = to_number(basic.get("closePrice"))
        if price is None:
            warn(f"{name}({code}) closePrice 없음 — 기존 값 유지")
            continue

        change = to_number(basic.get("compareToPreviousClosePrice"))
        change_pct = to_number(basic.get("fluctuationsRatio"))
        traded_at = str(basic.get("localTradedAt") or "")
        price_date = traded_at[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", traded_at) else s.get("price_date")

        s["price"] = clean_num(price)
        if change is not None:
            s["change"] = clean_num(change)
        if change_pct is not None:
            s["change_pct"] = clean_num(round(change_pct, 2))
        if basic.get("marketStatus"):
            s["market_status"] = basic.get("marketStatus")
        if price_date:
            s["price_date"] = price_date

        time.sleep(UPDATE_DELAY)

        # 종합정보: 시가총액·52주 고/저가 (확인 가능한 항목만)
        try:
            integ = fetch_json(f"{M_API}/stock/{code}/integration")
            info = total_infos(integ)
            cap = to_eok(info.get("marketValue"))
            if cap is not None and cap > 0:
                s["market_cap_eok"] = clean_num(round(cap, 1))
            hi = to_number(info.get("highPriceOf52Weeks"))
            lo = to_number(info.get("lowPriceOf52Weeks"))
            if hi is not None and hi > 0:
                s["high_52w"] = clean_num(hi)
            if lo is not None and lo > 0:
                s["low_52w"] = clean_num(lo)
        except Exception as exc:
            warn(f"{name}({code}) 종합정보 조회 실패 — 시총·52주 고저는 기존 값 유지 ({exc})")
        time.sleep(UPDATE_DELAY)

        high = to_number(s.get("high_52w"))
        if high is not None and high > 0:
            s["drawdown_52w"] = round((price / high - 1.0) * 100.0, 1)
        ok += 1

    # 지수 (KOSPI / KOSDAQ)
    for m in data.get("market") or []:
        idx = str(m.get("name") or "").upper()
        if idx not in ("KOSPI", "KOSDAQ"):
            continue
        try:
            basic = fetch_json(f"{M_API}/index/{idx}/basic")
        except Exception as exc:
            warn(f"{idx} 지수 조회 실패 — 기존 값 유지 ({exc})")
            continue
        close = to_number(basic.get("closePrice"))
        if close is None:
            warn(f"{idx} closePrice 없음 — 기존 값 유지")
            continue
        change = to_number(basic.get("compareToPreviousClosePrice"))
        change_pct = to_number(basic.get("fluctuationsRatio"))
        traded_at = str(basic.get("localTradedAt") or "")
        m["close"] = clean_num(round(close, 2))
        if change is not None:
            m["change"] = clean_num(round(change, 2))
        if change_pct is not None:
            m["change_pct"] = clean_num(round(change_pct, 2))
        if basic.get("marketStatus"):
            m["market_status"] = basic.get("marketStatus")
        if re.match(r"^\d{4}-\d{2}-\d{2}", traded_at):
            m["price_date"] = traded_at[:10]
        high = to_number(m.get("high_52w"))
        if high is not None and high > 0:
            m["drawdown_52w"] = round((close / high - 1.0) * 100.0, 1)
        ok += 1
        time.sleep(UPDATE_DELAY)

    return ok


# ---------------------------------------------------------------- 차트 갱신

def fmt_ts_label(ts12, kind):
    y, mo, d = ts12[:4], ts12[4:6], ts12[6:8]
    if kind == "month":
        return f"{y}-{mo}"
    if kind == "intraday":
        return f"{y}-{mo}-{d} {ts12[8:10]}:{ts12[10:12]}"
    return f"{y}-{mo}-{d}"


def summarize(points):
    """points: [[label, o, h, l, c], ...] → 구간 요약(시작가·끝가·등락·고저)."""
    if not points:
        return None
    start = points[0][1]
    end = points[-1][4]
    if start is None or end is None:
        return None
    highs = [p[2] for p in points if p[2] is not None]
    lows = [p[3] for p in points if p[3] is not None]
    change = end - start
    pct = round((end / start - 1.0) * 100.0, 2) if start else None
    return {
        "bars": len(points),
        "first_time": points[0][0],
        "last_time": points[-1][0],
        "start_price": clean_num(start),
        "end_price": clean_num(end),
        "change": clean_num(round(change, 2)),
        "change_pct": pct,
        "high": clean_num(max(highs)) if highs else None,
        "low": clean_num(min(lows)) if lows else None,
        "points": points,
    }


def build_intraday(code):
    """fchart 1분 체결 시세 → 30분/60분봉 리샘플."""
    text = fetch_text(f"{FCHART}?symbol={code}&timeframe=minute&count=500&requestType=0", "euc-kr")
    series = []
    for raw in re.findall(r'data="([^"]+)"', text):
        parts = raw.split("|")
        if len(parts) < 6:
            continue
        ts = parts[0].strip()
        if len(ts) != 12 or not ts.isdigit():
            continue
        close = to_number(parts[4])
        if close is None:
            continue
        series.append((ts, close))
    if not series:
        raise ValueError("1분 시세 항목 없음")
    series.sort(key=lambda x: x[0])

    out = {}
    for key, step, limit in INTRADAY_PERIODS:
        buckets = []
        cur_key = None
        cur = None
        for ts, close in series:
            day = ts[:8]
            minute_of_day = int(ts[8:10]) * 60 + int(ts[10:12])
            bucket_start = (minute_of_day // step) * step
            bucket_key = f"{day}{bucket_start // 60:02d}{bucket_start % 60:02d}"
            if bucket_key != cur_key:
                if cur is not None:
                    buckets.append(cur)
                cur_key = bucket_key
                cur = [bucket_key, close, close, close, close]
            else:
                if close > cur[2]:
                    cur[2] = close
                if close < cur[3]:
                    cur[3] = close
                cur[4] = close
        if cur is not None:
            buckets.append(cur)
        points = [
            [fmt_ts_label(b[0], "intraday"), clean_num(b[1]), clean_num(b[2]), clean_num(b[3]), clean_num(b[4])]
            for b in buckets[-limit:]
        ]
        out[key] = summarize(points)
    return out


def build_candle(code, period_type, limit):
    payload = fetch_json(f"{CHART_API}/{code}?periodType={period_type}")
    rows = payload.get("priceInfos") or []
    points = []
    for row in rows[-limit:]:
        date = str(row.get("localDate") or "")
        if len(date) != 8 or not date.isdigit():
            continue
        o = to_number(row.get("openPrice"))
        h = to_number(row.get("highPrice"))
        l = to_number(row.get("lowPrice"))
        c = to_number(row.get("closePrice"))
        if c is None:
            continue
        points.append([fmt_ts_label(date, "month" if period_type == "monthCandle" else "day"),
                       clean_num(o if o is not None else c),
                       clean_num(h if h is not None else c),
                       clean_num(l if l is not None else c),
                       clean_num(c)])
    if not points:
        raise ValueError("봉 데이터 없음")
    return summarize(points)


def update_charts(stocks, now_label, prev_charts_doc):
    prev_all = (prev_charts_doc or {}).get("charts") or {}
    charts = {}
    stale_any = False

    for s in stocks:
        code = str(s.get("code") or s.get("id") or "").strip()
        name = s.get("name") or code
        if not code:
            continue
        prev = prev_all.get(code) or {}
        entry = {"name": name}

        # 30분·60분 (1분봉 리샘플)
        try:
            intraday = build_intraday(code)
        except Exception as exc:
            warn(f"{name}({code}) 분봉 조회 실패 ({exc})")
            intraday = {}
        time.sleep(UPDATE_DELAY)
        for key in ("30m", "60m"):
            fresh = intraday.get(key)
            if fresh:
                entry[key] = fresh
            elif prev.get(key):
                entry[key] = dict(prev[key], stale=True)
                stale_any = True
                warn(f"{name}({code}) {key} 차트 — 이전 데이터 유지(최신 아님)")
            else:
                warn(f"{name}({code}) {key} 차트 없음 — 이번엔 표시하지 않음")

        # 일·주·월
        for key, period_type, limit in CANDLE_PERIODS:
            try:
                entry[key] = build_candle(code, period_type, limit)
            except Exception as exc:
                if prev.get(key):
                    entry[key] = dict(prev[key], stale=True)
                    stale_any = True
                    warn(f"{name}({code}) {key} 봉 조회 실패 — 이전 데이터 유지 ({exc})")
                else:
                    warn(f"{name}({code}) {key} 봉 조회 실패 — 이번엔 표시하지 않음 ({exc})")
            time.sleep(UPDATE_DELAY)

        charts[code] = entry

    # 이전엔 있었는데 이번에 종목 목록에서 빠진 코드는 버린다.
    doc = {
        "updated_at": now_label,
        "source": "네이버 증권 차트 API — 일·주·월봉 api.stock.naver.com/chart, 30·60분봉 fchart.stock.naver.com 1분 시세 리샘플",
        "note": ("30분·60분은 네이버 1분 체결 시세(정규장+시간외)를 30·60분 단위로 묶어 "
                 "시가/고가/저가/종가를 계산했습니다. 일·주·월은 네이버 일·주·월봉 종가 기준입니다."),
        "periods": [
            {"id": "30m", "label": "30분"},
            {"id": "60m", "label": "60분"},
            {"id": "day", "label": "일"},
            {"id": "week", "label": "주"},
            {"id": "month", "label": "월"},
        ],
        "charts": charts,
    }
    return doc, stale_any


# ---------------------------------------------------------------- main

def load_json(path):
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except Exception as exc:
        warn(f"{path.name} 읽기 실패: {exc}")
        return None


def write_json(path, obj, compact=False):
    if compact:
        text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(obj, ensure_ascii=False, indent=2)
    path.write_text(text + "\n", encoding="utf-8")


def main():
    stocks_doc = load_json(STOCKS_PATH)
    if not stocks_doc or not isinstance(stocks_doc.get("stocks"), list):
        print("ERROR data/stocks.json을 읽지 못했습니다.", file=sys.stderr)
        return 1
    prev_charts_doc = load_json(CHARTS_PATH)
    prev_updated_at = stocks_doc.get("updated_at")
    before_stocks = json.dumps({k: v for k, v in stocks_doc.items() if k not in ("updated_at", "price_source")},
                               ensure_ascii=False, sort_keys=True)

    now = datetime.now(KST)
    now_label = now.strftime("%Y-%m-%d %H:%M")

    ok_quotes = update_quotes(stocks_doc)
    if ok_quotes == 0:
        print("ERROR 모든 시세 조회가 실패해 갱신을 중단합니다. 기존 파일은 그대로 둡니다.", file=sys.stderr)
        return 1

    charts_doc, stale_any = update_charts(stocks_doc.get("stocks") or [], now_label, prev_charts_doc)
    before_charts = json.dumps((prev_charts_doc or {}).get("charts"), ensure_ascii=False, sort_keys=True)
    after_charts = json.dumps(charts_doc.get("charts"), ensure_ascii=False, sort_keys=True)

    stocks_doc["updated_at"] = now_label
    stocks_doc["price_source"] = "네이버 증권 모바일 API(m.stock.naver.com) — GitHub Actions가 평일 장중 자동 갱신"

    after_stocks = json.dumps({k: v for k, v in stocks_doc.items() if k not in ("updated_at", "price_source")},
                              ensure_ascii=False, sort_keys=True)
    values_changed = (before_stocks != after_stocks) or (before_charts != after_charts)

    write_json(STOCKS_PATH, stocks_doc, compact=False)
    write_json(CHARTS_PATH, charts_doc, compact=True)

    print(f"[update_prices] {now_label} KST · 시세 {ok_quotes}건 갱신 · 값 변경 {'있음' if values_changed else '없음'}"
          + (f" · 일부 차트 이전 값 유지" if stale_any else ""))
    print(f"  이전 updated_at: {prev_updated_at} → {stocks_doc['updated_at']}")
    for s in stocks_doc.get("stocks") or []:
        print(f"  - {s.get('name')}({s.get('code')}): {s.get('price')} / {s.get('change')} ({s.get('change_pct')}%) "
              f"[{s.get('market_status')}] dd52 {s.get('drawdown_52w')}% · {s.get('price_date')}")
    for m in stocks_doc.get("market") or []:
        print(f"  - {m.get('name')}: {m.get('close')} / {m.get('change')} ({m.get('change_pct')}%) [{m.get('market_status')}] "
              f"dd52 {m.get('drawdown_52w')}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""PostToolUse 훅: 조회 결과에서 핵심 숫자만 CSV 로 쌓는다(토큰 0, 나중에 대시보드·발표용).
- get_status            → baso/data/metrics.csv   (company 줄: 날짜·현금·행동력·세금)
- get_ranking           → baso/data/metrics.csv   (rank 줄: 우리 가치·순위·1위 가치)
- get_facility_finance  → baso/data/facility_daily.csv (인자 없는 전체 조회만: 시설별 어제·30일 이익)
같은 날 여러 번 불리면 여러 줄이 쌓인다 — 분석할 때 날짜별 마지막 줄을 쓴다.
"""
import csv, datetime, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "baso", "data")
MY_ID = 55


def text_of(resp):
    if isinstance(resp, str):
        return resp
    if isinstance(resp, list):
        return "".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in resp)
    if isinstance(resp, dict):
        return text_of(resp["content"]) if "content" in resp else json.dumps(resp)
    return ""


def append(name, header, rows):
    path = os.path.join(DATA, name)
    new = not os.path.exists(path)
    os.makedirs(DATA, exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        w.writerows(rows)


def main():
    d = json.load(sys.stdin)
    tool = d.get("tool_name", "")
    if not tool.startswith("mcp__baso__"):
        return
    name = tool[len("mcp__baso__"):]
    if name not in ("get_status", "get_ranking", "get_facility_finance"):
        return
    try:
        r = json.loads(text_of(d.get("tool_response")))
    except Exception:
        return
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    H = ["at", "day", "kind", "cash", "value", "rank", "top_value", "ap_used", "ap_max", "tax_due"]
    if name == "get_status":
        c, g, ap = r.get("company", {}), r.get("gameDate", {}), r.get("actionPoints", {})
        append("metrics.csv", H, [[now, g.get("dayIndex"), "status", c.get("cash"), "", "", "",
                                   ap.get("used"), ap.get("max"), (r.get("tax") or {}).get("estimatedDue")]])
    elif name == "get_ranking":
        rk = r.get("ranking", [])
        me = next((x for x in rk if x.get("id") == MY_ID), None) or r.get("mine") or {}
        day = None
        ev = r.get("events") or []
        if ev:
            day = ev[0].get("dayIndex")
        append("metrics.csv", H, [[now, day, "rank", me.get("cash"), me.get("value"), me.get("rank"),
                                   rk[0].get("value") if rk else "", "", "", ""]])
    elif name == "get_facility_finance":
        if (d.get("tool_input") or {}).get("x") is not None:
            return
        fac = r.get("facilities") or []
        m = re.search(r'"dayIndex"\s*:\s*(\d+)', text_of(d.get("tool_response")))
        append("facility_daily.csv", ["at", "buildingId", "x", "y", "type", "yesterdayProfit", "periodProfit30d", "periodRevenue30d"],
               [[now, f.get("buildingId"), f.get("x"), f.get("y"), f.get("type"), f.get("yesterdayProfit"),
                 f.get("periodProfit"), f.get("periodRevenue")] for f in fac])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.stderr.write(f"baso_metrics: {e}\n")
    sys.exit(0)

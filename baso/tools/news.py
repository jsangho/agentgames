#!/usr/bin/env python3
"""게임 상황을 신문 1면처럼 묶은 페이지(baso/news/index.html)를 만든다.

데이터: 게임 조회(행동력 0) + baso/data/news_recs.json(CEO 가 쓰는 추천 결론) + decisions.md·prices.csv.
실행: python3 baso/tools/news.py  → 그다음 publish_files 로 같은 아티팩트에 다시 올린다.
"""
import csv, json, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import watch  # noqa: E402

KO = {"oilwell": "유정", "ranch": "목장", "farm": "농장", "shop": "상점", "studio": "스튜디오",
      "plastic_surgery": "성형외과", "beauty_clinic": "미용", "house": "주택", "retail": "상가",
      "orchard": "과수원", "clinic": "의원"}
ITEMS = {"oil": "원유", "corn": "옥수수", "egg": "달걀", "chicken": "닭고기", "beef": "소고기",
         "soybean": "콩", "potato": "감자", "garlic": "마늘", "natural_gas": "천연가스", "lithium": "리튬",
         "glass": "유리", "chips": "과자", "candy": "사탕", "sportswear": "운동복", "vr_headset": "VR 헤드셋",
         "tire": "타이어"}
OURS = {"oil", "corn", "egg", "chicken"}


def main():
    c = watch.Client(watch.server_url())
    st = c.call("get_status")
    rep = c.call("get_company_report")
    rk = c.call("get_ranking", {"top": 8, "events": 30})
    mk = c.call("get_market")
    day = st["gameDate"]["dayIndex"]
    v = rep["value"]

    # 시장 사건
    market = []
    for it in mk["items"]:
        if it.get("events") or it.get("state"):
            market.append({"key": it["key"], "name": ITEMS.get(it["key"], it.get("name", it["key"])),
                           "price": round(it["price"], 2), "ratio": round(it.get("ratio", 1), 3),
                           "events": it.get("events") or [], "state": it.get("state"), "ours": it["key"] in OURS})
    market.sort(key=lambda m: (not m["ours"], -abs(m["ratio"] - 1)))

    # 시세 추이(우리 품목)
    series = defaultdict(list)
    p = os.path.join(ROOT, "baso/data/prices.csv")
    if os.path.exists(p):
        for r in csv.reader(open(p)):
            if len(r) >= 3 and r[0] in OURS and r[1].isdigit():
                series[r[0]].append([int(r[1]), float(r[2])])
    series = {k: v_[-40:] for k, v_ in series.items()}

    # 경쟁사·도시 사건
    events = [{"day": e.get("dayIndex"), "text": e.get("text", ""), "kind": e.get("kind")}
              for e in rk.get("events", []) if not e.get("text", "").startswith("산들다람쥐")]
    rivals = [{"rank": r["rank"], "name": r["name"], "value": r["value"], "loans": r.get("loans", 0),
               "grade": r.get("grade"), "me": r["id"] == 55} for r in rk.get("ranking", [])]

    # 우리 시설
    fac = [{"id": f["buildingId"], "type": KO.get(f["type"], f["type"]), "p30": f["periodProfit"],
            "y": f["yesterdayProfit"]} for f in rep["operations"]["facilities"]]
    fac.sort(key=lambda f: -f["p30"])

    # 최근 결정
    dec = []
    dp = os.path.join(ROOT, "baso/decisions.md")
    for line in open(dp, encoding="utf-8").read().splitlines()[::-1]:
        m = re.match(r"\|\s*(d\d+)\s*\|\s*([^|]+)\|", line)
        if m:
            dec.append({"day": m.group(1), "text": m.group(2).strip()})
        if len(dec) >= 8:
            break

    recs = json.load(open(os.path.join(ROOT, "baso/data/news_recs.json"), encoding="utf-8"))
    pnl = rep["pnl"]["last30"]
    data = {
        "day": day, "date": st["gameDate"], "value": v["value"], "rank": v["rank"], "of": v["of"],
        "changeMonth": v["changeMonth"], "cash": v["breakdown"]["cash"], "loans": v["breakdown"]["loans"],
        "monthly": [[m["month"], m["value"]] for m in v.get("monthly", [])][-12:],
        "revenue30": pnl["totalRevenue"], "net30": pnl["net"],
        "market": market[:10], "series": series, "events": events[:14], "rivals": rivals,
        "fac": fac, "decisions": dec, "recs": recs,
    }
    tpl = open(os.path.join(HERE, "news_template.html"), encoding="utf-8").read()
    out = tpl.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    os.makedirs(os.path.join(ROOT, "baso/news"), exist_ok=True)
    dst = os.path.join(ROOT, "baso/news/index.html")
    open(dst, "w", encoding="utf-8").write(out)
    print(dst, f"d{day}", len(out), "bytes")


if __name__ == "__main__":
    main()

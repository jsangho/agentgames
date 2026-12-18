#!/usr/bin/env python3
"""시뮬레이터 자동 갱신 + 사업 변경 제안서 (조회·계산만, 게임 상태를 바꾸지 않음).

1) 실측으로 sim_options.json 을 고친다
   - start: 현금·날짜·세금 ← baso/data/metrics.csv 마지막 줄(훅이 get_status·get_ranking 에서 기록)
   - 선택지 steadyMonthly ← baso/facilities.md(watch.py 가 매일 쓰는 시설 30일 이익)의 '본보기 시설'
2) sim.py 로 추가 투자 순위·예산별 조합을 계산한다
3) 줄일 것: 30일 적자 시설(계절성 과수원·가동 초기 제외)
4) baso/sim_report.md 를 덮어쓰고 baso/data/sim_log.csv 에 1순위를 남긴다.
   1순위나 조합이 지난번과 바뀌면 "CHANGED" 를 출력한다(watch.py 가 깨움 줄로 씀).

사용: python3 baso/tools/sim_refresh.py [--quiet]
"""
import csv, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim  # noqa: E402

ROOT = sim.ROOT
DATA = os.path.join(ROOT, "baso", "data")
FAC = os.path.join(ROOT, "baso", "facilities.md")
METRICS = os.path.join(DATA, "metrics.csv")
REPORT = os.path.join(ROOT, "baso", "sim_report.md")
LOG = os.path.join(DATA, "sim_log.csv")
SEASON_END_DAY = 2790  # d664 + 2126 (시즌 끝 2026-12-21 09:00 KST)

# 선택지 ← 본보기 시설(id) 과 반영 비율. 본보기가 가동 초기면 '어제×30' 과 30일 중 큰 값.
TEMPLATES = {
    "ranch_large": ("1889", 1.0),
    "farm_large": ("1878", 1.0),
    "shop_lease_medium": ("2126", 1.0),
    "retail_own_plus_2shops": ("2126", 2 * 0.85),
}
SEASONAL = {"orchard"}


def read_facilities():
    rows = []
    if not os.path.exists(FAC):
        return rows
    for line in open(FAC):
        m = re.match(r"\|\s*\d+\s*\|\s*(\d+)\s*\|\s*(\w+)\s*\|\s*\$?(-?[\d,]+)\s*\|\s*\$?(-?[\d,]+)\s*\|\s*\$?(-?[\d,]+)", line)
        if m:
            i, t, p30, y, y30 = m.groups()
            rows.append({"id": i, "type": t, "p30": int(p30.replace(",", "")),
                         "y": int(y.replace(",", "")), "y30": int(y30.replace(",", ""))})
    return rows


def last_metrics():
    st = {}
    if not os.path.exists(METRICS):
        return st
    for r in csv.DictReader(open(METRICS)):
        if r.get("cash"):
            st["cash"] = float(r["cash"])
        if r.get("day"):
            st["day"] = int(r["day"])
        if r.get("tax_due"):
            st["taxDue"] = float(r["tax_due"])
    return st


def refresh(data, fac):
    s = data["start"]
    m = last_metrics()
    notes = []
    if m.get("day") and m["day"] > s["day"]:
        s["day"] = m["day"]
        s["daysLeft"] = SEASON_END_DAY - m["day"]
    for k in ("cash", "taxDue"):
        if k in m:
            s[k] = m[k]
    if s["day"] > s.get("taxDueDay", 0):
        s["taxDueDay"] += 360
    by_id = {f["id"]: f for f in fac}
    for key, (fid, mul) in TEMPLATES.items():
        f = by_id.get(fid)
        o = data["options"].get(key)
        if not f or not o:
            continue
        v = max(f["p30"], f["y30"]) * mul
        if v > 0 and abs(v - o["steadyMonthly"]) > 0.05 * o["steadyMonthly"]:
            notes.append(f"{key}: 월 ${o['steadyMonthly']/1e3:,.0f}k → ${v/1e3:,.0f}k ({fid} 실측)")
            o["steadyMonthly"] = round(v)
    beauty = sorted(f["p30"] for f in fac if f["type"] == "beauty_clinic")
    if beauty:
        med = beauty[len(beauty) // 2]
        o = data["options"].get("beauty_medium")
        if o and abs(med * 0.8 - o["steadyMonthly"]) > 0.1 * o["steadyMonthly"]:
            notes.append(f"beauty_medium: 월 ${o['steadyMonthly']/1e3:,.0f}k → ${med*0.8/1e3:,.0f}k (우리 미용 중앙값×0.8)")
            o["steadyMonthly"] = round(med * 0.8)
    return notes


def ranked(data, delay=3):
    rows = []
    for key, o in data["options"].items():
        prev = {c: 0.0 for c in sim.CASES}
        for n in range(1, o.get("max", 1) + 1):
            d = sim.delta(data, [(key, n)], delay=delay)
            mg = {c: d[c] - prev[c] for c in sim.CASES}
            prev = {c: d[c] for c in sim.CASES}
            cost = o["build"] + o["land"]
            w = sim.weighted(mg, o["confidence"])
            rows.append({"key": key, "n": n, "cost": cost, "m": mg, "w": w, "ratio": w / cost})
    rows.sort(key=lambda r: -r["ratio"])
    return rows


def greedy(data, rows, borrow):
    s = data["start"]
    budget = s["cash"] - s["taxDue"] - s["monthlyFixed"] * s["minCashMul"] + borrow
    chosen, spent = {}, 0.0
    for r in rows:
        if r["w"] <= 0 or chosen.get(r["key"], 0) != r["n"] - 1 or spent + r["cost"] > budget:
            continue
        chosen[r["key"]] = r["n"]
        spent += r["cost"]
    plan = list(chosen.items())
    d = sim.delta(data, plan, borrow=borrow) if plan else {"low": 0, "base": 0, "high": 0, "margin": 0}
    return budget, plan, spent, d


def main():
    quiet = "--quiet" in sys.argv
    data = sim.load()
    fac = read_facilities()
    notes = refresh(data, fac)
    with open(sim.OPT, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    s = data["start"]
    rows = ranked(data)
    combos = [greedy(data, rows, b) for b in (0, 20e6)]
    young = set(data.get("rampingIds", []))
    cut = [f for f in fac if f["p30"] < 0 and f["type"] not in SEASONAL and f["type"] != "house" and f["id"] not in young]
    seasonal = [f for f in fac if f["p30"] < 0 and f["type"] in SEASONAL]

    L = [f"# 시뮬레이터 보고 d{s['day']} (자동, sim_refresh.py)", "",
         f"남은 {s['daysLeft']}일 · 현금 ${s['cash']/1e6:.2f}M · 미지급세 ${s['taxDue']/1e6:.2f}M. 숫자는 시즌 끝 기업 가치 변화(세후·건물 0.57 반영).", ""]
    if notes:
        L += ["## 실측으로 고친 가정", *[f"- {n}" for n in notes], ""]
    L += ["## 더할 것 (가중 Δ/$ 순, 같은 선택지는 n번째 추가분의 한계 효과)", "",
          "| 선택지 | # | 비용 | 비관 | 기본 | 가중 | Δ/$ |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["w"] <= 0 and r["n"] > 1:
            continue
        L.append(f"| {data['options'][r['key']]['label']} | {r['n']} | ${r['cost']/1e6:.2f}M | {sim.fmt(r['m']['low'])} | "
                 f"{sim.fmt(r['m']['base'])} | {sim.fmt(r['w'])} | {r['ratio']:.1f} |")
    L += ["", "## 예산별 조합", ""]
    for b, (budget, plan, spent, d) in zip((0, 20e6), combos):
        L.append(f"- 대출 ${b/1e6:.0f}M(예산 ${budget/1e6:.1f}M): " + (", ".join(f"{k}×{n}" for k, n in plan) or "없음") +
                 f" → 투자 ${spent/1e6:.2f}M, 가치 Δ 비관 {sim.fmt(d['low'])} / 기본 {sim.fmt(d['base'])}, 정산 최저 여유 {sim.fmt(d['margin'])}")
    L += ["", "## 줄일 것 (30일 적자, 계절성 제외)", ""]
    L += [f"- {f['id']} {f['type']} 30일 ${f['p30']:,} · 어제 ${f['y']:,} → 원인 확인 후 가격·인원 조정, 3개월 연속이면 매각(현금 0.8배·가치 +0.23배) 검토" for f in cut] or ["- 없음"]
    if seasonal:
        L += ["", "계절성(연간으로 판단, get_facility_finance period season): " + ", ".join(f"{f['id']} ${f['p30']:,}" for f in seasonal)]
    L += ["", "> 가정은 baso/data/sim_options.json. 실측 갱신되는 것: 목장·농장·임차 마트·미용. 스튜디오·앱·잠식률은 전략 루프에서 손으로 고친다."]
    with open(REPORT, "w") as f:
        f.write("\n".join(L) + "\n")

    top = rows[0]["key"] if rows else ""
    combo = ";".join(f"{k}x{n}" for k, n in combos[0][1])
    prev = None
    if os.path.exists(LOG):
        lines = list(csv.reader(open(LOG)))
        if len(lines) > 1:
            prev = lines[-1]
    new_file = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["day", "top", "combo_noloan", "base_delta_noloan", "base_delta_20M"])
        w.writerow([s["day"], top, combo, round(combos[0][3]["base"]), round(combos[1][3]["base"])])
    changed = prev is not None and (prev[1] != top or prev[2] != combo)
    if not quiet:
        print("\n".join(L))
    print(("CHANGED " if changed else "SAME ") + f"top={top} combo={combo or '-'}")


if __name__ == "__main__":
    main()

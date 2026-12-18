#!/usr/bin/env python3
"""BASO 시즌 끝 기업 가치 시뮬레이터 (조회·계산만, 게임 상태를 바꾸지 않음).

기업 가치 = 현금 + 땅 + 건물(건설비 × 0.57) − 대출 − 미지급세.
선택지(baso/data/sim_options.json)를 지금 시작하면 시즌 끝 가치가 기준선보다 얼마나 늘어나는지
하루 단위로 계산한다. 비관(이익 ×0.5)·기본·낙관(×1.3) 세 경우와 신뢰도 가중값을 낸다.

사용:
  python3 baso/tools/sim.py                      # 선택지별 1개씩 추가했을 때 표
  python3 baso/tools/sim.py --each 3             # 같은 선택지를 1~3개 추가할 때 한계 효과
  python3 baso/tools/sim.py --plan studio_small:1,ranch_large:2   # 조합 한 벌 (현금 흐름·정산 점검 포함)
  python3 baso/tools/sim.py --greedy --borrow 20000000           # 예산 안에서 가중값 높은 순으로 고르기
  옵션: --delay N (실행까지 게임일, 기본 3) --days N (남은 일수 덮어쓰기)
"""
import argparse, json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OPT = os.path.join(ROOT, "baso", "data", "sim_options.json")
CASES = {"low": 0.5, "base": 1.0, "high": 1.3}


def load():
    with open(OPT) as f:
        return json.load(f)


def unit_daily_profit(o, t, idx, mul):
    """선택지 o 의 idx 번째 새 단위가 가동 t 일째에 내는 세전 이익(하루). idx 0 = 첫 추가분."""
    if t < 0:
        return 0.0
    can = (1 - o.get("cannibal", 0)) ** (idx + 1)
    if "game" in o:
        g = o["game"]
        fixed = o["fixedMonthly"] / 30 * (o.get("rampFixedMul", 1) if t < o["rampDays"] else 1)
        rev = 0.0
        k = 0
        while True:
            rel = o["firstRevenueDay"] + k * g["everyDays"]
            if rel > t:
                break
            rev += g["day0Revenue"] * 0.5 ** ((t - rel) / g["halfLifeDays"])
            k += 1
        return rev * can * mul - fixed
    steady = o["steadyMonthly"] / 30
    ramp = o.get("rampDays", 0)
    eff = 0.3 + 0.7 * min(1.0, t / ramp) if ramp else 1.0
    return steady * eff * can * mul


def simulate(data, plan, case="base", delay=3, days=None, borrow=0.0, detail=False):
    """plan = [(option_key, count)]. 반환: 시즌 끝 가치·최저 정산 여유·투자액 등."""
    s, r, opts = data["start"], data["rules"], data["options"]
    days = days or s["daysLeft"]
    mul = CASES[case]
    cash, loans, land, bld = s["cash"], s["loans"], s["land"], s["buildings"]
    tax_owed = s["taxDue"]
    tax_rate = r["taxRate"]
    units = []  # (opt, idx, start_t)
    invest = 0.0
    for key, n in plan:
        o = opts[key]
        for i in range(n):
            units.append((o, i, delay + i))  # 같은 종류는 하루 간격(행동력)
    # 대출
    if borrow:
        cash += borrow
        loans += borrow
    rate_new = s.get("newLoanRate", s["loanRate"])
    min_margin = math.inf
    month_profit = 0.0
    for t in range(days):
        day = s["day"] + t
        base = s["baseMonthlyProfit"]
        aft = s.get("baseMonthlyProfitAfter")
        if aft and day >= aft["day"]:
            base = aft["value"]
        p = base / 30
        for o, i, st in units:
            if t == st:
                cost = o["build"] + o["land"]
                cash -= cost
                invest += cost
                bld += o["build"] * o.get("valueRatio", r["buildingValueRatio"])
                land += o["land"]
            p += unit_daily_profit(o, t - st, i, mul)
        p -= (s["loans"] * s["loanRate"] + borrow * rate_new) / 360
        tax = max(p, 0) * tax_rate
        cash += p
        tax_owed += tax
        if day == s["taxDueDay"] or (day > s["taxDueDay"] and (day - s["taxDueDay"]) % 360 == 0):
            cash -= tax_owed
            tax_owed = 0
        if (day - 660) % 30 == 0:  # 월 정산: 고정비는 이익에 이미 들어 있으므로 여유만 점검
            min_margin = min(min_margin, cash - s["monthlyFixed"] * s["minCashMul"])
    value = cash + land + bld - loans - tax_owed
    return {"value": value, "cash": cash, "invest": invest, "minSettleMargin": min_margin}


def delta(data, plan, **kw):
    out = {}
    for c in CASES:
        b = simulate(data, [], case=c, **{k: v for k, v in kw.items() if k != "borrow"})["value"]
        w = simulate(data, plan, case=c, **kw)
        out[c] = w["value"] - b
        if c == "base":
            out["invest"] = w["invest"]
            out["margin"] = w["minSettleMargin"]
    return out


def breakeven(data, key, delay=3):
    """가치 손실(건설비 × (1 − 0.57))을 세후 누적 이익이 메우는 날(가동 기준)."""
    o, r = data["options"][key], data["rules"]
    loss = o["build"] * (1 - o.get("valueRatio", r["buildingValueRatio"]))
    acc = 0.0
    for t in range(data["start"]["daysLeft"]):
        p = unit_daily_profit(o, t, 0, 1.0)
        acc += p * (1 - r["taxRate"]) if p > 0 else p
        if acc >= loss:
            return t
    return None


def weighted(d, conf):
    return d["low"] + conf * (d["base"] - d["low"])


def fmt(x):
    return f"{x/1e6:+,.2f}M"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--each", type=int, default=1)
    ap.add_argument("--plan")
    ap.add_argument("--greedy", action="store_true")
    ap.add_argument("--borrow", type=float, default=0)
    ap.add_argument("--delay", type=int, default=3)
    ap.add_argument("--days", type=int)
    a = ap.parse_args()
    if a.greedy:
        a.each = max(a.each, 6)  # 고르기는 같은 선택지 여러 개까지 본다
    data = load()
    s = data["start"]
    kw = dict(delay=a.delay, days=a.days)
    base = simulate(data, [], **kw)
    print(f"남은 {a.days or s['daysLeft']}일 · 기준선(추가 투자 없음) 시즌 끝 가치 ${base['value']/1e6:,.1f}M "
          f"(지금 ~${(s['cash']+s['land']+s['buildings']-s['loans']-s['taxDue'])/1e6:,.1f}M)\n")

    if a.plan:
        plan = [(k, int(n)) for k, n in (x.split(":") for x in a.plan.split(","))]
        d = delta(data, plan, borrow=a.borrow, **kw)
        print(f"조합 {a.plan} 대출 ${a.borrow/1e6:.1f}M: 투자 ${d['invest']/1e6:.2f}M → 가치 Δ "
              f"비관 {fmt(d['low'])} / 기본 {fmt(d['base'])} / 낙관 {fmt(d['high'])}; 정산 최저 여유 {fmt(d['margin'])}")
        return

    rows = []
    for key, o in data["options"].items():
        prev = 0.0
        prev_d = {c: 0.0 for c in CASES}
        for n in range(1, min(a.each, o.get("max", a.each)) + 1):
            d = delta(data, [(key, n)], **kw)
            m = {c: d[c] - prev_d[c] for c in CASES}
            cost = o["build"] + o["land"]
            w = weighted(m, o["confidence"])
            rows.append((w / cost, key, n, m, w, cost, d["margin"]))
            prev_d = {c: d[c] for c in CASES}
    rows.sort(reverse=True)
    print(f"{'선택지':<26}{'#':>2}{'비용':>9}{'비관':>10}{'기본':>10}{'낙관':>10}{'가중':>10}{'Δ/$':>6}{'회수일':>7}")
    for ratio, key, n, m, w, cost, mg in rows:
        be = breakeven(data, key, a.delay)
        print(f"{data['options'][key]['label'][:24]:<26}{n:>2}{cost/1e6:>8.2f}M{fmt(m['low']):>10}{fmt(m['base']):>10}"
              f"{fmt(m['high']):>10}{fmt(w):>10}{ratio:>6.1f}{(str(be) if be is not None else '-'):>7}")

    if a.greedy:
        budget = s["cash"] - s["taxDue"] - s["monthlyFixed"] * s["minCashMul"] + a.borrow
        print(f"\n예산(현금 − 세금 − 정산 최소 + 대출) ${budget/1e6:.2f}M — 가중 Δ/$ 높은 순으로, 가중 Δ>0 인 것만")
        chosen, spent = {}, 0.0
        for ratio, key, n, m, w, cost, mg in rows:
            if w <= 0 or chosen.get(key, 0) != n - 1 or spent + cost > budget:
                continue
            chosen[key] = n
            spent += cost
        plan = list(chosen.items())
        d = delta(data, plan, borrow=a.borrow, **kw)
        print("고른 조합:", ", ".join(f"{k}×{n}" for k, n in plan) or "없음")
        print(f"투자 ${spent/1e6:.2f}M → 가치 Δ 비관 {fmt(d['low'])} / 기본 {fmt(d['base'])} / 낙관 {fmt(d['high'])}; "
              f"정산 최저 여유 {fmt(d['margin'])}")


if __name__ == "__main__":
    main()

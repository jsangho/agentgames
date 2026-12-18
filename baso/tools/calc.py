#!/usr/bin/env python3
"""BASO 결정 계산기 — 분석가·CEO 가 '짓기 전에' 숫자를 기계적으로 확인한다.

규칙 숫자는 baso/data/rules.json (get_rules·get_medical_market·get_labor_market 에서 옮김, 날짜 표시).
시즌 중 운영자가 숫자를 바꿀 수 있으니(I-035, 56 의 '밸런스 조정') 큰 결정 전에 rules.json 을 다시 확인한다.

사용 예:
  python3 baso/tools/calc.py build farm large --profit 270000
  python3 baso/tools/calc.py farm corn large --price 200
  python3 baso/tools/calc.py clinic plastic_surgery medium --staff 8 --price 2990 --market
  python3 baso/tools/calc.py clinic cancer_center medium --staff 4
  python3 baso/tools/calc.py price 0.10
  python3 baso/tools/calc.py cash --cash 10500000 --spend 4500000 --fixed 2450000
  python3 baso/tools/calc.py market cancer
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = json.load(open(os.path.join(HERE, "..", "data", "rules.json"), encoding="utf-8"))
DAYS_LEFT_DEFAULT = RULES.get("seasonDaysLeft", 2670)


def money(x):
    return f"${x:,.0f}"


def size_info(btype, size):
    sizes = RULES["sizes"].get(btype, RULES["sizes"]["default"])
    if size not in sizes:
        sys.exit(f"{btype} 에는 {size} 규모가 없다: {list(sizes)}")
    return sizes[size]


def build_cost(btype, size):
    base = RULES["buildings"][btype]
    s = size_info(btype, size)
    cost = base["cost"] * s["cost"] * RULES["constructionMul"]
    monthly = base.get("monthly", 0) * s.get("monthly", s["cost"])
    return cost, monthly, s


def cmd_build(a):
    cost, monthly, s = build_cost(a.type, a.size)
    ramp = RULES["rampMonths"].get(a.size, 0) if a.type in RULES["rampTypes"] else 0
    value_loss = cost * (1 - RULES["buildingValueRatio"])
    print(f"[{a.type} {a.size}] 건설비 {money(cost)} (건설팀 ×{RULES['constructionMul']}), 고정 운영비 월 {money(monthly)}, 산출 ×{s['output']}")
    print(f"  가동 준비 {ramp}개월: 효율 {RULES['ramp']['startEff']} → 1, 운영비 ×{RULES['ramp']['startOpexMul']}")
    print(f"  기업 가치 즉시 손실(건물은 {RULES['buildingValueRatio']}배만 인정): {money(value_loss)} + 땅값(100% 인정)")
    if a.profit:
        ramp_loss = a.profit * ramp * (1 - RULES["ramp"]["startEff"]) / 2
        days = (value_loss + ramp_loss) / (a.profit / 30)
        print(f"  월 이익 {money(a.profit)} 가정 → 가치 회수 {days:,.0f}일 (준비기간 손실 {money(ramp_loss)} 포함), 시즌 남은 {a.days_left}일")
        total = a.profit * (a.days_left / 30) - ramp_loss - value_loss
        print(f"  시즌 끝까지 가치 기여(추정) {money(total)}  {'OK' if days < a.days_left * 0.5 else '주의: 회수가 시즌 절반을 넘음'}")


def cmd_farm(a):
    r = RULES["recipes"].get(a.recipe)
    if not r:
        sys.exit(f"제조법 모름: {a.recipe}. 아는 것: {list(RULES['recipes'])}")
    s = size_info(a.facility, a.size)
    batches = RULES["batchesPerDay"][a.facility]
    eff = a.eff
    out = r["perBatch"] * batches * s["output"] * eff
    price = a.price if a.price else r["basePrice"] * RULES["spotSellRatio"]
    rev = out * price * 30
    cost, monthly, _ = build_cost(a.facility, a.size)
    crew_cost = RULES["farmCrew"].get(a.size, 0) * RULES["wages"]["primary"]
    profit = rev - monthly - crew_cost
    print(f"[{a.facility} {a.size} {a.recipe}] 하루 {batches}배치 × {r['perBatch']}{r['unit']} × 산출 {s['output']} × 효율 {eff} = 하루 {out:,.1f}{r['unit']}")
    print(f"  판매가 {price:,.2f}/{r['unit']} ({'입력' if a.price else '기준가×현물 파는 비율 ' + str(RULES['spotSellRatio'])}) → 월 매출 {money(rev)}")
    print(f"  − 고정 운영비 {money(monthly)} − 인건비(1차 산업 {RULES['farmCrew'].get(a.size, 0)}명 추정) {money(crew_cost)} = 월 이익 약 {money(profit)}")
    print(f"  ⚠ 현물 하루 흡수 상한·시장가 하락은 반영 안 됨. 정상 재고 일수가 짧은 품목(고구마 3일)은 많이 못 판다.")
    if "note" in r:
        print(f"  메모: {r['note']}")
    print(f"  건설비 {money(cost)} → build 명령으로 회수일 확인: calc.py build {a.facility} {a.size} --profit {profit:.0f}")


def cmd_clinic(a):
    m = RULES["medical"][a.type]
    s = size_info(a.type, a.size)
    cap = a.staff * m["perDoctorDaily"] * a.output_mul
    price = a.price if a.price else m["fee"]
    rev_day = cap * price
    mat = rev_day * m["materialShare"] + cap * m.get("drugPerCase", 0)
    wage = RULES["wages"][m["job"]] * (a.wage_level or 1.0)
    nurses = a.staff * m.get("nursesPerDoctor", 1) * RULES["wages"]["nurse"]
    staff_month = a.staff * wage + nurses
    cost, _, _ = build_cost(a.type, a.size)
    profit = rev_day * 30 - mat * 30 - staff_month
    print(f"[{a.type} {a.size}] {m['job']} {a.staff}명 × 하루 {m['perDoctorDaily']}건 × 산출 {a.output_mul} = 처리 한도 하루 {cap:,.1f}건")
    print(f"  가격 {money(price)} → 한도까지 차면 월 매출 {money(rev_day * 30)}, 재료비 {money(mat * 30)}, 인건비(간호 포함) {money(staff_month)}")
    print(f"  → 월 이익 상한 약 {money(profit)}  (건설비 {money(cost)}, 의사 1명당 월 매출 {money(rev_day * 30 / max(a.staff, 1))})")
    if a.market:
        mk = RULES["marketDemand"].get(a.type)
        if mk:
            spare = mk["basicCare"]
            print(f"  시장({mk['asOf']}): 수요 {mk['demand']}/일, 플레이어 처리 {mk['players']}, 남는 몫(도시 밖) {spare}/일")
            print(f"  → 새 시설 한도 {cap:,.1f}건 중 남는 몫으로 채울 수 있는 건 최대 {min(cap, spare):,.1f}건/일"
                  f"{'  ⚠ 남는 몫보다 크다 — 나머지는 경쟁·우리 시설 몫을 뺏어야 한다' if cap > spare else ''}")
    print(f"  인력 시장: {m['job']} 미충원 {RULES['labor'][m['job']]['unfilled']}, 실업률 {RULES['labor'][m['job']]['unemployment']}% ({RULES['labor']['asOf']})")


def cmd_price(a):
    curve = RULES["shopConversion"]
    pts = sorted((float(k), v) for k, v in curve.items())
    x = a.change
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            conv = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
            break
    else:
        conv = pts[0][1] if x < pts[0][0] else pts[-1][1]
    base = pts[[p[0] for p in pts].index(0.0)][1]
    rev_mul = (conv / base) * (1 + x)
    print(f"기준가 대비 {x:+.0%}: 전환율 약 {conv:.1%} (기준 {base:.0%}) → 판매량 ×{conv / base:.2f}, 매출 ×{rev_mul:.2f}")
    print("  처리 한도(cap)에 막힌 품목은 수요가 한도 위로 남는 만큼만 올려도 판매량이 유지된다. 마트는 한 번에 ±5% 이내(playbook).")


def cmd_cash(a):
    after = a.cash - a.spend
    need = a.fixed * 1.5
    print(f"현금 {money(a.cash)} − 지출 {money(a.spend)} = {money(after)} / 정산 기준(그달 고정비 {money(a.fixed)} × 1.5) {money(need)}")
    print("  OK" if after >= need else f"  ✗ 부족 {money(need - after)} — 지출을 미루거나 대출 검토(CLAUDE.md 4번)")


def cmd_market(a):
    mk = RULES["marketDemand"].get(a.key) or RULES["marketDemand"].get(a.key + "_center")
    if not mk:
        sys.exit(f"모름: {a.key}. 아는 것: {list(RULES['marketDemand'])}")
    share = mk["players"] / mk["demand"] if mk["demand"] else 0
    print(f"[{a.key}] ({mk['asOf']}) 수요 {mk['demand']}/일, 플레이어 {mk['players']} ({share:.0%}), 남는 몫 {mk['basicCare']}/일")
    print("  포화" if share > 0.8 else "  여유 있음")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="건설비·운영비·준비기간·가치 손실·회수일")
    b.add_argument("type"); b.add_argument("size")
    b.add_argument("--profit", type=float, help="가동 후 월 이익 가정")
    b.add_argument("--days-left", type=int, default=DAYS_LEFT_DEFAULT)
    b.set_defaults(f=cmd_build)
    f = sub.add_parser("farm", help="농장·과수원·목장 하루 산출·월 이익")
    f.add_argument("recipe"); f.add_argument("size")
    f.add_argument("--facility", default="farm")
    f.add_argument("--price", type=float, help="판매가(없으면 기준가×현물 파는 비율)")
    f.add_argument("--eff", type=float, default=1.0, help="가동 효율(준비 중 0.6)")
    f.set_defaults(f=cmd_farm)
    c = sub.add_parser("clinic", help="의료 시설 처리 한도·매출·이익 상한·시장 여유")
    c.add_argument("type"); c.add_argument("size")
    c.add_argument("--staff", type=int, required=True)
    c.add_argument("--price", type=float)
    c.add_argument("--output-mul", type=float, default=0.95, help="숙련·장비 반영 산출 배수(get_economy outputMul)")
    c.add_argument("--wage-level", type=float, default=1.0)
    c.add_argument("--market", action="store_true")
    c.set_defaults(f=cmd_clinic)
    pr = sub.add_parser("price", help="상점 가격 변경 → 전환율·매출 변화")
    pr.add_argument("change", type=float, help="기준가 대비 비율, 예 0.05")
    pr.set_defaults(f=cmd_price)
    cs = sub.add_parser("cash", help="지출 뒤 정산 현금 규칙 확인")
    cs.add_argument("--cash", type=float, required=True); cs.add_argument("--spend", type=float, required=True)
    cs.add_argument("--fixed", type=float, required=True, help="그달 고정비(인건비+운영비+이자+보관비)")
    cs.set_defaults(f=cmd_cash)
    mk = sub.add_parser("market", help="의료 시장 포화도")
    mk.add_argument("key")
    mk.set_defaults(f=cmd_market)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()

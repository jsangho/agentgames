#!/usr/bin/env python3
"""전략 루프 공통 데이터 baso/snapshot.md 를 조회만으로 자동 생성한다(행동력 0, Claude 토큰 0).

watch.py 가 정산 때·운영 깨움 때 부른다. CEO 는 '정산 점검' 판단 칸만 손으로 덧붙인다.
분석가는 이 파일 맨 위 날짜가 오늘보다 10일 넘게 오래면 관문 숫자를 직접 조회한다(공통 판단 기준 d822).
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import watch  # noqa: E402

M = lambda n: f"${n/1e6:,.2f}M" if abs(n) >= 1e6 else f"${n/1e3:,.1f}k" if abs(n) >= 1e3 else f"${n:,.0f}"


def safe(c, tool, args=None):
    for _ in range(3):
        try:
            return c.call(tool, args or {})
        except Exception as e:  # 502 등: 두 번 더 시도
            err = e
    print(f"snapshot: {tool} 실패 {err}", file=sys.stderr)
    return None


def main():
    c = watch.Client(watch.server_url())
    st = safe(c, "get_status")
    rep = safe(c, "get_company_report")
    eco = safe(c, "get_economy")
    lab = safe(c, "get_labor_market")
    med = safe(c, "get_medical_market")
    rk = safe(c, "get_ranking", {"top": 10, "events": 15})
    mk = safe(c, "get_market")
    tax = safe(c, "get_tax_status")
    day = st["gameDate"]["dayIndex"]
    g = st["gameDate"]
    out = [f"# 스냅숏 d{day} ({g['year']}-{g['month']:02d}-{g['day']:02d}, 자동 snapshot.py)", "",
           "> 조회만으로 자동 생성. 숫자 출처는 표 제목의 (도구, d###). 판단·점검 결과는 CEO 가 아래 '정산 점검'에 덧붙인다.", ""]

    v = rep["value"]; b = v["breakdown"]; pnl = rep["pnl"].get("lastMonth") or rep["pnl"]["last30"]  # last30 은 월 정산이 두 번 낄 수 있어 lastMonth 사용(d870)
    costs = pnl["costs"]
    fixed = sum(costs.get(k, 0) for k in ("crew", "opex", "salary", "interest", "storage", "storeOpex", "propertyTax"))
    out += [f"## 회사 (get_company_report·get_status, d{day})", "",
            f"- 가치 {M(v['value'])} · {v['rank']}위/{v['of']} · 한 달 {M(v['changeMonth'])} · 하루 {M(v['changeDay'])}",
            f"- 현금 {M(b['cash'])} · 땅 {M(b['land'])} · 건물 {M(b['buildings'])} · 대출 {M(b['loans'])} · 미지급세 {M(-b.get('taxDue', 0))}",
            f"- 지난달(lastMonth) 매출 {M(pnl['totalRevenue'])} · 비용 {M(pnl['totalCosts'])} · 순 {M(pnl['net'])} · 고정비(인건·운영·급여·이자·보관·재산세) {M(fixed)} → 최소 보유(×1.5) {M(fixed*1.5)}",
            f"- **남은 게임 일수 fullDaysLeft {st['season']['fullDaysLeft']}** · 다음 월 정산까지 {st['gameDate']['secondsToMonthlySettlement']}s · 행동력 {st['actionPoints']['left']}/{st['actionPoints']['max']}"]
    if tax:
        out.append(f"- 세금 예상 {M(tax.get('estimatedTax', 0))} · 다음 납부 d{(tax.get('next') or {}).get('day')} (get_tax_status)")
    out.append("")

    # 시설
    crew = {x["id"]: x for x in (eco or {}).get("buildings", [])}
    out += [f"## 시설 (get_company_report operations·get_economy, d{day})", "",
            "| id | 종류 | 크기 | 30일 이익 | 어제 | 인원 실제/목표/최대 | 가격 |", "|---|---|---|---|---|---|---|"]
    for f in sorted(rep["operations"]["facilities"], key=lambda f: -f["periodProfit"]):
        e = crew.get(f["buildingId"], {}); cr = e.get("crew") or {}
        price = e.get("servicePrice") or ""
        out.append(f"| {f['buildingId']} | {f['type']} | {e.get('size','')} | {M(f['periodProfit'])} | {M(f['yesterdayProfit'])} | "
                   f"{cr.get('actual','')}/{cr.get('target','')}/{cr.get('max','')} | {price} |")
    notes = ((eco or {}).get("reports", {}).get("daily", {}) or {}).get("notes", [])
    if notes:
        out += ["", "어제 notes(놓친 손님·인력 부족):"] + [f"- {json.dumps(n, ensure_ascii=False)[:160]}" for n in notes[:12]]
    ss = ((eco or {}).get("reports", {}).get("daily", {}) or {}).get("shopStats", {})
    if ss:
        out += ["", "상점 한도(shopStats): " + "; ".join(
            f"{k} " + ",".join(sorted({i.get('limitedBy', '?') for i in v_.values() if isinstance(i, dict)})) +
            f" 놓친 {sum(i.get('missed', 0) or 0 for i in v_.values() if isinstance(i, dict))}" for k, v_ in ss.items())]
    out.append("")

    # 인력
    if lab:
        out += [f"## 인력 시장 (get_labor_market, d{day}) — 관문: 실업 ≥3%·미충원 0 근처", "",
                "| 직군 | 실업률 | 미충원 | 시장 월급 | 관문 |", "|---|---|---|---|---|"]
        for k, j in lab["jobs"].items():
            ok = "✓" if j["unemployment"] >= 3 and j["unfilled"] < 50 else "✗"
            out.append(f"| {j['name']}({k}) | {j['unemployment']}% | {j['unfilled']:,} | ${j['wage']:,} | {ok} |")
        out.append("")

    # 의료 시장
    if med:
        out += [f"## 의료 시장 (get_medical_market, d{day}) — 남는 몫 = 수요 − 플레이어", "",
                "| 진료과 | 수요/일 | 플레이어 | 남는 몫 |", "|---|---|---|---|"]
        for sp in med.get("specialties", []):
            out.append(f"| {sp['specialty']} | {sp['demand']:,} | {sp['playerClinics']:,} | {sp['demand']-sp['playerClinics']:,} |")
        ref = med.get("elective", {})
        out += ["", "참고가: " + ", ".join(f"{k} ${v.get('refPrice')}" for k, v in ref.items()) +
                f" · 암 수가 ${(med.get('cancer') or {}).get('fee')} · 항암제 재고 {(med.get('prescriptions') or {}).get('oncologyVials')}병", ""]

    # 시세·사건
    if mk:
        ev = [f"{i['key']} ${i['price']:.2f}(×{i.get('ratio',1):.3f}) {','.join(i.get('events') or [])}{' '+i['state'] if i.get('state') else ''}"
              for i in mk["items"] if i.get("events") or i.get("state")]
        out += [f"## 시세 사건 (get_market, d{day})", ""] + [f"- {x}" for x in ev] + [""]

    # 경쟁
    if rk:
        out += [f"## 순위·사건 (get_ranking, d{day})", "", "| 순위 | 회사 | 가치 | 대출 | 등급 |", "|---|---|---|---|---|"]
        out += [f"| {r['rank']} | {r['name']}({r['id']}) | {M(r['value'])} | {M(r.get('loans', 0))} | {r.get('grade','')} |" for r in rk["ranking"]]
        out += [""] + [f"- d{e.get('dayIndex')} {e.get('text','')}" for e in rk.get("events", [])] + [""]

    out += ["## 정산 점검 (CEO 가 전략 루프에서 덧붙임)", ""]
    dst = os.path.join(ROOT, "baso/snapshot.md")
    open(dst, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(dst, f"d{day}", len(out), "lines")


if __name__ == "__main__":
    main()

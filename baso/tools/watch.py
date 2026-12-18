#!/usr/bin/env python3
"""BASO 감시 스크립트 (Claude 없이, 조회 도구만).

baso MCP(HTTP)에 직접 붙어 get_status·get_mail·get_facility_finance 를 주기적으로 조회하고,
Claude 가 움직여야 할 때만 stdout 에 'BASO ...' 한 줄을 낸다(Monitor 가 이 줄로 세션을 깨움).
상태를 바꾸는 도구는 절대 부르지 않는다(CLAUDE.md 1번: 실행자는 CEO 하나).
서버 주소(토큰 포함)는 ~/.claude.json 의 프로젝트 local 설정에서 읽고 어디에도 출력하지 않는다.

사용: python3 -u baso/tools/watch.py [--interval 30] [--ops-every 4] [--min-cash 3820000]
"""
import argparse, csv, json, os, sys, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "baso", "data")
STATE = os.path.join(DATA, "watch_state.json")
DAILY = os.path.join(DATA, "watch_daily.csv")


def server_url():
    cfg = json.load(open(os.path.expanduser("~/.claude.json")))
    s = cfg.get("projects", {}).get(ROOT, {}).get("mcpServers", {}).get("baso")
    if not s or not s.get("url"):
        raise SystemExit("BASO 오류 baso MCP 설정을 찾지 못함 (project local)")
    return s["url"]


class Client:
    def __init__(self, url):
        self.url, self.sid, self.n = url, None, 0
        self.ready = False  # initialize 를 했거나 필요 없음(서버가 세션 없이 받음, d678)

    def _post(self, payload):
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
             "User-Agent": "baso-watch/1.0"}  # 기본 Python UA 는 403
        if self.sid:
            h["Mcp-Session-Id"] = self.sid
        req = urllib.request.Request(self.url, json.dumps(payload).encode(), h, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            sid = r.headers.get("Mcp-Session-Id")
            if sid:
                self.sid = sid
            body = r.read().decode("utf-8", "replace")
            ctype = r.headers.get("Content-Type", "")
        if not body.strip():
            return None
        if "event-stream" in ctype:
            msgs = [json.loads(l[5:].strip()) for l in body.splitlines() if l.startswith("data:") and l[5:].strip()]
            for m in msgs:
                if m.get("id") == payload.get("id"):
                    return m
            return msgs[-1] if msgs else None
        return json.loads(body)

    def init(self):
        self.sid = None
        self.n += 1
        self._post({"jsonrpc": "2.0", "id": self.n, "method": "initialize",
                    "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                               "clientInfo": {"name": "baso-watch", "version": "1"}}})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call(self, tool, args=None):
        for attempt in (0, 1):
            if not self.ready:
                self.init()
                self.ready = True
            self.n += 1
            try:
                m = self._post({"jsonrpc": "2.0", "id": self.n, "method": "tools/call",
                                "params": {"name": tool, "arguments": args or {}}})
            except urllib.error.HTTPError as e:
                if e.code in (400, 404) and attempt == 0:
                    self.sid, self.ready = None, False  # 세션 만료 → 다시 연결
                    continue
                raise
            if m is None or "error" in m:
                raise RuntimeError(f"{tool}: {m and m.get('error')}")
            res = m["result"]
            text = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
            if res.get("isError"):
                raise RuntimeError(f"{tool}: {text[:200]}")
            try:
                return json.loads(text)
            except ValueError:
                return text
        raise RuntimeError(f"{tool}: 재연결 실패")


def build_news():
    """공통 스냅숏(snapshot.py)과 경영 신문 HTML(news.py)을 다시 만든다. 신문이 만들어지면 깨움 줄 꼬리말을 돌려준다."""
    try:
        import importlib, snapshot
        importlib.reload(snapshot)
        snapshot.main()
    except Exception as e:
        print(f"snapshot error: {e}", file=sys.stderr, flush=True)
    if not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "news.py")):
        return ""
    try:
        import importlib, news
        importlib.reload(news)
        news.main()
        return " | 신문 갱신됨 → publish_files(slug=watchlist '경영 신문', as index.html)"
    except Exception as e:
        print(f"news error: {e}", file=sys.stderr, flush=True)
        return ""


def emit(msg):
    print(f"BASO {msg}", flush=True)


NOSESSION = os.path.join(ROOT, "baso", "ALERT_NO_SESSION.txt")


def run_sim(day, why):
    """sim_refresh.py 를 돌려 1순위·조합이 바뀌었으면 깨운다(사업 변경 체제, d668)."""
    import subprocess
    try:
        out = subprocess.run([sys.executable, os.path.join(ROOT, "baso", "tools", "sim_refresh.py"), "--quiet"],
                             capture_output=True, text=True, timeout=120).stdout.strip().splitlines()
    except Exception as e:  # noqa: BLE001
        emit(f"시뮬 오류 d{day}: {e}")
        return
    last = out[-1] if out else ""
    if last.startswith("CHANGED"):
        emit(f"시뮬 d{day}({why}): 추천 변경 {last[8:]} → baso/sim_report.md 보고 /baso-ops(작은 것 실행) 또는 다음 전략 루프")


def check_no_session(st, day, cash):
    """retro d661 A-1: 세션이 죽으면 깨움이 허공으로 간다. Claude 쪽 기록(metrics.csv, 훅이 씀)이
    실제 2시간 넘게 멈추면 복귀용 알림 파일을 남기고 하루 한 번 줄을 낸다."""
    try:
        last = os.path.getmtime(os.path.join(DATA, "metrics.csv"))
    except OSError:
        return
    idle = time.time() - last
    if idle < 7200:
        if os.path.exists(NOSESSION):
            os.remove(NOSESSION)
        return
    if st.get("nosession_day") == day:
        return
    st["nosession_day"] = day
    with open(NOSESSION, "w") as f:
        f.write(f"세션 무응답 {idle/3600:.1f}시간 (d{day}, 현금 ${cash:,.0f}). 복귀하면 CLAUDE.md 7번 복귀 점검부터.\n")
    emit(f"무응답 {idle/3600:.1f}시간 d{day} → 복귀 점검(CLAUDE.md 7번)")


def load_state():
    try:
        return json.load(open(STATE))
    except Exception:
        return {}


CLIENT = None


def url_hash(u):
    import hashlib
    return hashlib.sha256(u.encode()).hexdigest()[:16]


def save_state(st):
    if CLIENT is not None and CLIENT.ready:
        st["mcp_sid"], st["mcp_url_hash"] = CLIENT.sid, url_hash(CLIENT.url)
    st.pop("mcp_url", None)  # 토큰이 든 URL 은 파일에 남기지 않는다
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w"), ensure_ascii=False)
    os.replace(tmp, STATE)


def daily_check(c, st, day):
    """하루 한 번: 시설별 어제 이익을 기록하고 ±30%·$1k 넘게 바뀐 시설만 알린다."""
    ff = c.call("get_facility_finance")
    rows = ff.get("facilities", []) if isinstance(ff, dict) else []
    prev = st.get("yp", {})
    new_file = not os.path.exists(DAILY)
    with open(DAILY, "a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["day", "buildingId", "type", "yesterdayProfit", "periodProfit30d"])
        for r in rows:
            w.writerow([day, r["buildingId"], r["type"], r["yesterdayProfit"], r["periodProfit"]])
    # 기준 = 최근 4일 평균(전날 하나와 비교하면 유정처럼 하루씩 출렁이는 시설이 매일 울림, d249)
    hist = st.setdefault("yp_hist", {})
    alerts = []
    for r in rows:
        b, y = str(r["buildingId"]), r["yesterdayProfit"]
        h = hist.get(b, [])
        if len(h) >= 2 and r["type"] != "orchard":  # 과수원은 수확 철 계절성(d272), 적자전환 경보는 유지
            p = sum(h) / len(h)
            if y < p and (p - y) >= 1000 and (p - y) >= 0.3 * max(abs(p), 1):  # 악화만(retro d661 A-2)
                alerts.append(f"{b}({r['type']}) 4일평균 {p:,.0f}→{y:,.0f}")
        hist[b] = (h + [y])[-4:]
    # 적자 전환: 어제 이익이 0 이상 → 음수가 된 시설 (주인 지시 d232: 바로 알리고 원인·조치)
    losses = []
    for r in rows:
        b, y = str(r["buildingId"]), r["yesterdayProfit"]
        p = prev.get(b)
        if y < 0 and (p is None or p >= 0):
            losses.append(f"{b}({r['type']}) {(p if p is not None else 0):,.0f}→{y:,.0f}")
    total = sum(r["yesterdayProfit"] for r in rows)
    prev_total = st.get("yp_total")
    if rows and total < 0 and (prev_total is None or prev_total >= 0):
        losses.insert(0, f"회사 합계 {total:,.0f}")
    st["yp_total"] = total
    st["yp"] = {str(r["buildingId"]): r["yesterdayProfit"] for r in rows}
    write_facilities(rows, day)
    if losses:
        emit(f"적자전환 d{day}: " + "; ".join(losses[:8]) + " → 주인에게 즉시 알림 + 원인 찾아 고치기")
    if alerts:
        emit(f"시설경보 d{day}: " + "; ".join(alerts[:6]) + " → /baso-ops 에서 원인 확인")


SELF_HOSTED = {"2253"}  # 칸 전부 우리 시설(2254·2256)인 상가 — 공실 경보 제외
PRICE_ITEMS = ["oil", "corn", "egg", "chicken"]  # 시세 예측 품목(우리 산출물·원료)
LIST_ITEMS = {"oil": 1200, "corn": 250}  # 매물 판매 품목: 재고가 이 양 이상이면 깨움(d723 시험 성공, +10.6%)
NO_NEW_HIRE = False  # --no-new-hire: 행동력이 남을 때 '바로 뽑기' 알림 끔(바꾸기는 유지)


def listing_check(c, st, day):
    """하루 한 번: autoSell 끈 품목 재고가 쌓이면 시장가 매물 올리라고 깨운다(실행은 CEO)."""
    rep = c.call("get_company_report")
    inv = {i["item"]: i["qty"] for i in rep.get("finance", {}).get("inventory", {}).get("items", [])}
    due = [(k, inv.get(k, 0)) for k, th in LIST_ITEMS.items() if inv.get(k, 0) >= th]
    invd = rep.get("finance", {}).get("inventory", {})
    used, cap = invd.get("used", 0), invd.get("cap", 0)
    if cap and used >= 0.8 * cap and st.get("store_warned") != day:
        st["store_warned"] = day
        emit(f"창고경보 d{day}: 재고 {used:,.0f}/{cap:,.0f} ({used/cap:.0%}) — 차면 생산·상점 매입이 멈춤 → 즉시 post_listing")
    if due and st.get("list_warned") != day:
        st["list_warned"] = day
        emit(f"매물 d{day}: " + ", ".join(f"{k} {q:,.0f}" for k, q in due) + " → get_market 시장가로 post_listing(baso-ops 3절)")


CAND_MIN_ABILITY = 85  # 이 능력 이상 + 직급 월급 하한 근처면 '바로 뽑기' 후보
CAND_REPLACE_GAP = 20  # 같은 부서 기존 직원보다 이만큼 높고 월급이 같거나 싸면 '바꾸기' 후보


def candidate_check(c, st, day):
    """하루 한 번: 채용 후보(하루 5명, 매일 바뀜)에서 좋은 후보를 알린다(실행은 CEO, hire 행동력 2)."""
    sf = c.call("get_staff")
    staff = [m for m in sf.get("staff", []) if m.get("status") == "employed"]
    seen = set(st.get("cand_seen", []))
    out = []
    for k in sf.get("candidates", []):
        if k["id"] in seen:
            continue
        ab, sal, dept = k.get("ability", 0), k.get("salary", 0), k.get("dept")
        same = [m for m in staff if m.get("dept") == dept]
        weak = min(same, key=lambda m: m.get("ability", 0)) if same else None
        tag = None
        if weak and ab - weak.get("ability", 0) >= CAND_REPLACE_GAP and sal <= weak.get("salary", 0):
            tag = f"바꾸기: {dept} {weak['name']}(능력 {weak['ability']}, ${weak['salary']:,}) 대신"
        elif ab >= CAND_MIN_ABILITY and sal <= 8000 and not NO_NEW_HIRE:
            tag = "바로 뽑기(+2 행동력)"
        if tag:
            out.append(f"#{k['id']} {k['name']} {dept} 능력 {ab} ${sal:,}/월 — {tag}")
    if out:
        emit(f"채용후보 d{day}: " + "; ".join(out[:3]) + " → 오늘 안에 hire(candidateId, dept) 판단(후보는 다음 날 사라짐)")
    st["cand_seen"] = (list(seen) + [k["id"] for k in sf.get("candidates", [])])[-200:]


def bond_check(c, st, day):
    """하루 한 번: 다른 회사 회사채 공모가 새로 뜨면 알린다(subscribe_bond 후보, d708)."""
    cr = c.call("get_credit")
    offs = cr.get("offerings", []) if isinstance(cr, dict) else []
    seen = set(st.get("bond_seen", []))
    new = [o for o in offs if o.get("id") not in seen]
    if new:
        desc = "; ".join(f"#{o.get('id')} {o.get('issuer', o.get('company', '?'))} {o.get('grade', '')} "
                         f"{o.get('coupon', o.get('rate', '?'))} {o.get('years', '?')}년 ${o.get('face', 0):,.0f}" for o in new[:4])
        emit(f"회사채공모 d{day}: {desc} → 담보대출 1.29% 보다 높고 등급 A↑ 면 여유 현금으로 subscribe_bond 검토")
        st["bond_seen"] = (list(seen) + [o.get("id") for o in new])[-100:]


def _recent(st, key, name, day, gap=7):
    """같은 대상 경보는 gap 일에 한 번만."""
    d = st.setdefault(key, {})
    if day - d.get(name, -999) < gap:
        return True
    d[name] = day
    return False


def revenue_checks(c, st, day):
    """주인 지시(d236): 시세·추세·인원·공실 감시. 조회 도구만, 하루 한 번."""
    out = []
    eco = c.call("get_economy")
    blds = eco.get("buildings", []) if isinstance(eco, dict) else []

    # 1) 우리 생산품 시세: 7일 전 대비 −10% 이하
    items = set((eco.get("reports", {}).get("daily", {}).get("produced") or {}).keys())
    items |= {b["recipe"] for b in blds if b.get("recipe")}
    for it in sorted(items):
        try:
            m = c.call("get_market", {"item": it, "days": 8})
            row = (m.get("items") or [{}])[0]
            h = row.get("history") or []
            if len(h) >= 8 and h[0][1] > 0:
                chg = h[-1][1] / h[0][1] - 1
                if chg <= -0.10 and not _recent(st, "w_price", it, day):
                    ev = ",".join(row.get("events") or [])
                    out.append(f"시세하락 {it} {h[0][1]:.2f}→{h[-1][1]:.2f}({chg:+.0%}/7일{' '+ev if ev else ''}{' '+row['state'] if row.get('state') else ''})")
        except Exception as e:
            print(f"price {it}: {e}", file=sys.stderr, flush=True)

    # 2) 느린 하락 추세: 최근 7일 평균 < 30일 평균 × 0.85 (30일 평균 ≥ $1k/일)
    hist = {}
    if os.path.exists(DAILY):
        with open(DAILY) as f:
            for r in csv.DictReader(f):
                try:
                    hist.setdefault(r["buildingId"], {})[int(r["day"])] = (float(r["yesterdayProfit"]), float(r["periodProfit30d"]), r["type"])
                except (ValueError, KeyError):
                    pass
    for b, dd in hist.items():
        days = sorted(dd)[-7:]
        if len(days) < 7 or days[-1] != day:
            continue
        if dd[days[-1]][2] in ("orchard", "studio"):  # 과수원 계절성(d256)·스튜디오 반감기 90일 감소(retro d661 A-2)
            continue
        avg7 = sum(dd[x][0] for x in days) / 7
        avg30 = dd[days[-1]][1] / 30
        if avg30 >= 1000 and avg7 < 0.85 * avg30 and not _recent(st, "w_trend", b, day, gap=14):
            out.append(f"하락추세 {b}({dd[days[-1]][2]}) 7일평균 ${avg7:,.0f} < 30일평균 ${avg30:,.0f}({avg7/avg30-1:+.0%})")

    # 3) 인원 이탈: 시설 실제 인원·간호사가 전날보다 줄었는데 목표는 그대로
    prev = st.get("w_crew", {})
    cur = {}
    for b in blds:
        cr = b.get("crew") or {}
        if not cr:
            continue
        bid = str(b["id"])
        n = cr.get("nurses") or {}
        cur[bid] = [cr.get("actual", 0), cr.get("target", 0), n.get("actual", 0)]
        p = prev.get(bid)
        if p and cr.get("target", 0) >= p[1] and (cr.get("actual", 0) < p[0] or n.get("actual", 0) < p[2]):
            out.append(f"인원이탈 {bid}({b['type']}) {cr.get('jobName','')} {p[0]}→{cr.get('actual',0)}/목표{cr.get('target',0)}"
                       + (f" 간호 {p[2]}→{n.get('actual',0)}" if n.get("actual", 0) < p[2] else ""))
    st["w_crew"] = cur
    try:  # 본사 직원: 위험 구간 진입·퇴사
        sf = c.call("get_staff")
        staff = {str(x["id"]): x for x in sf.get("staff", []) if x.get("status") == "employed"}
        pst = st.get("w_staff", {})
        for sid, x in staff.items():
            if x.get("satisfaction", 100) <= x.get("danger", 0) and pst.get(sid) != "danger":
                out.append(f"직원위험 {x['name']}({x['dept']}) 만족 {x['satisfaction']}≤위험 {x['danger']}")
        for sid in set(pst) - set(staff):
            out.append(f"직원퇴사 id{sid}")
        st["w_staff"] = {sid: ("danger" if x.get("satisfaction", 100) <= x.get("danger", 0) else x.get("state", "ok"))
                         for sid, x in staff.items()}
    except Exception as e:
        print(f"staff: {e}", file=sys.stderr, flush=True)

    # 4) 임대 공실: 입주 세대가 줄거나, 임대 기간(lease-up) 끝났는데 공실 ≥10%
    try:
        rt = c.call("get_rentals")
        pr = st.get("w_rent", {})
        cur_r = {}
        for r in rt.get("buildings", []):
            bid = str(r["buildingId"])
            if r["type"] == "retail" and bid in SELF_HOSTED:
                continue  # 우리 상점이 든 상가: get_rentals 는 NPC 입주만 셈(d731 가짜 공실)
            cur_r[bid] = r["occupied"]
            if bid in pr and r["occupied"] < pr[bid]:
                out.append(f"공실증가 {bid}({r['type']}) 입주 {pr[bid]}→{r['occupied']}/{r['units']} 월세 ${r['rent']:,.0f}")
            elif r.get("leaseUpDaysLeft", 0) == 0 and r["vacancy"] >= 0.10 and not _recent(st, "w_vac", bid, day):
                out.append(f"공실 {bid}({r['type']}) {r['vacancy']:.0%} 월세 ${r['rent']:,.0f}")
        st["w_rent"] = cur_r
    except Exception as e:
        print(f"rentals: {e}", file=sys.stderr, flush=True)

    if out:
        emit(f"수익감시 d{day}: " + "; ".join(out[:8]) + " → 원인 찾아 고치기(/baso-ops)")


MEDICAL = {"beauty_clinic", "plastic_surgery", "clinic", "hospital", "cancer_center"}


# 웹 화면 아이콘별 점검(주인 요청 d263): 🏆순위 · 🏛정부(보조금·규제·GM 공지) · 📺뉴스(사건) · 📜게시판
# 💬채팅·🐿우리 회사는 main 루프(get_status 신호)와 daily_check 가 이미 맡는다.
MY_ID = 55
MY_WORDS = ["산들다람쥐", "포도", "복숭아", "감귤", "옥수수", "달걀", "닭", "원유", "유정", "미용", "성형",
            "게임", "소프트웨어", "주택", "월세", "의사", "전문의", "광업", "항구"]


def panel_checks(c, st, day):
    init = "panel_init" not in st  # 첫 실행은 기준값만 잡고 알리지 않음
    out = []
    # 🏆 순위: 우리 순위 변화, 하루 +10% 이상 뛴 회사, 우리를 추월·추격
    rk = c.call("get_ranking", {"top": 20, "events": 30})
    rows = rk.get("ranking", [])
    prev = st.get("rank_prev", {})
    me = next((r for r in rows if r["id"] == MY_ID), None)
    if me:
        pr = prev.get(str(MY_ID))
        if pr and pr[0] != me["rank"]:
            out.append(f"🏆 우리 순위 {pr[0]}→{me['rank']}위 (가치 ${me['value']:,.0f})")
    for r in rows:
        p = prev.get(str(r["id"]))
        if not p or r["id"] == MY_ID:
            continue
        if p[1] > 0 and r["value"] >= p[1] * 1.10 and not _recent(st, "w_rankjump", str(r["id"]), day, 3):
            out.append(f"🏆 {r['name']}({r['id']}) 가치 하루 {r['value']/p[1]-1:+.0%} → ${r['value']:,.0f}")
        if me and p[0] > (prev.get(str(MY_ID)) or [99])[0] and r["rank"] < me["rank"]:
            out.append(f"🏆 {r['name']}({r['id']}) 우리를 추월 ({r['rank']}위)")
    st["rank_prev"] = {str(r["id"]): [r["rank"], r["value"]] for r in rows}

    # 📺 뉴스·사건: 새 사건 중 우리 품목·사업과 관련된 것 + 뉴타운·재생·규제·발견 같은 큰 사건
    seen_list = list(st.get("ev_seen", []))  # 순서 유지(집합을 잘라 최근 키를 잃던 버그, d809)
    seen = set(seen_list)
    big = ["뉴타운", "재생", "슬럼", "규제", "독점", "담합", "발견", "매장지", "폭등", "폭락", "봉쇄", "파업", "인수"]
    for ev in rk.get("events", []):
        key = f"{ev.get('dayIndex')}|{ev.get('text', '')}"
        if key in seen or f"{ev.get('at')}" in seen:
            continue
        seen.add(key)
        seen_list.append(key)
        t = ev.get("text", "")
        if t.startswith("산들다람쥐"):
            continue
        if any(w in t for w in MY_WORDS) or any(w in t for w in big):
            out.append(f"📺 {t} (d{ev.get('dayIndex')})")
    st["ev_seen"] = seen_list[-300:]

    # 🏛 정부: GM 공지 새 글, 우리가 받을 수 있는 보조금, 독점·담합 경고
    try:
        gm = c.call("get_gm_notices").get("notices", [])
        gseen = set(st.get("gm_seen", []))
        for n in gm:
            k = str(n.get("id") or n.get("at") or n.get("title"))
            if k not in gseen:
                out.append(f"🏛 GM 공지: {str(n.get('title') or n.get('text'))[:80]}")
                gseen.add(k)
        st["gm_seen"] = sorted(gseen)[-100:]
    except Exception:
        pass
    try:
        sub = c.call("list_subsidy_programs")
        el = [f"{p['program']}({len(p.get('eligible') or [])})" for p in sub.get("programs", []) if p.get("eligible")]
        key = ",".join(el)
        if el and key != st.get("sub_key"):
            out.append(f"🏛 받을 수 있는 보조금: {key} → apply_subsidy 검토")
        st["sub_key"] = key
    except Exception:
        pass
    try:
        reg = c.call("get_regulation")
        flag = json.dumps({k: reg.get(k) for k in ("antitrust", "cartel")}, ensure_ascii=False, sort_keys=True)
        if MY_ID and ('"55"' in flag or "산들다람쥐" in flag or f"companyId\": {MY_ID}" in flag) and flag != st.get("reg_flag"):
            out.append("🏛 독점·담합 항목에 우리 회사가 보임 → get_regulation 확인")
        st["reg_flag"] = flag
    except Exception:
        pass

    # 📜 게시판: 새 글 제목
    try:
        bp = c.call("list_board_posts", {"sort": "new"}).get("posts", [])
        last = st.get("board_last", 0)
        new = [p for p in bp if p.get("id", 0) > last]
        for p in new[:3]:
            out.append(f"📜 게시판 #{p['id']} {p.get('title','')[:60]} ({p.get('company','')})")
        if bp:
            st["board_last"] = max(last, max(p.get("id", 0) for p in bp))
    except Exception:
        pass

    if init:
        st["panel_init"] = day
        return
    if out:
        emit(f"화면감시 d{day}: " + " | ".join(out[:8]) + " → /baso-ops 에서 확인")


def write_facilities(rows, day):
    """baso/facilities.md 를 자동으로 덮어쓴다(손으로 고치지 않음)."""
    pos = [r for r in rows if r["periodProfit"] > 0]
    med = sum(r["periodProfit"] for r in pos if r["type"] in MEDICAL)
    tot = sum(r["periodProfit"] for r in pos) or 1
    out = [f"# 시설 성과표 (자동, watch.py, d{day})", "",
           f"의료 비중(흑자 시설 30일 이익 기준): **{med / tot:.1%}** (의료 ${med:,.0f} / 전체 ${tot:,.0f})", "",
           "| 순위 | id | 종류 | 30일 이익 | 어제 이익 | 어제×30 |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        out.append(f"| {i} | {r['buildingId']} | {r['type']} | ${r['periodProfit']:,.0f} | "
                   f"${r['yesterdayProfit']:,.0f} | ${r['yesterdayProfit'] * 30:,.0f} |")
    path = os.path.join(ROOT, "baso", "facilities.md")
    with open(path + ".tmp", "w") as f:
        f.write("\n".join(out) + "\n")
    os.replace(path + ".tmp", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=int, default=10, help="조회 간격(초)")
    ap.add_argument("--ops-every", type=int, default=4, help="게임 N일마다 새 날 시작에 운영 루프 깨움")
    ap.add_argument("--min-cash", type=float, default=3_820_000, help="정산 10분 전 경보 기준 현금")
    ap.add_argument("--no-new-hire", action="store_true", help="'바로 뽑기' 채용 알림 끔(행동력이 남을 때)")
    a = ap.parse_args()
    global NO_NEW_HIRE
    NO_NEW_HIRE = a.no_new_hire

    c = Client(server_url())
    st = load_state()
    # 재시작(Monitor 30분 만료)마다 initialize 하면 서버가 '연결 보고' 알림을 띄운다 → 세션 id 재사용(d678).
    # 서버가 세션을 모르면(400/404) call() 이 알아서 다시 연결한다.
    if st.get("mcp_url_hash") == url_hash(c.url):
        c.sid = st.get("mcp_sid")
        c.ready = True
    global CLIENT
    CLIENT = c
    last_err = 0.0
    emit(f"감시 시작 (간격 {a.interval}s, 운영 {a.ops_every}일마다, 최소 현금 ${a.min_cash:,.0f})")
    while True:
        try:
            s = c.call("get_status")
            gd, ap_ = s["gameDate"], s["actionPoints"]
            day, sts = gd["dayIndex"], gd["secondsToMonthlySettlement"]
            # 서버 하루 정산 멈춤/재개 (I-045, d708): 멈춘 동안 실적 경보는 가짜(0 으로 찍힘)라 끈다
            lpd = s.get("lastProcessedDay")
            if lpd is not None:
                if day - lpd >= 3 and st.get("stall_from") is None:
                    st["stall_from"] = lpd
                    emit(f"서버정산 멈춤 d{day}: lastProcessedDay {lpd} → 실적 경보 끔, 판단 보류(I-045)")
                elif day - lpd < 3 and st.get("stall_from") is not None:
                    emit(f"서버정산 재개 d{day}: lastProcessedDay {lpd} (멈춤 d{st['stall_from']}~) → /baso-ops: 매물 판매 시험(post_listing, watchlist) 시작")
                    st["stall_from"] = None
            cash = s["company"]["cash"]
            check_no_session(st, day, cash)

            # 1) 정산 지남: 정산까지 남은 초가 크게 늘어남
            if st.get("sts") is not None and sts > st["sts"] + 600:
                run_sim(day, "정산")
                emit(f"정산 지남 d{day} 현금 ${cash:,.0f} → /baso-ops (정산 감지 → /baso-strategy, baso/sim_report.md 먼저)" + build_news())
                st["last_ops_day"] = day
            st["sts"] = sts

            # 2) 주인·채팅 신호 (get_status 의 owner*/chat 필드)
            sig = {k: v for k, v in s.items() if ("owner" in k.lower() or k == "chat") and v}
            sig_key = json.dumps(sig, sort_keys=True, ensure_ascii=False)
            if sig and sig_key != st.get("sig"):
                kinds = ", ".join(sig.keys())
                urgent = any("owner" in k.lower() for k in sig)
                emit(f"{'주인' if urgent else '채팅'} 신호 d{day}: {kinds} → /baso-ops" + (" (주인 먼저)" if urgent else ""))
            st["sig"] = sig_key if sig else None

            # 3) 새 날: 메일·시설 하루 점검, N일마다 운영 루프
            if day != st.get("day"):
                st["day"] = day
                if day % 15 == 0:
                    run_sim(day, "15일 주기")
                if day - st.get("last_ops_day", -999) >= a.ops_every and ap_.get("left", 0) > 0:
                    emit(f"운영 d{day} AP {ap_['left']}/{ap_['max']} 다음날까지 {gd['secondsToNextDay']}s 현금 ${cash:,.0f} → /baso-ops (행동력 먼저 쓰고 판단은 뒤에)" + build_news())
                    st["last_ops_day"] = day
                try:
                    mails = c.call("get_mail", {"unreadOnly": True})
                    seen = set(st.get("mail_seen", []))
                    new = [m for m in (mails or []) if isinstance(m, dict) and m.get("id") not in seen]
                    if new:
                        desc = "; ".join(f"#{m['id']} {m.get('from','?')}: {m.get('subject','')[:40]}" +
                                         (" [계약]" if m.get("contract") else "") for m in new[:5])
                        emit(f"새 메일 d{day} {len(new)}건: {desc} → /baso-ops")
                        st["mail_seen"] = (list(seen) + [m["id"] for m in new])[-200:]
                    if st.get("stall_from") is None:  # 정산 멈춘 동안 실적 경보는 가짜
                        daily_check(c, st, day)
                except Exception as e:  # 하루 점검 실패는 다음 날 다시
                    print(f"daily error d{day}: {e}", file=sys.stderr, flush=True)
                try:
                    if st.get("stall_from") is None:
                        revenue_checks(c, st, day)
                except Exception as e:
                    print(f"revenue error d{day}: {e}", file=sys.stderr, flush=True)
                try:
                    bond_check(c, st, day)
                except Exception as e:
                    print(f"bond error d{day}: {e}", file=sys.stderr, flush=True)
                try:
                    panel_checks(c, st, day)
                except Exception as e:
                    print(f"panel error d{day}: {e}", file=sys.stderr, flush=True)

            # 3.5) 매물·창고: 성공할 때까지 매 주기 재시도(d769 — 502 로 하루 점검이 빠지자 창고가 차 유정 생산 멈춤)
            if st.get("list_checked") != day and st.get("stall_from") is None:
                try:
                    listing_check(c, st, day)
                    st["list_checked"] = day
                except Exception as e:
                    print(f"listing error d{day}: {e}", file=sys.stderr, flush=True)

            # 3.6) 채용 후보: 성공할 때까지 재시도, 하루 한 번
            if st.get("cand_checked") != day:
                try:
                    candidate_check(c, st, day)
                    st["cand_checked"] = day
                except Exception as e:
                    print(f"candidate error d{day}: {e}", file=sys.stderr, flush=True)

            # 3.7) 시세 예측(price.py): 하루 한 번, '뚜렷' 방향 신호가 새로 생기거나 바뀐 품목만 알림
            if st.get("price_checked") != day:
                try:
                    import price
                    msgs = price.watch_signal(st, PRICE_ITEMS)
                    st["price_checked"] = day
                    if msgs:
                        emit(f"시세예측 d{day}: " + "; ".join(msgs) + " → baso/price_report.md (매물: 예측 내림이면 시장가×0.99, 아니면 시장가)")
                except Exception as e:
                    print(f"price error d{day}: {e}", file=sys.stderr, flush=True)

            # 4) 정산 10분 전 현금 위험
            if 0 < sts <= 600 and cash < a.min_cash and st.get("cash_warned") != day:
                emit(f"현금위험 d{day} ${cash:,.0f} < ${a.min_cash:,.0f}, 정산까지 {sts}s → 지출 중단·대출 검토")
                st["cash_warned"] = day

            save_state(st)
        except Exception as e:  # 502 등은 다음 주기에 그대로 재시도(다시 initialize 하지 않음 — 연결 알림 방지)
            if time.time() - last_err > 600:
                emit(f"감시 오류 (10분에 한 번만 알림): {type(e).__name__}: {str(e)[:150]}")
                last_err = time.time()
        time.sleep(a.interval)


if __name__ == "__main__":
    main()

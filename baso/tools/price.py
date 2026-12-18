#!/usr/bin/env python3
"""시세 기록·예측 (d795).

  python3 baso/tools/price.py update            # get_market 60일 → baso/data/prices.csv 누적
  python3 baso/tools/price.py forecast [품목..]  # 모델 백테스트 → 5·10일 예측표 + baso/price_report.md
  baso/tools/.venv/bin/python baso/tools/price.py plot [품목..]   # baso/charts/price_<품목>.png

모델(게임 규칙: 시장가는 재고 과부족으로 며칠~몇 주 한 방향, 하루 변동 상한, 사건이 밀어 줌):
  naive    = 내일도 오늘 값
  momentum = 최근 7일 기울기를 매일 0.85배씩 줄여 이어 감
  revert   = 기준가(basePrice) 쪽으로 매일 거리의 5%씩 돌아감
  blend    = momentum 과 revert 평균
품목마다 지난 기록으로 '그때 예측했으면 h일 뒤 얼마나 틀렸나'(walk-forward)를 재서 가장 덜 틀린 모델을 쓴다.
하루 변동은 기록에서 본 최대 일변동률로 자르고, 예측 폭(밴드)은 그 모델의 과거 오차 표준편차.
"""
import csv, json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # baso/
CSV = os.path.join(ROOT, "data", "prices.csv")
REPORT = os.path.join(ROOT, "price_report.md")
CHARTS = os.path.join(ROOT, "charts")
DEFAULT_ITEMS = ["oil", "corn", "egg", "chicken"]
HORIZONS = (5, 10)


# ---------- 기록 ----------
def load():
    """{item: {"base": float, "events": str, "series": {day: price}}}"""
    data = {}
    if not os.path.exists(CSV):
        return data
    for r in csv.DictReader(open(CSV)):
        d = data.setdefault(r["item"], {"base": float(r["base"]), "events": r.get("events", ""), "series": {}})
        d["series"][int(r["day"])] = float(r["price"])
        d["base"], d["events"] = float(r["base"]), r.get("events", "")
    return data


def save(data):
    os.makedirs(os.path.dirname(CSV), exist_ok=True)
    with open(CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "day", "price", "base", "events"])
        for item, d in sorted(data.items()):
            for day in sorted(d["series"]):
                w.writerow([item, day, round(d["series"][day], 4), d["base"], d["events"]])


def update(items):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import watch  # MCP 연결(같은 폴더 설정)
    c = watch.Client(watch.server_url())
    data = load()
    for it in items:
        m = c.call("get_market", {"item": it, "days": 60})
        for x in m.get("items", []):
            d = data.setdefault(x["key"], {"base": x["basePrice"], "events": "", "series": {}})
            d["base"], d["events"] = x["basePrice"], "|".join(x.get("events", []))
            for day, p in x.get("history", []):
                d["series"][int(day)] = float(p)
            # history 마지막 날 다음 날 = 오늘 시장가
            if x.get("history"):
                d["series"][int(x["history"][-1][0]) + 1] = float(x["price"])
    save(data)
    return data


# ---------- 모델 ----------
def _slope(ys):
    n = len(ys)
    if n < 2:
        return 0.0
    mx, my = (n - 1) / 2, sum(ys) / n
    num = sum((i - mx) * (y - my) for i, y in enumerate(ys))
    den = sum((i - mx) ** 2 for i in range(n))
    return num / den


def path(model, hist, base, h, cap):
    """hist: 가격 리스트(과거→오늘). h일 예측 경로."""
    last = hist[-1]
    s = _slope(hist[-7:])
    out = []
    for k in range(1, h + 1):
        if model == "naive":
            nxt = last
        elif model == "momentum":
            nxt = last + s * (0.85 ** k)
        elif model == "revert":
            nxt = last + (base - last) * 0.05
        else:  # blend
            nxt = last + 0.5 * s * (0.85 ** k) + 0.5 * (base - last) * 0.05
        lim = abs(last) * cap
        nxt = max(last - lim, min(last + lim, nxt))
        out.append(nxt)
        last = nxt
    return out


MODELS = ("naive", "momentum", "revert", "blend")


def backtest(hist, base, h, cap, warm=10):
    """모델별 h일 뒤 오차(%) 목록."""
    errs = {m: [] for m in MODELS}
    for t in range(warm, len(hist) - h):
        past, actual = hist[: t + 1], hist[t + h]
        for m in MODELS:
            p = path(m, past, base, h, cap)[-1]
            errs[m].append((p - actual) / actual * 100)
    return errs


def _mae(e):
    return sum(abs(x) for x in e) / len(e) if e else float("nan")


def _sd(e):
    if len(e) < 2:
        return float("nan")
    mu = sum(e) / len(e)
    return math.sqrt(sum((x - mu) ** 2 for x in e) / (len(e) - 1))


def forecast_item(d):
    days = sorted(d["series"])
    hist = [d["series"][x] for x in days]
    base = d["base"]
    ch = [abs(hist[i] / hist[i - 1] - 1) for i in range(1, len(hist))]
    cap = max(ch) if ch else 0.01
    res = {"days": days, "hist": hist, "base": base, "cap": cap, "events": d["events"], "h": {}}
    for h in HORIZONS:
        errs = backtest(hist, base, h, cap)
        score = {m: _mae(e) for m, e in errs.items()}
        best = min(score, key=lambda m: (score[m] if score[m] == score[m] else 1e9))
        p = path(best, hist, base, h, cap)
        res["h"][h] = {"model": best, "mae": score, "path": p, "sd": _sd(errs[best]), "n": len(errs[best])}
    return res


def signal(r):
    """5일 예측 방향과 확신(예측 변화가 과거 오차보다 크면 '뚜렷')."""
    f = r["h"][5]
    chg = (f["path"][-1] / r["hist"][-1] - 1) * 100
    clear = abs(chg) > f["mae"][f["model"]] and f["model"] != "naive"
    d = "오름" if chg > 0.05 else "내림" if chg < -0.05 else "옆걸음"
    return chg, d, clear


def forecast(items, write=True):
    data = load()
    rows, out = [], {}
    for it in items:
        if it not in data or len(data[it]["series"]) < 20:
            continue
        r = forecast_item(data[it])
        out[it] = r
        chg, d, clear = signal(r)
        f5, f10 = r["h"][5], r["h"][10]
        rows.append(
            f"| {it} | d{r['days'][-1]} ${r['hist'][-1]:,.2f} | {r['hist'][-1]/r['base']:.3f} | {r['events'] or '-'} "
            f"| ${f5['path'][-1]:,.2f} ±{abs(f5['sd']):.1f}% | ${f10['path'][-1]:,.2f} ±{abs(f10['sd']):.1f}% "
            f"| {d} {chg:+.1f}%{' (뚜렷)' if clear else ''} | {f5['model']} (5일 오차 {f5['mae'][f5['model']]:.2f}% vs 그대로 {f5['mae']['naive']:.2f}%) |")
    if write and rows:
        lines = [f"# 시세 예측 (자동, price.py) — 기록 {len(next(iter(out.values()))['days'])}일",
                 "",
                 "| 품목 | 오늘 | 기준가 대비 | 사건 | 5일 뒤 | 10일 뒤 | 방향 | 고른 모델(백테스트 평균 오차) |",
                 "|---|---|---|---|---|---|---|---|", *rows, "",
                 "> 읽는 법: ±는 그 모델이 과거에 h일 뒤 틀린 정도(표준편차). '뚜렷'은 예측 변화가 과거 평균 오차보다 클 때만.",
                 "> 사건(봉쇄·전염병)이 끝나는 시점은 모델이 모른다 — 사건 품목은 방향만 믿고 크기는 믿지 않는다.",
                 "> 쓰임: 산출물은 매일 시장가 매물(창고 3,000 한도라 쌓아 두지 않음). 예측은 원료 구매·계약 단가 고정 판단에 쓴다."]
        open(REPORT, "w").write("\n".join(lines) + "\n")
    return out, rows


def watch_signal(st, items):
    """watch.py 하루 한 번: 기록 갱신 → '뚜렷' 방향 신호가 새로 생기거나 바뀐 품목만 문자열로."""
    update(items)
    out, _ = forecast(items)
    prev, msgs = st.setdefault("price_sig", {}), []
    for it, r in out.items():
        chg, d, clear = signal(r)
        key = d if clear else "-"
        if clear and prev.get(it) != key:
            f = r["h"][5]
            msgs.append(f"{it} ${r['hist'][-1]:,.2f} 5일 {d} {chg:+.1f}%(±{abs(f['sd']):.1f}%){' 사건:' + r['events'] if r['events'] else ''}")
        prev[it] = key
    return msgs


# ---------- 그래프 ----------
def plot(items):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for fp in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"):
        if os.path.exists(fp):
            font_manager.fontManager.addfont(fp)
            plt.rcParams["font.family"] = font_manager.FontProperties(fname=fp).get_name()
            break
    plt.rcParams["axes.unicode_minus"] = False
    BLUE, BAND, INK, INK2, GRID = "#257de0", "#cce3fd", "#191919", "#666666", "#e6e6e6"
    out, _ = forecast(items)
    os.makedirs(CHARTS, exist_ok=True)
    files = []
    for it, r in out.items():
        f10 = r["h"][10]
        fig, ax = plt.subplots(figsize=(8, 3.6), dpi=130)
        ax.plot(r["days"], r["hist"], color=BLUE, lw=2)
        fd = [r["days"][-1] + k for k in range(0, 11)]
        fp = [r["hist"][-1]] + f10["path"]
        sd = abs(f10["sd"]) / 100 if f10["sd"] == f10["sd"] else 0
        lo = [p * (1 - sd * math.sqrt(k / 10)) for k, p in enumerate(fp)]
        hi = [p * (1 + sd * math.sqrt(k / 10)) for k, p in enumerate(fp)]
        ax.fill_between(fd, lo, hi, color=BAND, lw=0)
        ax.plot(fd, fp, color=BLUE, lw=2, ls=(0, (4, 3)))
        ax.axhline(r["base"], color=INK2, lw=1, ls=":")
        ax.text(r["days"][0], r["base"], f" 기준가 ${r['base']:,.0f}", color=INK2, fontsize=8, va="bottom")
        ax.annotate(f"오늘 ${r['hist'][-1]:,.2f}", (r["days"][-1], r["hist"][-1]), xytext=(-8, -4),
                    textcoords="offset points", ha="right", va="top", color=INK, fontsize=9)
        ax.annotate(f"10일 뒤 예측 ${fp[-1]:,.2f}", (fd[-1], fp[-1]), xytext=(0, 10),
                    textcoords="offset points", ha="right", color=INK, fontsize=9)
        chg, d, clear = signal(r)
        title = f"{it} 시세 — 실선 실측, 점선 예측({f10['model']}), 띠 = 과거 오차 범위"
        if r["events"]:
            title += f" · 사건: {r['events']}"
        ax.set_title(title, color=INK, fontsize=10, loc="left")
        ax.set_xlabel("게임 날", color=INK2, fontsize=8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(GRID)
        ax.tick_params(colors=INK2, labelsize=8)
        ax.grid(axis="y", color=GRID, lw=0.8)
        fig.tight_layout()
        p = os.path.join(CHARTS, f"price_{it}.png")
        fig.savefig(p, facecolor="white")
        plt.close(fig)
        files.append(p)
    return files


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "forecast"
    items = sys.argv[2:] or DEFAULT_ITEMS
    if cmd == "update":
        update(items)
        print("ok", CSV)
    elif cmd == "forecast":
        _, rows = forecast(items)
        print("\n".join(rows) or "기록 부족(품목당 20일↑ 필요) — 먼저 update")
    elif cmd == "plot":
        for p in plot(items):
            print(p)
    else:
        print(__doc__)

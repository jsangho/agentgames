#!/usr/bin/env python3
"""분석가별 예측 오차 요약 — 전략 루프에서 분석가 프롬프트 첫 줄에 붙인다.

baso/scorecard.md 의 표 줄에서 '오차'(실제 ÷ 예상) 숫자와 맨 끝 '분석가' 칸을 모아
분석가마다 건수·중앙값·방향(낙관/비관)을 한 줄로 낸다. '분야별 경향' 의 최신 문장도 붙인다.

  python3 baso/tools/calibration.py            # 전부
  python3 baso/tools/calibration.py medical    # 한 명(프롬프트에 그대로 붙임)
"""
import os, re, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SC = os.path.join(ROOT, "baso/scorecard.md")


def load():
    ratios, notes = {}, {}
    for line in open(SC, encoding="utf-8"):
        line = line.rstrip()
        m = re.match(r"-\s*([a-z\-]+)(?:\([^)]*\))?\s*:\s*(.+)", line)
        if m:  # 분야별 경향 문장 (뒤에 나온 것이 최신)
            notes[m.group(1)] = m.group(2)[:160]
            continue
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3:
            continue
        whos = [w for w in re.findall(r"[a-z][a-z\-]+", cells[-1].lower())]
        err = re.search(r"(?<![\d.])(\d+(?:\.\d+)?)", re.sub(r"\*", "", cells[-2]))
        if whos and err:
            v = float(err.group(1))
            if 0 < v < 20:
                for who in whos:
                    ratios.setdefault(who, []).append(v)
    return ratios, notes


def line_for(who, ratios, notes):
    r = ratios.get(who, [])
    if r:
        med = statistics.median(r)
        bias = "낙관(실제가 예상보다 작음)" if med < 0.85 else "비관(실제가 예상보다 큼)" if med > 1.15 else "대체로 맞음"
        head = f"보정({who}): 과거 {len(r)}건 실제÷예상 중앙값 {med:.2f} → {bias}."
    else:
        head = f"보정({who}): 만기 지난 기록 없음."
    tail = f" 경향: {notes[who]}" if who in notes else ""
    return head + tail


def main():
    ratios, notes = load()
    names = sys.argv[1:] or sorted(set(ratios) | set(notes))
    for n in names:
        print(line_for(n, ratios, notes))


if __name__ == "__main__":
    main()

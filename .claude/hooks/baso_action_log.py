#!/usr/bin/env python3
"""PostToolUse 훅: 상태를 바꾸거나 행동력을 쓰는 baso 도구 호출을 자동 기록한다.
- baso/actions.log     : 사람이 읽는 한 줄 기록
- baso/data/actions.jsonl : 기계가 읽는 기록(계산기·대시보드용)
조회 도구(get_/list_/read_)와 wait_for_next_day 는 기록하지 않는다. 토큰류 키는 가린다.
"""
import json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG = os.path.join(ROOT, "baso", "actions.log")
JSONL = os.path.join(ROOT, "baso", "data", "actions.jsonl")
SKIP = ("get_", "list_", "read_", "wait_for_next_day", "mark_read")
SECRET = re.compile(r"token|secret|password|api[_-]?key|authorization", re.I)


def redact(o):
    if isinstance(o, dict):
        return {k: ("***" if SECRET.search(str(k)) else redact(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [redact(v) for v in o]
    return o


def response_text(resp):
    if isinstance(resp, str):
        return resp
    if isinstance(resp, list):
        return " ".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in resp)
    if isinstance(resp, dict):
        if "content" in resp:
            return response_text(resp["content"])
        return json.dumps(resp, ensure_ascii=False)
    return str(resp)


def main():
    data = json.load(sys.stdin)
    tool = data.get("tool_name", "")
    if not tool.startswith("mcp__baso__"):
        return
    name = tool[len("mcp__baso__"):]
    if name.startswith(SKIP):
        return
    args = redact(data.get("tool_input") or {})
    text = response_text(data.get("tool_response"))
    text = re.sub(r"(?i)(token[\"'=: ]+)[A-Za-z0-9._-]{8,}", r"\1***", text)
    m = re.search(r'"dayIndex"\s*:\s*(\d+)', text)
    day = int(m.group(1)) if m else None
    err = bool(re.search(r'"error"|실패|거부|부족합니다|cannot|invalid', text, re.I))
    kind = "ap" if name.startswith(("survey_", "quote_")) else "act"
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    summary = text.replace("\n", " ")[:240]
    os.makedirs(os.path.dirname(JSONL), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{now}\td{day if day is not None else '?'}\t{kind}\t{'ERR' if err else 'ok'}\t{name}\t"
                f"{json.dumps(args, ensure_ascii=False)}\t{summary}\n")
    with open(JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": now, "day": day, "kind": kind, "ok": not err, "tool": name,
                            "args": args, "result": text[:2000]}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # 기록 실패가 게임 행동을 막지 않게
        sys.stderr.write(f"baso_action_log: {e}\n")
    sys.exit(0)

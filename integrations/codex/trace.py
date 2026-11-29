"""Codex hook receiver and Windows terminal preview; experimental, stdlib only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import uuid

EVENTS = {"SessionStart", "PreToolUse", "PostToolUse", "Stop", "SessionEnd"}
LIMIT = 1024 * 1024


def clean(value, limit=4096):
    text = str(value or "")
    text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text)
    text = "".join(c for c in text if c.isprintable() or c in "\n\t")
    text = re.sub(r"(?i)(\b\w*(?:API_?KEY|TOKEN|PASSWORD|SECRET)\s*=\s*)(\"[^\"]*\"|'[^']*'|[^\s;]+)", r"\1[已隐藏]", text)
    text = re.sub(r"(?i)(--(?:api-key|token|password|secret)(?:=|\s+))(\"[^\"]*\"|'[^']*'|[^\s;]+)", r"\1[已隐藏]", text)
    text = re.sub(r"(?i)(Bearer\s+)[A-Za-z0-9_.~+/=-]+", r"\1[已隐藏]", text)
    text = re.sub(r"sk-[A-Za-z0-9_-]{12,}", "[已隐藏]", text)
    return text[:limit] + ("\n[片段已截断]" if len(text) > limit else "")


def exit_code(response):
    if isinstance(response, dict):
        for key in ("exit_code", "exitCode"):
            value = response.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                return value
        for key in ("metadata", "result"):
            if isinstance(response.get(key), dict):
                value = exit_code(response[key])
                if value is not None:
                    return value
    return None


def normalize(payload, demo=False):
    if not isinstance(payload, dict):
        raise ValueError("事件必须为 JSON 对象")
    event = payload.get("hook_event_name")
    session = payload.get("session_id")
    if event not in EVENTS or not isinstance(session, str) or not session.strip() or len(session) > 256:
        raise ValueError("事件名称或对话编号无效")
    tool_event = event in ("PreToolUse", "PostToolUse")
    if tool_event and payload.get("tool_name") != "Bash":
        return None
    if tool_event and not all(isinstance(payload.get(k), str) and 0 < len(payload[k]) <= 256 and payload[k].isprintable() for k in ("tool_use_id", "turn_id")):
        raise ValueError("终端事件缺少调用或回合编号，无法可靠配对")
    inputs = payload.get("tool_input")
    inputs = inputs if isinstance(inputs, dict) else {}
    response = payload.get("tool_response")
    output = response if isinstance(response, str) else json.dumps(response, ensure_ascii=False) if response is not None else ""
    return {
        "format": "ibox-codex-prototype-1", "demo": bool(demo),
        "session_id": session, "turn_id": clean(payload.get("turn_id"), 256),
        "tool_use_id": clean(payload.get("tool_use_id"), 256),
        "event": event, "cwd": clean(payload.get("cwd"), 1024),
        "session_source": clean(payload.get("source"), 64),
        "command": clean(inputs.get("command"), 8192),
        "command_cwd": clean(inputs.get("workdir") or inputs.get("cwd"), 1024),
        "output": clean(output), "exit_code": exit_code(response),
    }


def capture(root, payload, demo=False):
    event = normalize(payload, demo)
    if event is None:
        return None
    serialized = json.dumps(event, ensure_ascii=False, sort_keys=True)
    identity = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    session_key = hashlib.sha256(event["session_id"].encode("utf-8")).hexdigest()
    folder = root / "events" / session_key
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (identity + ".json")
    if target.exists():
        return target
    event["received_at"] = datetime.now(timezone.utc).isoformat()
    temporary = folder / ("." + uuid.uuid4().hex + ".tmp")
    try:
        temporary.write_text(json.dumps(event, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()
    return target


def read_sessions(root):
    sessions = {}
    damaged = 0
    for path in (root / "events").glob("*/*.json"):
        try:
            event = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(event, dict) or event.get("format") != "ibox-codex-prototype-1":
                damaged += 1
                continue
            required = ("session_id", "received_at", "event", "turn_id", "tool_use_id", "cwd", "command", "command_cwd", "output")
            if not all(isinstance(event.get(k), str) for k in required) or "exit_code" not in event or "demo" not in event:
                damaged += 1
                continue
            sessions.setdefault(event["session_id"], []).append(event)
        except (OSError, ValueError, KeyError):
            damaged += 1
    if damaged:
        print("记录不完整：%d 个事件文件无法读取或格式不受支持。" % damaged, file=sys.stderr)
    result = []
    for session_id, events in sessions.items():
        events.sort(key=lambda e: e["received_at"])
        calls = {}
        for event in events:
            if event["event"] not in ("PreToolUse", "PostToolUse"):
                continue
            key = (event["turn_id"], event["tool_use_id"])
            call = calls.setdefault(key, {"command": "", "pre": None, "post": None})
            call["command"] = event["command"] or call["command"]
            if event["event"] == "PreToolUse":
                call["pre"] = event
            elif call["post"] is None or event["exit_code"] is not None:
                call["post"] = event
        for call in calls.values():
            post = call["post"]
            call["command"] = ((post or {}).get("command") or (call["pre"] or {}).get("command") or "")
            code = post["exit_code"] if post else None
            call["status"] = "结果未返回" if post is None else "退出状态未知" if code is None else "命令成功" if code == 0 else "命令失败"
        result.append({"session_id": session_id, "cwd": events[-1]["cwd"],
                       "demo": any(e["demo"] for e in events), "events": events,
                       "calls": list(calls.values()), "updated_at": events[-1]["received_at"]})
    return sorted(result, key=lambda s: s["updated_at"], reverse=True)


def show_session(session, detail=None):
    print("\nCodex 命令足迹 · " + ("模拟事件，尚非真实接入" if session["demo"] else "本机接收的事件，来源待接入验证"))
    print("对话编号  " + clean(session["session_id"]))
    print("最近事件的目录  " + session["cwd"])
    calls = session["calls"]
    counts = {s: sum(c["status"] == s for c in calls) for s in ("命令成功", "命令失败", "结果未返回", "退出状态未知")}
    print("事实摘要  已记录 %d 次请求；成功 %d，失败 %d，结果未返回 %d，退出状态未知 %d。" % (len(calls), *counts.values()))
    print("  开始事件仅代表请求已记录；命令成功不等于整个任务完成。")
    if detail is not None:
        call = calls[detail]
        event = call["post"] or call["pre"]
        print("\n状态  " + call["status"])
        print("命令原文\n" + call["command"])
        print("本条事件的目录  " + (event["cwd"] or "未提供"))
        if event["command_cwd"]:
            print("命令参数指定的目录  " + event["command_cwd"])
        print("  此处按事件提供的信息显示；命令内部切换目录的行为尚未展开。")
        print("结果片段\n" + (call["post"]["output"] if call["post"] else "尚未收到结束结果。"))
        print("\n解释模式  事实记录；此原型尚未加入参数讲解或模型总结。")
    else:
        for number, call in enumerate(calls, 1):
            preview = call["command"].replace("\n", " ")[:70] or "事件没有提供命令文字"
            print("  [%d] %s  ·  %s" % (number, preview, call["status"]))


def watch(root, session_id):
    print("实时查看已打开，按 Ctrl+C 返回。Windows 也可按回车返回。")
    try:
        import msvcrt
    except ImportError:
        msvcrt = None
    previous = None
    try:
        while True:
            selected = next((s for s in read_sessions(root) if s["session_id"] == session_id), None)
            signature = json.dumps(selected, ensure_ascii=False, sort_keys=True)
            if signature != previous and selected:
                if sys.stdout.isatty():
                    print("\033[2J\033[H", end="")
                show_session(selected)
                print("\n实时事实记录 · 回车或 Ctrl+C 返回")
                previous = signature
            if msvcrt and msvcrt.kbhit() and msvcrt.getwch() in ("\r", "\x1b", "q"):
                return
            time.sleep(.5)
    except KeyboardInterrupt:
        return


def view(root):
    while True:
        sessions = read_sessions(root)
        print("\nCodex 命令足迹 · 对话列表")
        for number, session in enumerate(sessions, 1):
            print("  [%d] %s · %s · %d 次请求%s" % (
                number, Path(session["cwd"]).name, clean(session["session_id"], 45),
                len(session["calls"]), " · 模拟数据" if session["demo"] else ""))
        if not sessions:
            print("  尚无记录。生成配置不代表 Codex 已启用采集。")
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            for session in sessions:
                show_session(session)
            return
        choice = input("\n编号打开，r 刷新，回车退出 > ").strip()
        if not choice:
            return
        if not choice.isdecimal() or not 1 <= int(choice) <= len(sessions):
            continue
        session_id = sessions[int(choice) - 1]["session_id"]
        while True:
            selected = next((s for s in read_sessions(root) if s["session_id"] == session_id), None)
            if selected is None:
                print("这段对话的记录已移除，返回列表。")
                break
            show_session(selected)
            choice = input("\n编号展开，w 实时查看，r 刷新，回车回列表 > ").strip()
            if not choice:
                break
            if choice == "w":
                watch(root, session_id)
            elif choice.isdecimal() and 1 <= int(choice) <= len(selected["calls"]):
                show_session(selected, int(choice) - 1)
                input("\n回车回到这段对话 > ")


def make_config(root, destination):
    script = Path(__file__).resolve()
    args = [Path(sys.executable).resolve().as_posix(), script.as_posix(), "capture", "--records", root.as_posix()]
    if any(any(c in a for c in '"%!\r\n') for a in args):
        raise ValueError("Windows 配置样本的路径不能含引号、百分号、感叹号或换行")
    command = " ".join('"' + a + '"' for a in args)
    hooks = {}
    for event in ("SessionStart", "PreToolUse", "PostToolUse", "Stop", "SessionEnd"):
        group = {"hooks": [{"type": "command", "command": command, "timeout": 3}]}
        if event in ("PreToolUse", "PostToolUse"):
            group["matcher"] = "^Bash$"
        hooks[event] = [group]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as stream:
        json.dump({"description": "iBox Codex 本机命令足迹试验", "hooks": hooks}, stream, ensure_ascii=False, indent=2)
    print("接入样本已生成，尚未安装或信任：" + str(destination))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "view", "demo", "config"))
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.records.resolve()
    if args.action == "capture":
        data = sys.stdin.buffer.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("事件超过 1 MiB，未保存；需要检查输出采集范围")
        payload = json.loads(data)
        capture(root, payload)
        if payload.get("hook_event_name") == "Stop":
            print("{}")  # Stop expects JSON; this requests no continuation or permission changes.
    elif args.action == "demo":
        if (root / "events").exists():
            raise ValueError("演示需选择一个没有事件记录的新目录，避免混入真实记录")
        samples = json.loads(Path(__file__).with_name("demo-events.json").read_text(encoding="utf-8"))
        for payload in samples:
            capture(root, payload, demo=True)
        view(root)
    elif args.action == "view":
        view(root)
    else:
        if args.output is None:
            parser.error("config requires --output; no Codex settings are overwritten")
        make_config(root, args.output.resolve())


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as error:
        print("iBox 命令足迹未完成：" + clean(error), file=sys.stderr)
        raise SystemExit(1)

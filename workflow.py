#!/usr/bin/env python3
"""Run the Dot pilot against just one Feishu app and one signed-in user."""

import argparse
import getpass
import json
import re
import subprocess
import sys
import tempfile
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "node_modules" / ".bin" / "lark-cli"
BINDING = ROOT / ".local" / "inbox.json"
PROFILE = "dot-feishu-workflow"
USER_SCOPES = (
    "calendar:calendar:read calendar:calendar.event:read "
    "task:task:read task:task:write"
)


class WorkflowError(Exception):
    pass


def run_cli(*args, profile=True, interactive=False, input_text=None):
    if not CLI.exists():
        raise WorkflowError("请先运行 ./setup.sh。")
    command = [str(CLI)]
    if profile:
        command.extend(("--profile", PROFILE))
    command.extend(args)
    result = subprocess.run(
        command, input=input_text, text=True, capture_output=not interactive
    )
    if interactive:
        if result.returncode:
            raise WorkflowError("飞书 CLI 设置失败，请查看上方提示。")
        return None
    try:
        payload = json.loads(result.stdout)
    except ValueError as error:
        raise WorkflowError(result.stderr.strip() or "飞书 CLI 未返回 JSON。") from error
    if result.returncode or (isinstance(payload, dict) and payload.get("ok") is False):
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        details = " ".join(str(error[field]) for field in ("message", "hint") if error.get(field))
        raise WorkflowError(details or result.stderr.strip() or "飞书 CLI 请求失败。")
    return payload


def data(*args):
    payload = run_cli(*args)
    if payload.get("ok") is not True or "data" not in payload:
        raise WorkflowError("飞书 CLI 返回了无法识别的结果。")
    return payload["data"]


def owner():
    identity = run_cli("whoami", "--as", "user")
    user_id = (identity.get("onBehalfOf") or {}).get("openId", "")
    if (
        identity.get("brand") != "feishu"
        or not user_id.startswith("ou_")
        or not identity.get("appId")
    ):
        raise WorkflowError("请先用本项目的飞书应用完成用户授权。")
    return {"app_id": identity["appId"], "user_id": user_id}


def initialize(args):
    profiles = run_cli("profile", "list", profile=False)
    saved = next((entry for entry in profiles if entry["name"] == PROFILE), None)
    if saved is None:
        print("请在浏览器完成飞书应用创建。", flush=True)
        options = ("config", "init", "--name", PROFILE, "--brand", "feishu")
        if args.manual:
            app_id = input("App ID: ").strip()
            if not re.fullmatch(r"cli_[A-Za-z0-9]+", app_id):
                raise WorkflowError("App ID 格式无效。")
            secret = getpass.getpass("App Secret（输入不会显示）: ")
            if not secret.strip():
                raise WorkflowError("App Secret 不能为空。")
            run_cli(*options, "--app-id", app_id, "--app-secret-stdin",
                    profile=False, interactive=True, input_text=secret + "\n")
        else:
            run_cli(*options, "--new", "--lang", "zh", profile=False, interactive=True)
    elif saved.get("brand") != "feishu":
        raise WorkflowError("同名 profile 已绑定 Lark，请为本项目使用飞书应用。")
    else:
        print(f"复用已配置的独立 profile {PROFILE}。", flush=True)
    return {"profile": PROFILE, "configured": True}


def authorize():
    if subprocess.run(
        [str(CLI), "--profile", PROFILE, "auth", "check", "--scope", USER_SCOPES],
        capture_output=True,
    ).returncode:
        run_cli("auth", "login", "--scope", USER_SCOPES, interactive=True)
    return verify()


def verify():
    run_cli("auth", "check", "--scope", USER_SCOPES, "--json")
    owner()
    return {"profile": PROFILE, "scopes_present": True, "next": "python3 workflow.py agenda"}


def setup(args):
    if args.stage == "verify":
        return verify()
    if args.stage == "authorize":
        return authorize()
    configured = initialize(args)
    if args.stage == "init":
        return configured
    print("按 docs/feishu-bot.md 给该应用添加权限、设置可用范围并发布版本。", flush=True)
    input("飞书应用已发布后按回车继续授权。")
    return authorize()


def agenda(args):
    zone = ZoneInfo(args.timezone)
    day = args.date or datetime.now(zone).date()
    start = datetime.combine(day, datetime.min.time(), tzinfo=zone)
    end = datetime.combine(day + timedelta(days=1), datetime.min.time(), tzinfo=zone)
    result = data("calendar", "+agenda", "--as", "user", "--start",
                  start.isoformat(), "--end", end.isoformat())
    events = [
        {key: event[key] for key in ("summary", "start_time", "end_time", "app_link") if key in event}
        for event in result
    ]
    return {"date": day.isoformat(), "timezone": args.timezone, "events": events}


def bot_ping(args):
    if not args.apply:
        return {"preview": "向与该应用绑定的本人飞书账号发送一条测试私信。"}
    recipient = owner()
    result = data(
        "im", "+messages-send", "--as", "bot", "--user-id", recipient["user_id"],
        "--text", "Dot 飞书助手已连接。请把需要跟进的事项发到这里。",
    )
    state = {**recipient, "chat_id": result.get("chat_id", "")}
    if not state["chat_id"].startswith("oc_"):
        raise WorkflowError("机器人发信结果缺少会话 ID，无法建立收件箱。")
    BINDING.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=BINDING.parent, delete=False) as file:
        json.dump(state, file)
    Path(file.name).replace(BINDING)
    return {"bound": True, "message_id": result.get("message_id")}


def inbox(_args):
    if not BINDING.exists():
        raise WorkflowError("请先运行 bot-ping --apply，绑定你和测试机器人的私聊。")
    recipient = owner()
    saved = json.loads(BINDING.read_text())
    if any(saved.get(key) != value for key, value in recipient.items()):
        raise WorkflowError("当前飞书应用或用户与收件箱绑定不一致，请重新运行 bot-ping。")
    if not str(saved.get("chat_id", "")).startswith("oc_"):
        raise WorkflowError("收件箱绑定缺少有效的会话 ID。")
    end = datetime.now(timezone.utc)
    params = {
        "container_id_type": "chat", "container_id": saved["chat_id"],
        "start_time": str(int((end - timedelta(days=1)).timestamp())),
        "end_time": str(int(end.timestamp()) + 1),
        "sort_type": "ByCreateTimeDesc", "page_size": 50,
    }
    result = data("api", "GET", "/open-apis/im/v1/messages", "--as", "bot",
                  "--params", json.dumps(params))
    messages = []
    for message in result.get("items", []):
        sender = message.get("sender") or {}
        if (message.get("msg_type") != "text" or message.get("deleted")
                or sender.get("id") != recipient["user_id"] or sender.get("sender_type") != "user"):
            continue
        content = json.loads((message.get("body") or {}).get("content", "{}"))
        if content.get("text"):
            messages.append({"message_id": message["message_id"], "text": content["text"]})
    return {"messages": messages, "has_more": bool(result.get("has_more"))}


def tasks(_args):
    result = data("task", "+get-my-tasks", "--as", "user", "--complete=false",
                  "--page-limit", "1")
    return {
        "tasks": [
            {key: record[key] for key in ("guid", "summary", "due", "due_at", "url") if key in record}
            for record in result.get("items", [])
        ],
        "has_more": bool(result.get("has_more")),
    }


def task(args):
    if not args.summary.strip():
        raise WorkflowError("任务标题不能为空。")
    if not re.fullmatch(r"om_[A-Za-z0-9]+", args.source_id) or args.item < 1:
        raise WorkflowError("请选择一个真实的 om_ 消息 ID，并使用正整数事项编号。")
    if args.due.utcoffset() is None:
        raise WorkflowError("截止时间需要时区，例如 2026-12-08T17:00:00+08:00。")
    if args.source_url:
        link = urlsplit(args.source_url)
        host = link.hostname or ""
        if link.scheme != "https" or not (host == "feishu.cn" or host.endswith(".feishu.cn")):
            raise WorkflowError("原文链接须为已复制的飞书 HTTPS 链接。")
    description = f"来源消息 ID：{args.source_id}\n事项编号：{args.item}"
    if args.source_url:
        description += f"\n原文：{args.source_url}"
    preview = {
        "summary": args.summary, "due": args.due.isoformat(),
        "description": description, "assignee": "已授权飞书账号",
    }
    if not args.apply:
        return {"preview": preview}
    recipient = owner()
    token = str(uuid.uuid5(uuid.NAMESPACE_URL, f"dot-feishu:{args.source_id}:{args.item}"))
    result = data(
        "task", "+create", "--as", "user", "--summary", args.summary, "--due",
        args.due.isoformat(), "--description", description, "--assignee", recipient["user_id"],
        "--idempotency-key", token,
    )
    guid = result["guid"]
    try:
        saved = data("task", "tasks", "get", "--as", "user", "--task-guid", guid)["task"]
    except WorkflowError as error:
        raise WorkflowError(f"创建接口已返回任务 {guid}，但回读失败：{error}") from error
    return {"guid": guid, "summary": saved.get("summary"), "due": saved.get("due"),
            "description": saved.get("description"), "url": saved.get("url")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup_parser = commands.add_parser("setup", help="创建或复用独立应用并完成用户授权")
    setup_parser.add_argument("--manual", action="store_true")
    setup_parser.add_argument(
        "--stage", choices=("all", "init", "authorize", "verify"), default="all",
    )
    setup_parser.set_defaults(run=setup)
    agenda_parser = commands.add_parser("agenda", help="读取一天的主日历")
    agenda_parser.add_argument("--date", type=date.fromisoformat)
    agenda_parser.add_argument("--timezone", default="Asia/Shanghai")
    agenda_parser.set_defaults(run=agenda)
    ping_parser = commands.add_parser("bot-ping", help="发一条测试私信并绑定收件箱")
    ping_parser.add_argument("--apply", action="store_true")
    ping_parser.set_defaults(run=bot_ping)
    commands.add_parser("inbox", help="读取本人最近 24 小时发给机器人的文字").set_defaults(run=inbox)
    commands.add_parser("tasks", help="读取本人未完成任务的第一页").set_defaults(run=tasks)
    task_parser = commands.add_parser("task", help="预览或创建一条本人负责的飞书任务")
    task_parser.add_argument("--summary", required=True)
    task_parser.add_argument("--source-id", required=True)
    task_parser.add_argument("--item", type=int, default=1)
    task_parser.add_argument("--source-url")
    task_parser.add_argument("--due", required=True, type=datetime.fromisoformat)
    task_parser.add_argument("--apply", action="store_true")
    task_parser.set_defaults(run=task)
    args = parser.parse_args()
    try:
        print(json.dumps(args.run(args), ensure_ascii=False, indent=2))
    except (WorkflowError, OSError, ValueError, ZoneInfoNotFoundError, KeyError) as error:
        print(f"执行失败：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

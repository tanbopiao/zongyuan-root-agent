#!/usr/bin/env python3
"""根仓代理 · 命令行工具

用法：
  python tools/zongyuan_root_agent.py stats   <audit.json>   造册：执行史清点
  python tools/zongyuan_root_agent.py digest  <audit.json>   摘要：审计簿 SHA-256
  python tools/zongyuan_root_agent.py replay  <audit.json>   重放：输出执行史 JSON

审计簿文件为执行记录数组，每条 {"clock","agent","task","params","result"}，按序追加。
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from zongyuan_root_agent import AgentError, RootAgent  # noqa: E402


def load_agent(path):
    with open(path, encoding="utf-8") as fh:
        audit = json.load(fh)
    if not isinstance(audit, list):
        raise AgentError("审计簿须为数组")
    agent = RootAgent("离线核验", "枢使")
    agent._audit = audit  # 只读核验：载入既有执行史，不新增执行
    return agent


def cmd_stats(args):
    print(json.dumps(load_agent(args.audit).stats(), ensure_ascii=False, indent=2))


def cmd_digest(args):
    print(load_agent(args.audit).digest())


def cmd_replay(args):
    print(json.dumps(load_agent(args.audit).replay(), ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="根仓代理 · 受权执行代理内核")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, func, help_text in (
        ("stats", cmd_stats, "造册：执行史清点"),
        ("digest", cmd_digest, "摘要：审计簿 SHA-256"),
        ("replay", cmd_replay, "重放：输出执行史 JSON"),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("audit")
        p.set_defaults(func=func)

    args = parser.parse_args()
    try:
        args.func(args)
    except AgentError as exc:
        print(f"命不合制：{exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

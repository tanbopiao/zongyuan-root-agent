"""根仓代理 —— 受权执行代理内核（zongyuan-root-agent）

道统出处：枢纽之使，持圭行命——受根仓授权、代根仓行事的执行代理。
工程映射：纯标准库的受权执行代理内核——任务在册（注册制，未注册拒执行）、
授权分级（代理持级别，越权拒执行）、执行留痕（只追加审计簿）、
重放核验（从审计簿重放执行史，逐位一致）、摘要（SHA-256，一字被改必现形）。

# 生长记录 2026-11-28：内核 v0.1 落地，五域回归全绿
# 生长记录 2026-11-29：register 重复注册即拒（越权降级破口）；
#                      execute/audit 改深快照（账目回渗伪造破口）；新增 MCP 门面
"""

import hashlib
import json

# 授权级别：数值越大权柄越重
LEVEL_ORDER = {"见习": 1, "执事": 2, "主事": 3, "枢使": 4}


class AgentError(ValueError):
    """命不合制：任务未注册、越权或参数不合，一律拒执行。"""


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _snapshot(obj):
    """深快照：dict/list 逐层复制，外部改动不回渗账目。"""
    if isinstance(obj, dict):
        return {k: _snapshot(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_snapshot(v) for v in obj]
    return obj


class RootAgent:
    """根仓代理：持圭行命——在册任务、分级授权、留痕可溯。"""

    def __init__(self, name, level):
        if level not in LEVEL_ORDER:
            raise AgentError(f"未知授权级别：{level}（在册：{'、'.join(LEVEL_ORDER)}）")
        self.name = name
        self.level = level
        self._registry = {}     # 任务名 → (最低级别, 处理函数)
        self._audit = []        # 只追加审计簿：每次执行一条
        self._clock = 0         # 逻辑钟：逐执行递增

    # ---- 授权域 ----
    def register(self, task_name, min_level, handler):
        """注册任务：处理函数须可调用，最低级别须在册。"""
        if min_level not in LEVEL_ORDER:
            raise AgentError(f"注册级别不在册：{min_level}")
        if not callable(handler):
            raise AgentError("处理函数须可调用")
        if task_name in self._registry:
            raise AgentError(f"任务已注册，重复注册即拒：{task_name}")
        self._registry[task_name] = (min_level, handler)

    def _authorized(self, task_name):
        entry = self._registry.get(task_name)
        if entry is None:
            raise AgentError(f"任务未注册：{task_name}（在册：{'、'.join(sorted(self._registry)) or '无'}）")
        min_level, _ = entry
        if LEVEL_ORDER[self.level] < LEVEL_ORDER[min_level]:
            raise AgentError(
                f"越权：任务 {task_name} 须 {min_level}（{LEVEL_ORDER[min_level]}），"
                f"代理 {self.name} 仅 {self.level}（{LEVEL_ORDER[self.level]}）")
        return entry[1]

    # ---- 执行域 ----
    def execute(self, task_name, params=None):
        """执行任务：先验授权，再运行处理函数，结果入审计簿。"""
        handler = self._authorized(task_name)
        params = {} if params is None else params
        if not isinstance(params, dict):
            raise AgentError("参数须为对象（dict）")
        result = handler(params)
        self._clock += 1
        self._audit.append({
            "clock": self._clock,
            "agent": self.name,
            "task": task_name,
            "params": _snapshot(params),
            "result": _snapshot(result),
        })
        return result

    # ---- 审计域 ----
    def audit(self):
        """审计簿只读视图：逐条拷贝，外界改不动账。"""
        return [{k: _snapshot(v) for k, v in entry.items()} for entry in self._audit]

    # ---- 重放域 ----
    def replay(self):
        """重放：从审计簿逐位重建执行史（含结果），与原史逐位一致。"""
        return [{"clock": e["clock"], "agent": e["agent"], "task": e["task"],
                 "params": e["params"], "result": e["result"]}
                for e in self._audit]

    # ---- 摘要域 ----
    def digest(self):
        """摘要：SHA-256(canonical 审计簿)。账目一字被改，必现形。"""
        return hashlib.sha256(_canonical(self._audit).encode("utf-8")).hexdigest()

    def stats(self):
        tasks = {}
        for entry in self._audit:
            tasks[entry["task"]] = tasks.get(entry["task"], 0) + 1
        return {
            "agent": self.name,
            "level": self.level,
            "registered": sorted(self._registry),
            "executions": len(self._audit),
            "clock": self._clock,
            "task_counts": tasks,
        }

    def describe(self):
        return {"name": "zongyuan-root-agent", "agent": self.name, "level": self.level}

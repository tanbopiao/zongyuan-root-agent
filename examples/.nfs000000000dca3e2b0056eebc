"""示例：注册任务、分级授权、执行留痕、重放核验——拿到手即可跑通。"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from zongyuan_root_agent import RootAgent  # noqa: E402

# 1) 注册任务：各配最低授权级别
agent = RootAgent("代行使", "执事")
agent.register("问安", "见习", lambda p: {"greeting": f"你好，{p['name']}"})
agent.register("结算", "主事", lambda p: {"total": p["amount"] * p["rate"]})

# 2) 执行：越权的命进不来，在册的命留痕
print(agent.execute("问安", {"name": "昆仑"}))
try:
    agent.execute("结算", {"amount": 100, "rate": 7})  # 执事 < 主事，越权
except Exception as exc:
    print("越权被拒：", exc)

# 3) 留痕与核验：审计簿可重放，摘要可验
print("执行史：", agent.audit())
print("重放一致：", agent.replay() == agent.audit())
print("摘要：", agent.digest())
print("造册：", agent.stats())

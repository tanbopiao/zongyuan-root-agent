"""根仓代理 · 五域回归（授权/执行/审计/重放/摘要）

回归铁律见 regression.md。全部夹具现场构筑，不依赖外部服务。
"""

import hashlib
import json
import unittest

from zongyuan_root_agent import LEVEL_ORDER, AgentError, RootAgent


def echo(params):
    return {"echo": params}


def add(params):
    return {"sum": params["a"] + params["b"]}


def make_agent(**registry):
    agent = RootAgent("试使", "执事")
    agent.register("回声", "见习", echo)
    agent.register("加法", "见习", add)
    if "密令" in registry:
        agent.register("密令", registry["密令"], lambda p: {"ok": True})
    return agent


class AuthDomain(unittest.TestCase):
    """授权域：注册制、分级授权、越权即拒。"""

    def test_register_and_levels(self):
        agent = make_agent()
        self.assertIn("回声", agent.stats()["registered"])

    def test_unknown_level_rejected(self):
        with self.assertRaises(AgentError):
            RootAgent("试使", "散人")

    def test_unregistered_task_rejected(self):
        agent = make_agent()
        with self.assertRaises(AgentError):
            agent.execute("不存在的任务")

    def test_overprivileged_task_rejected(self):
        agent = make_agent(密令="枢使")
        with self.assertRaises(AgentError):
            agent.execute("密令")  # 执事 < 枢使，越权即拒

    def test_authorized_task_passes(self):
        agent = make_agent(密令="执事")
        self.assertEqual(agent.execute("密令"), {"ok": True})

    def test_non_callable_handler_rejected(self):
        agent = RootAgent("试使", "执事")
        with self.assertRaises(AgentError):
            agent.register("坏任务", "见习", "不是函数")

    def test_bad_registry_level_rejected(self):
        agent = RootAgent("试使", "执事")
        with self.assertRaises(AgentError):
            agent.register("坏任务", "散人", echo)


class ExecDomain(unittest.TestCase):
    """执行域：在册任务执行、参数验制、逻辑钟递增。"""

    def test_execute_returns_handler_result(self):
        agent = make_agent()
        self.assertEqual(agent.execute("加法", {"a": 2, "b": 3}), {"sum": 5})

    def test_non_dict_params_rejected(self):
        agent = make_agent()
        with self.assertRaises(AgentError):
            agent.execute("回声", "不是对象")

    def test_clock_increments(self):
        agent = make_agent()
        agent.execute("回声", {"n": 1})
        agent.execute("回声", {"n": 2})
        self.assertEqual(agent.stats()["clock"], 2)

    def test_failed_execution_not_audited(self):
        agent = make_agent()
        with self.assertRaises(AgentError):
            agent.execute("未注册")
        self.assertEqual(agent.stats()["executions"], 0)  # 拒执行的命不入账


class AuditDomain(unittest.TestCase):
    """审计域：只追加、逐条留痕、外界改不动账。"""

    def test_audit_appends_in_order(self):
        agent = make_agent()
        agent.execute("回声", {"n": 1})
        agent.execute("加法", {"a": 1, "b": 2})
        audit = agent.audit()
        self.assertEqual([e["task"] for e in audit], ["回声", "加法"])
        self.assertEqual([e["clock"] for e in audit], [1, 2])

    def test_audit_copy_is_isolated(self):
        agent = make_agent()
        agent.execute("回声", {"n": 1})
        audit = agent.audit()
        audit[0]["task"] = "被偷换"
        self.assertEqual(agent.audit()[0]["task"], "回声")  # 外界改不动账

    def test_audit_records_params_and_result(self):
        agent = make_agent()
        agent.execute("加法", {"a": 2, "b": 3})
        entry = agent.audit()[0]
        self.assertEqual(entry["params"], {"a": 2, "b": 3})
        self.assertEqual(entry["result"], {"sum": 5})
        self.assertEqual(entry["agent"], "试使")


class ReplayDomain(unittest.TestCase):
    """重放域：从审计簿重放执行史，逐位一致。"""

    def test_replay_matches_audit(self):
        agent = make_agent()
        agent.execute("回声", {"n": 1})
        agent.execute("加法", {"a": 1, "b": 2})
        self.assertEqual(agent.replay(), agent.audit())  # 重放逐位一致

    def test_replay_empty(self):
        agent = make_agent()
        self.assertEqual(agent.replay(), [])


class DigestDomain(unittest.TestCase):
    """摘要域：同态同摘；账目一字被改必现形（篡改现形铁律）。"""

    def test_digest_stable(self):
        agent = make_agent()
        agent.execute("回声", {"n": 1})
        expected = hashlib.sha256(json.dumps(
            agent.audit(), sort_keys=True, ensure_ascii=False,
            separators=(",", ":")).encode("utf-8")).hexdigest()
        self.assertEqual(agent.digest(), expected)

    def test_tampered_audit_manifests_in_digest(self):
        agent = make_agent()
        agent.execute("回声", {"n": 1})
        honest = agent.digest()
        agent._audit[0]["result"] = {"echo": "假结果"}  # 账目被偷换
        self.assertNotEqual(agent.digest(), honest)  # 篡改必现形

    def test_different_history_different_digest(self):
        a1, a2 = make_agent(), make_agent()
        a1.execute("回声", {"n": 1})
        a2.execute("回声", {"n": 2})
        self.assertNotEqual(a1.digest(), a2.digest())


class TestRegistryAuditContractDomain(unittest.TestCase):
    """域六：注册制与审计账目契约（破口回归）。

    破口一：重复注册静默覆盖，构成越权降级通道；
    破口二：execute 存 params 原引用、audit() 浅拷贝，账目可被回渗伪造。
    """

    def test_duplicate_register_rejected(self):
        agent = RootAgent("甲", "枢使")
        agent.register("deploy", "枢使", lambda p: "部署完成")
        with self.assertRaises(AgentError):
            agent.register("deploy", "见习", lambda p: "降级版")

    def test_params_recorded_by_value(self):
        agent = RootAgent("丙", "见习")
        agent.register("echo", "见习", lambda p: dict(p))
        params = {"x": 1}
        agent.execute("echo", params)
        params["x"] = 999  # 调用方事后改原对象
        self.assertEqual(agent.audit()[0]["params"], {"x": 1})

    def test_audit_snapshot_is_deep(self):
        agent = RootAgent("丁", "见习")
        agent.register("echo", "见习", lambda p: p)
        agent.execute("echo", {"k": "v"})
        digest_before = agent.digest()
        snapshot = agent.audit()
        snapshot[0]["params"]["k"] = "篡改"
        self.assertEqual(agent.audit()[0]["params"], {"k": "v"})
        self.assertEqual(agent.digest(), digest_before)


if __name__ == "__main__":
    unittest.main()

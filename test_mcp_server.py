"""枢纽根代理 · MCP 门面回归（注册/执行/授权/留痕/重放经门面走通）

门面工具经 @mcp.tool() 装饰仍可直接调用（FastMCP 返回原函数）。
mcp SDK 缺失时整组跳过，内核测试保持 mcp 无关。
"""

import unittest

try:
    import mcp  # noqa: F401
    HAS_MCP = True
except ImportError:
    HAS_MCP = False


@unittest.skipUnless(HAS_MCP, "mcp SDK 不可用，跳过门面回归")
class McpFacadeDomain(unittest.TestCase):
    """门面域：经 MCP 工具面走通注册、执行、授权、留痕、重放全链。"""

    def setUp(self):
        import mcp_server.server as srv
        srv._agent = srv.RootAgent("mcp-root-agent", "枢使")
        self.srv = srv

    def test_register_and_execute(self):
        self.srv.register_task(task_name="echo", min_level="见习", builtin="echo")
        result = self.srv.execute(task_name="echo", params={"k": "v"})
        self.assertEqual(result, {"k": "v"})
        s = self.srv.stats()
        self.assertEqual(s["executions"], 1)

    def test_unknown_builtin_rejected(self):
        with self.assertRaises(self.srv.AgentError):
            self.srv.register_task(task_name="x", min_level="见习", builtin="nope")

    def test_duplicate_register_rejected(self):
        self.srv.register_task(task_name="echo", min_level="见习", builtin="echo")
        with self.assertRaises(self.srv.AgentError):
            self.srv.register_task(task_name="echo", min_level="见习", builtin="canonical")

    def test_unregistered_and_overreach_rejected(self):
        with self.assertRaises(self.srv.AgentError):
            self.srv.execute(task_name="ghost", params={})
        self.srv.register_task(task_name="heavy", min_level="枢使", builtin="length")
        import mcp_server.server as srv
        srv._agent = srv.RootAgent("见习代理", "见习")
        with self.assertRaises(self.srv.AgentError):
            srv.execute(task_name="heavy", params={"a": 1})

    def test_audit_replay_digest(self):
        self.srv.register_task(task_name="echo", min_level="见习", builtin="echo")
        self.srv.execute(task_name="echo", params={"a": 1})
        self.srv.execute(task_name="echo", params={"b": 2})
        book = self.srv.audit()
        self.assertEqual([e["clock"] for e in book], [1, 2])
        self.assertEqual(self.srv.replay(), book)
        self.assertEqual(len(self.srv.digest()), 64)
        # 深快照：外改副本不回渗
        book[0]["params"]["a"] = 999
        self.assertEqual(self.srv.audit()[0]["params"], {"a": 1})

    def test_builtins_and_describe(self):
        self.assertEqual(self.srv.builtins(), ["canonical", "echo", "length"])
        d = self.srv.describe()
        self.assertEqual(d["name"], "zongyuan-root-agent")


if __name__ == "__main__":
    unittest.main()

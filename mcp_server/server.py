"""枢纽根代理 MCP 服务器（stdio）：受权执行代理内核的 MCP 工具面。

工具面八件：
  register_task  注册任务：从内建处理函数表选 handler，重复注册即拒
  execute        执行任务：先验授权（未注册/越权即拒），结果入审计簿
  audit          审计簿：只读深快照（外部改动不回渗）
  replay         重放：从审计簿逐位重建执行史
  digest         摘要：SHA-256(canonical 审计簿)，账目被改必现形
  stats          造册清点：代理、级别、在册任务与执行计数
  builtins       内建处理函数清单（注册时按名选用）
  describe       自述：代理名与授权级别

状态：进程内持有代理正本（单服务器持有，勿并行手改）；
审计簿随进程累积，进程退出即散——内核无持久化契约，门面如实继承。
依赖：mcp>=1.0（仅本门面需要，内核保持纯标准库）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP

from zongyuan_root_agent import AgentError, RootAgent, _canonical

mcp = FastMCP("zongyuan-root-agent")


def _builtin_echo(params):
    """原样返回参数。"""
    return params


def _builtin_canonical(params):
    """参数的确定性 JSON 串（sort_keys、无空白）。"""
    return _canonical(params)


def _builtin_length(params):
    """参数键数。"""
    return len(params)


BUILTIN_HANDLERS = {
    "echo": _builtin_echo,
    "canonical": _builtin_canonical,
    "length": _builtin_length,
}

_agent = RootAgent("mcp-root-agent", "枢使")


@mcp.tool()
def register_task(task_name: str, min_level: str, builtin: str) -> str:
    """注册任务：builtin 从 builtins() 清单中选；重复注册即拒。"""
    if builtin not in BUILTIN_HANDLERS:
        raise AgentError(f"内建处理函数不在册：{builtin}")
    return _agent.register(task_name, min_level, BUILTIN_HANDLERS[builtin])


@mcp.tool()
def execute(task_name: str, params: dict = None):
    """执行任务：授权通过即运行并留痕；未注册或越权即拒。"""
    return _agent.execute(task_name, params)


@mcp.tool()
def audit() -> list:
    """审计簿：只读深快照，逐条含 clock/agent/task/params/result。"""
    return _agent.audit()


@mcp.tool()
def replay() -> list:
    """重放：从审计簿逐位重建执行史，与原史逐位一致。"""
    return _agent.replay()


@mcp.tool()
def digest() -> str:
    """摘要：SHA-256(canonical 审计簿)；账目一字被改必现形。"""
    return _agent.digest()


@mcp.tool()
def stats() -> dict:
    """造册清点：代理、级别、在册任务、执行数与分任务计数。"""
    return _agent.stats()


@mcp.tool()
def builtins() -> list:
    """内建处理函数清单：echo / canonical / length。"""
    return sorted(BUILTIN_HANDLERS)


@mcp.tool()
def describe() -> dict:
    """自述：内核名、代理名与授权级别。"""
    return _agent.describe()


def main():
    mcp.run()


if __name__ == "__main__":
    main()

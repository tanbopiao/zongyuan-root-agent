# 回归铁律 · zongyuan-root-agent

五域契约，任何改动不得破例：

| 域 | 铁律 | 用例 |
|----|------|------|
| 授权域 | 任务注册制，未注册拒执行；代理持授权级别，低于任务门槛即拒（越权即拒）；级别与处理函数不合制即拒注册 | test_unregistered_task_rejected / test_overprivileged_task_rejected / test_non_callable_handler_rejected |
| 执行域 | 在册任务按授权执行；参数须为对象；逻辑钟逐执行递增；拒执行的命不入账 | test_execute_returns_handler_result / test_clock_increments / test_failed_execution_not_audited |
| 审计域 | 只追加，逐条记录任务/参数/结果/逻辑钟；外界拿到的拷贝改不动账 | test_audit_appends_in_order / test_audit_copy_is_isolated |
| 重放域 | 从审计簿重放执行史，与原史逐位一致 | test_replay_matches_audit |
| 摘要域 | 同态同摘；账目一字被改，摘要必不一致（篡改现形铁律） | test_digest_stable / test_tampered_audit_manifests_in_digest |

运行：

```bash
python3 -m unittest discover -s . -p "test_*.py"
```

## 注册制与审计账目契约（2026-11-29 增补）
- 同名任务重复注册即拒，不静默覆盖（堵越权降级通道）。
- execute 入账与 audit() 输出均为深快照：params/result 逐层复制，外部改动不回渗账目。

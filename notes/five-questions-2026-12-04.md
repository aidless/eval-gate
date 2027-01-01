# 五问：eval-gate（2026-12-04）

题面：`.agent-memory/prompts/five-questions.md`。本轮改动：`wilson_interval` 入参越界显式报错（`5c36186`）+ ruff 自动修复（`5c3bc8b` 之前一轮）。
底物：`git log -1 --oneline` → `5c36186 fix(stats): wilson 的 passes 越界显式报错`；`git status --porcelain` → 空。

## verifier（本轮实跑）

- `python3 -m pytest -q` → `145 passed in 9.78s`（原 144，新增 1 条两断言）。
- `python3 -m eval_gate.cli demo` → 三场景全过，端到端 `3.97s / 25,760kB`。
- `python3 -m eval_gate.cli quickstart` → `0.51s`。
- `git ls-files "*.py" | xargs wc -l` → `4,578` 行；`ruff check .` → `Found 15 errors`（自动修复前 30）。
- CI：`ls .github/workflows` → `ci.yml codeql.yml packaging.yml pr-checks.yml publish.yml sast.yml`（6 个）。

## 第 1 条：性能 100 倍

**不采纳（未测出瓶颈）。** 基线：`demo` 三场景 `3.97s`，`quickstart` `0.51s`，144 条测试 `10s`。`demo` 的大头是场景内的 bootstrap 重采样（`eval_gate/stats.py` 的 `paired_bootstrap_delta`），这是**统计判定本身**，优化它等于换判据——不是提速。

若真要提速：把 bootstrap 的迭代数做成配置并与判据一起落盘。**收益未测量**（未做 profile），写在这里不冒充。100 倍在这个量级上没有意义：一次门禁 4 秒，人类等待容忍度远高于此。

## 第 2 条：删掉一半代码

**不采纳。** 4,578 行里：`eval_gate/` 是判决与统计本体，`tests/` 是 144 条断言，`scripts/` 是 100k 压测与 fixture 生成。删一半只能删断言/删统计检验，题面第 2 条禁止。可删候选：`scripts/noise_demo.py` 等演示脚本（一次性的 demo 辅助）——但它们是 README 里“怎么复现”的入口，删了会断复现链，**不采纳**。

## 第 3 条：边界与漏洞

| 类 | 复现 | 结论 |
|---|---|---|
| `wilson_interval(11, 10)` | 修前 `ValueError: math domain error`（p=1.1 → `p*(1-p)<0`，报错点离现场远）；修后 `ValueError: wilson_interval: passes=11 超出 [0, n=10]` | **真问题，已修**（`5c36186`） |
| `wilson_interval(-1, 10)` | 同上，修后显式越界 | 已修 |
| `wilson_interval(0, 0)` | `(0.0, 1.0)` | 有意保守（fail-closed），有测试钉住 |
| `alpha_to_z(0)` | `ValueError: p 必须在 (0,1) 内` | 已校验 |
| `overlap_rate([], [...])` | `0.0` | 候选为空返回 0，语义明确 |
| 并发 | 门禁是单进程批处理，无并发面 | 已查，无命中 |
| 资源上限 | 100k fixture 的压测脚本存在（`scripts/bench_100k.py`），本轮**未跑** | 未测量，不冒充 |

## 第 4 条：无限时间重审

**核心不动。** 最贵的决定：**判决由统计区间与“最贵可判方案”共同决定，而不是单一 pass_rate 阈值**。代价是每条判决要带证据与归因（run/verdict/attribution 三件套），收益是“阈值漂移”这类失效模式在结构上被挡住。

若重做：会把 `verdict_basis` 与 `attribution.md` 的字段做成 JSON Schema，让下游（比如 portfolio 的验收题）能机读。迁移成本：一次 schema + 三个消费方改读；回滚点：保留现有 markdown 渲染。→ 待办。

## 第 5 条：打磨

1. `ruff` 剩 15 条：多为 `SIM102/FLY002/RUF059` 一类可读性项，**裁决：保留**（会自动修复的已修），逐条加 `noqa` 理由属低优先。→ 待办。
2. ~~`demo` 的 bootstrap 参数不可复算~~ —— **撤销（同日复核）**：`run.json` 的
   `inputs.config` 本就带 `seed`/`bootstrap_iters`，`verify` 读它重算
   （`eval_gate/runner.py:285-288`，缺字段会报 `run.json 缺少 inputs.config`）；
   `delta_stats` 里也有 `iterations`/`seed`。真正缺的只是一条正向契约测试：
   新增 `tests/test_cli.py::ReproducibilityTests::test_run_records_bootstrap_parameters`
   （跑时传 `--seed 123 --iterations 400`，断言落盘的正是这两个值；删掉 `"config": cfg`
   即红）。这条待办关闭。
3. CI 6 个 workflow 齐备，已闭合。

## 待办 / 未做

- [ ] `demo`/`run` 输出 bootstrap 的 `n_iter` 与 `seed`（可复算性）。
- [ ] 15 条 ruff 余项批量裁决。
- 未测量：`scripts/bench_100k.py` 的性能数字（本轮未跑，不引用）。

## 一句话

**最值得先做的是把 bootstrap 的随机参数写进证据文件**——现在判决可复现，但“怎么算出来的”少一个关键字段。

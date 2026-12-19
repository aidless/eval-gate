# Judge-version boundary：eval-gate 能挡住什么、挡不住什么

> 只读分析（2026-12-19，D2 方向，1 页）。依据：arXiv:2609.34198v2
> *Frozen Judges, Moving Agents: Version-Dependent LLM-Judge Error and the Limits of
> Judge-Assisted Agent Evaluation*（Jiapeng Li，2026-09-29）。
> 本文不改判定语义；本地断言见 `tests/test_judge_version_boundary.py`。

## 今天已经挡住的

- `G10-scorer`：候选/基线声明的 `scorer_version` 不一致 → `G2-regression` 记
  `not_comparable`，verdict 记 `REVIEW`，flag `scorer_changed`（场景 `p10_judge_calibration`、
  `FM-20` 测试）。README 也写明：eval-gate 不是 judge calibrator，只读"你已经信的分数"。

## 论文给出的三个风险点（G10 覆盖不到）

1. **固定判官 + 移动的 agent：同一版本判官也有版本相关误差。**
   论文：32/60 个 judge-by-pair 单位存在可检出的 differential comparison component；
   8/60 仅凭 judge 的区间宣称"升级"，而执行口径的区间无法确立（尽管 rank 相关 0.71–0.79）；
   假接受率随 agent 能力上升（条件于任务与执行结果）。
   → 我们只比较**双方声明的 scorer_version 字符串**：同一判官评两个不同版本 agent 时，
   G10 一律 `pass`。这是结构性盲区，不是 bug。
2. **旧版本校准不能搬运。** 论文：把旧版本校准搬到新 agent / 新输出上，SWE-bench 上
   比较误差从 3.8 升到 19.5 个百分点；24.6% 的 ratio-bootstrap 抽样未定义。
   → 阈值/tolerance/校准曲线不能跨判官版本继承；换版本必须重校准。
3. **小样本成对审计救不了。** 论文：80 道标注任务上，调优后的成对审计只把置信区间
   缩窄约 5%。
   → 默认 `min_n=400` 的量级是对的；80 题的审计不能把 REVIEW/INCONCLUSIVE 变成 PASS。

## 若要改判定语义（本次不做）：一个候选设计

给预测行加可选 `judge_mode: "execution" | "mixed" | "judge_only"`。仅当双方均为
`judge_only` 且 verdict 本会 PASS 时降级为 REVIEW（并记 flag），迫使发布者贴执行口径证据。
代价：schema/兼容性变更 + 误伤"确实只有 judge 分"的团队；需要单独设计评审。

## 本地可跑断言

```bash
cd eval-gate
python3 -m unittest tests.test_judge_version_boundary -v
```

- `test_declared_scorer_mismatch_is_review`：声明版本不同 → `REVIEW` + `scorer_changed`；
- `test_same_declared_scorer_passes_g10_despite_fixed_judge_error`：声明版本相同 → G10 `pass`、
  无 `scorer_changed`（把 §风险点 1 的盲区钉成可复算断言）。

# 静态学习数据格式合同

本合同覆盖当前 V3 提案、配套日课和既有学习事件。下列约束供审核，未启用 V3。样本数量仅供核对，不作为上限。

## 统一约定

- UTF-8。JSON 文件各含一个对象。JSONL 每行一个完整对象，无空行。拒绝重复键、未知字段、隐式类型转换和非有限数。
- 下文对象列出的字段全部必填，字段名后 `?` 表示可省略。仅显式标明的字段可为 null。带引号的值是固定字面量。映射只有键名动态，值必须符合对应类型。
- `S` 为非空字符串，`B` 为布尔值，`I` 为非负整数，`P` 为正整数，`N` 为非负数，`D` 为有效日期 YYYY-MM-DD，`H` 为 64 位小写十六进制摘要，`URL` 为绝对 HTTPS 地址。`T[]` 是同类型数组，可为空，`T[+]` 至少一项。`Range` 是恰含两个 N 的闭区间，最小值不得超过最大值。
- `Path` 为非空相对路径，禁止绝对路径、上跳和越界解析。旧前缀 `docs/learning-plan-v3/`、`accelerator/` 分别映射至 `data/curriculum/learning-plan-v3/`、`data/curriculum/accelerator/`；`evidence/`、`evidence-v3/` 相对 `data/user_records/`。外部学习仓库路径和历史报告路径仅作元数据。解析时映射，禁止重写历史事件。
- 不支持的版本或违规数据应报出文件、字段路径及原因，事件另报行号。禁止猜测字段、跳过坏行或静默升级。

## 1. 课程提案

`data/curriculum/accelerator/proposals/curriculum-v3.0.json`

以下为字段签名，逗号分隔字段，同一类型名在全文含义一致。

```text
Proposal {
  schema: "sea-module-curriculum-proposal/v1", version: S,
  status: "PROPOSED_NOT_ACTIVE", design_confirmed_at: D,
  implementation_status: S, active_runtime_version: S, old_baseline_sha256: H,
  source_sheet: Sheet, budget: Budget, phases: S[+],
  modules: Module[+], activities: Activity[], required_english_blogs: I,
  capstone: {status: S, hours: N|null},
  external_open_source: {status: S, external_publication_authorized: false},
  career_features: {status: S, precondition: S},
  activation: {authorized: false, new_state_ids_active: false,
               auto_pass_old_d1: false, requires: S[+]},
  planning_validation: {reference_date: D, runtime_labs_executed: B,
                        structural_report: Path, module_specs_are_detailed: B},
  teaching_revision: S
}
Sheet {url: URL, sheet: S, range: S, inspected_at: D, sheet_modified: B,
       snapshot_path: Path, snapshot_sha256: H}
Budget {
  planned_primary_hours: N, planned_support_hours: N, max_buffer_hours: N,
  planned_days: P, primary_hours_per_day: N, support_hours_per_day: N,
  buffer_days: I, rest_days: I, legacy_absolute_ceiling_hours: N,
  source_week_labels_are_deadlines: B
}
Unit {id: S, title: S, phase: S, depends_on: S[], google_source_rows: P[]}
Module = Unit + {
  estimated_hours: {primary: Range, engineering_support: Range, total: Range},
  proposed_outcome: S, proposed_interface_contract: S, acceptance_targets: S[],
  blockers: S[], reading_catalog: Path, evidence_namespace: Path,
  blog: {language: S, title: S, relative_to_learning_repo: Path},
  execution: {status: S, acceptance_command: S|null, command_rule: S, tests_required: B},
  planning_status: S, reference_status: S, old_v2_equivalence: B,
  technology_identity?: S
}
Activity = Unit + {estimated_total_hours: Range, output: S}
```

`+` 表示同一对象合并字段。阶段名唯一，phase 必须属于 phases。模块和活动共享唯一 ID 空间。依赖必须存在，不得重复、自引用或形成环。当前提案版本为 `3.0-draft.2`，运行版本为 `2.0`。提案不得覆盖运行状态。

## 2. 日课

`data/curriculum/learning-plan-v3/daily-work.json`

```text
DailyWork {
  schema: "sea-v3-daily-work/v1", status: "PROPOSED_NOT_ACTIVE", revision: S,
  units: Map<Unit.id, Lesson[+]>, sources: Map<SourceID, Source>,
  integration_contracts: {
    G09: {rows_max: P, width_max: P, dtype: "float32", eps: N[+]},
    G10: {model: S, hidden_size: P, rms_norm_eps: N, rows_max: P,
          dtype: "float32", source_id: SourceID}
  }
}
Source {title: S, url: URL, version: S, access_date: D, boundary: S}
Lesson {reading_assignment: S, task: S, verification: S, references: [],
        mentor: Mentor, sections?: Section[+]}
Mentor {
  schema: "sea-mentor-lesson/v1", status: "TEACHING_GUIDE_AUTHORED_NOT_EXECUTION_READY",
  source_rows: P[], purpose: S, prerequisites: S, contract: S,
  topics: Topic[+], readings: Reading[], steps: S[+], lab: Lab,
  checks: Check[+], debug_hint: S, teach_back: S[+], execution_boundary: S,
  evidence_guidance: {reading: S, practice: S, verification: S, review: S}
}
Topic {id: S, title: S, explanation: S, learning_check: S,
       reading_scope: S, source_ids: SourceID[]}
Reading {source_id: SourceID, scope: S, instruction: S}
Lab {workspace: S, files: S[], commands: S[], instructions: S, result_boundary: S}
Check {input: S, expected: S, knowledge: S}
Section {title: S, blocks: Block[+]}
Block = {type: "paragraph"|"commands", text: S}
      | {type: "list", items: S[+]}
      | {type: "reference", label: S, url: URL}
      | {type: "table", headers: S[+], rows: S[+][+]}
```

- revision 必须等于提案 teaching_revision。units 键集合必须等于模块与活动 ID 的并集。数组顺序即单元内课次顺序。当前有 34 个模块、8 个活动、163 条日课和 120 个来源。
- SourceID 匹配 `^SRC-[0-9a-f]{12}$`。所有 source_id 和 source_ids 元素须在 sources 中存在。现有 references 均为空数组，本版保留为空，具体来源通过 mentor 引用。仅两条日课带 sections。表格每行列数须与表头相同。
- commands 仅供展示，expected 是预期结果，均不能作为已执行或已通过的证据。

## 3. 学习事件

`data/user_records/state/events.jsonl` 是只追加的事实源。以下覆盖当前日志已出现的工作流，新增状态或角色需先扩展合同。

```text
Event {
  seq: P, previous: H|null, at: S, task_id: S, from: State, to: State,
  actor: "learner", note: S, hours: N, hash: H, workflow_version?: 2,
  submission?: Path, submission_hash?: H, review?: Path, review_hash?: H,
  withdrawal?: B, learner_authorized?: B
}
State = "NOT_STARTED" | "IN_PROGRESS" | "READY_FOR_REVIEW"
      | "REWORK_REQUIRED" | "PASSED"
```

at 必须为带时区的 RFC 3339 时间戳。task_id 为现有任务标识，匹配 `^ENG-W[0-9]{2}-D[0-9]{2}$`。hours 为本次记录的小时数，允许 0。旧首条启动事件缺少 workflow_version，按原样读取，新事件必须写 2。不得把 V3 单元 ID 直接当作旧任务 ID。

| from | to | 除公共字段外的必填字段 |
| --- | --- | --- |
| NOT_STARTED 或 REWORK_REQUIRED | IN_PROGRESS | 无 |
| IN_PROGRESS | READY_FOR_REVIEW | submission、submission_hash |
| READY_FOR_REVIEW | REWORK_REQUIRED | submission、submission_hash、review、review_hash、withdrawal=false |
| READY_FOR_REVIEW | PASSED | submission、submission_hash、review、review_hash、learner_authorized=true |

表中未列的条件字段不得出现。提交和评审路径分别指向同一任务下的 `evidence/<task_id>/submissions/<id>/manifest.json` 和 `evidence/<task_id>/reviews/<id>/review.json`。评审事件必须沿用对应送审事件的提交路径及摘要。

### 重放与完整性

1. 按文件行序全局编号，seq 从 1 连续递增。首条 previous 为 null，后续必须等于上一条的 hash，跨任务也不断链。
2. 仅移除当前事件的 hash 字段，保留 previous 及实际存在的字段。按 Python `json.dumps(event_without_hash, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)` 序列化，取 UTF-8 字节，不附换行，计算 SHA-256 小写十六进制。不得先补默认字段或改路径。
3. 按 task_id 独立维护状态，初始为 NOT_STARTED。每条 from 必须与该任务上次状态一致，按表验证后应用 to。全部成功才可原子替换同目录的 current.json。任何失败都保留原日志与原快照。

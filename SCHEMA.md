# Static learning data contract

This contract covers the current V3 proposal, its daily lessons and existing learning events. The constraints are under review. V3 remains inactive. Sample counts are for verification only and impose no limits.

## Common conventions

- Use UTF-8. Each JSON file contains one object. JSONL has one complete object per line without blank lines. Reject duplicate keys, unknown fields, implicit type conversions and nonfinite numbers.
- Every listed field is required unless its name ends in `?`. Only explicitly nullable fields accept null. Quoted values are fixed literals. Only map keys are dynamic. Values must match the declared type.
- `S` denotes a nonempty string, `B` a boolean, `I` a nonnegative integer, `P` a positive integer, `N` a nonnegative number, `D` a valid YYYY-MM-DD date, `H` a 64-character lowercase hexadecimal digest and `URL` an absolute HTTPS URL. `T[]` is a homogeneous array that may be empty. `T[+]` requires at least one item. A `Range` is a closed interval of exactly two N values with minimum no greater than maximum.
- `Path` is a nonempty relative path. Reject absolute paths, parent traversal and resolution outside the allowed root. Map legacy prefixes `docs/learning-plan-v3/` and `accelerator/` to `data/curriculum/learning-plan-v3/` and `data/curriculum/accelerator/` respectively. Resolve `evidence/` and `evidence-v3/` relative to `data/user_records/`. External learning repository paths and historical report paths are metadata only. Apply mappings during resolution. Never rewrite historical events.
- For unsupported versions or invalid data, report the file, field path and reason. Include line numbers for events. Never guess fields, skip malformed lines or silently upgrade data.

## 1. Curriculum proposal

`data/curriculum/accelerator/proposals/curriculum-v3.0.json`

Field signatures use commas between fields. Type names have consistent meanings throughout.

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

`+` combines fields in one object. Phase names must be unique and phase must belong to phases. Modules and activities share a unique ID namespace. Dependencies must exist without duplicates, self-references or cycles. The proposal version is `3.0-draft.2`. The runtime version is `2.0`. The proposal must never overwrite runtime state.

## 2. Daily lessons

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

- revision must equal the proposal’s teaching_revision. The units keys must equal the union of module and activity IDs. Array order determines lesson order within a unit. The current sample contains 34 modules, 8 activities, 163 daily lessons and 120 sources.
- SourceID must match `^SRC-[0-9a-f]{12}$`. Each source_id and every entry in source_ids must exist in sources. Keep references empty in this version, as in all current records. Cite specific sources through mentor. Only two lessons include sections. Each table row must have as many columns as the header.
- commands are for display only. expected describes anticipated results. Neither provides evidence of execution or success.

### V2 course quality notice (F-006)

A detailed V2 ticket may include `senior_quality` with one of `MET`, `PARTIAL`, `NOT_MET`, `NOT_ASSESSED` or `NOT_APPLICABLE`. Omission preserves existing ticket behavior. Reject unknown values as malformed ticket data. This field describes the course only. It never supplies a learner grade, authorizes a draft or changes event history.

For otherwise ready lessons, `PARTIAL` and `NOT_MET` produce an `advisory` in the readiness and state responses. Keep `readiness` at `READY` and `reason` null. A blocking reason takes precedence over the notice. Pending submissions remain reviewable without rechecking the ticket.

## 3. Learning events

`data/user_records/state/events.jsonl` is the append-only source of truth. The following covers workflows already in the log. Extend the contract before introducing states or roles.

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

at must be an RFC 3339 timestamp with a time zone. task_id identifies an existing task and matches `^ENG-W[0-9]{2}-D[0-9]{2}$`. hours records the hours for this event and may be zero. Read the first legacy start event without adding its missing workflow_version. New events must specify 2. Never use V3 unit IDs directly as legacy task IDs.

| from | to | Required fields beyond common fields |
| --- | --- | --- |
| NOT_STARTED or REWORK_REQUIRED | IN_PROGRESS | None |
| IN_PROGRESS | READY_FOR_REVIEW | submission, submission_hash |
| READY_FOR_REVIEW | REWORK_REQUIRED | submission, submission_hash, review, review_hash, withdrawal=false |
| READY_FOR_REVIEW | PASSED | submission, submission_hash, review, review_hash, learner_authorized=true |

Omit all conditional fields absent from the applicable row. For the same task, submission and review paths point respectively to `evidence/<task_id>/submissions/<id>/manifest.json` and `evidence/<task_id>/reviews/<id>/review.json`. Review events must reuse the submission path and digest from the corresponding submission event.

### Replay and integrity

1. Number events globally in file order. Start seq at 1 and increment without gaps. The first previous is null. Each subsequent previous equals the preceding hash, even across tasks.
2. Remove only the current event’s hash. Preserve previous and all other fields actually present. Serialize with Python `json.dumps(event_without_hash, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)`. Compute the lowercase hexadecimal SHA-256 of the UTF-8 bytes without a trailing newline. Never insert defaults or change paths before hashing.
3. Maintain state independently per task_id starting at NOT_STARTED. Each from must match that task’s last state. Validate against the table before applying to. Atomically replace current.json in the same directory only after full success. On any failure preserve the original log and snapshot.

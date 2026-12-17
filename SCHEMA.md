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

### V2 registry IDs (F-018)

Each row of `curriculum/v2/task-registry.json` must be an object with a unique `id` matching `ENG-W[0-9]{2}-D[0-9]{2}`. Validate the whole array before lookup or replay. Errors identify the file, one-based row and field. Duplicates also identify the first row.

### V2 course quality notice (F-006)

A detailed V2 ticket may include `senior_quality` with one of `MET`, `PARTIAL`, `NOT_MET`, `NOT_ASSESSED` or `NOT_APPLICABLE`. Omission preserves existing ticket behavior. Reject unknown values as malformed ticket data. This field describes the course only. It never supplies a learner grade, authorizes a draft or changes event history.

For otherwise ready lessons, `PARTIAL` and `NOT_MET` produce an `advisory` in the readiness and state responses. Keep `readiness` at `READY` and `reason` null. A blocking reason takes precedence over the notice. Pending submissions remain reviewable without rechecking the ticket.

### V2 draft workspace recovery (F-019)

After a successful detailed preparation, `workspace/.scopes/<task_id>.json` stores `{task_id: Task, head: H, files: Path[+]}`. This local metadata contains only the task, current event hash and prepared paths. Keep it outside the deliverables and evidence. It assumes the same trusted local storage as the course registry.

State sets `draft_workspace` only for an active in-progress draft. Load and save require a matching scope and existing regular files. Drafts cannot expand this list, create files or authorize submission. Missing or stale scope requires preparation with the detailed ticket restored. No historical records are migrated.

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

### Isolated test evidence (F-030)

The isolated launcher assigns a random 64-character lowercase hexadecimal session ID. Its manifests and saved reviews include `test_session: H`. The server supplies this field. A test session requires the same ID on linked evidence, including during replay. Regular learning records omit this field and reject marked evidence. Event and snapshot formats remain unchanged. This marker prevents accidental reuse of intact test artifacts. It does not authenticate files against intentional local rewriting.

For each new transition the engine verifies the submission task and identifier. A pass also requires a review of that submission and digest, a passing verdict, successful acceptance checks, no high-risk defects and explicit boolean learner authorization. A feature decision has no role in these transitions.

### Replay and integrity

1. Number events globally in file order. Start seq at 1 and increment without gaps. The first previous is null. Each subsequent previous equals the preceding hash, even across tasks.
2. Remove only the current event’s hash. Preserve previous and all other fields actually present. Serialize with Python `json.dumps(event_without_hash, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)`. Compute the lowercase hexadecimal SHA-256 of the UTF-8 bytes without a trailing newline. Never insert defaults or change paths before hashing.
3. Maintain state independently per task_id starting at NOT_STARTED. Each from must match that task’s last state. Validate against the table before applying to. Atomically replace current.json in the same directory only after full success. On any failure preserve the original log and snapshot.

## 4. Proposed learning data contract

[Design 2.1](DATA_ARCHITECTURE.md) specifies an inactive successor. Sections 1–3 remain the only applicable contracts for their current formats. Do not append these fields to existing records. Introduce readers and replay fixtures before enabling a new writer. Reject unknown versions without modifying stored data.

### Identity and evidence

Use the common types above. ID is a stable, case-sensitive ASCII identifier matching `[A-Za-z0-9_-]+` in full. Generated record IDs are unique per kind. Objective, artifact and criterion IDs are unique within a lesson version. A Ref contains a record ID and the SHA-256 of its exact stored bytes. The field determines the expected record kind. All timestamps use RFC 3339 with a zone. Each new top-level document below has a schema discriminator. Referenced raw assets use immutable inventory entries binding kind, ID, relative path and digest. The following is the target logical contract.

```text
Ref {id: ID, sha256: H}
Objective {id: ID, description: S}
WorkSource {kind: "daily"|"project", project_id?: ID, path: Path, format: S}
Artifact {id: ID, purpose: S, source: WorkSource, template?: Path, template_hash?: H}
Group {id: ID, required: B, rule: "one_of"|"all_of", artifacts: ID[+]}
Criterion {id: ID, objectives: ID[+], groups: ID[+], requirement: S,
           required: B, method: "rule"|"run"|"review"|"hybrid"}
LessonContract {schema: "lesson-contract/1", id: ID, course: ID, lesson: ID,
                version: S, objectives: Objective[+], artifacts: Artifact[+],
                groups: Group[+], criteria: Criterion[+], resources: Ref[],
                verification_profile: Ref|null, rubric: Ref}
Instance {schema: "instance/1", id: ID, task_id: ID, contract: Ref,
          work_root: Path, started_at: S, retake_of: ID|null}
FileEntry {artifact: ID, path: Path, sha256: H, bytes: I}
Run {schema: "run/1", id: ID, instance: Ref, inputs: FileEntry[+],
     input_digest: H, profile: Ref, environment: Ref, output: Ref,
     started_at: S, finished_at: S, exit_code: I|null, outcome: "pass"|"fail"|"interrupted"}
Submission {schema: "submission/2", id: ID, operation_id: ID, instance: Ref,
            contract: Ref, attempt: P, previous_submission: Ref|null,
            created_at: S, files: FileEntry[+], run: Ref|null, comment?: S}
```

- Enforce unique course, lesson and version tuples. The instance root is relative to data and confined to labs. Resolve daily source paths beneath that root and project paths beneath the registered active project only. Require project_id exactly for project sources. Require template and template_hash together, relative to approved curriculum. Enforce the [access rules](DATA_ARCHITECTURE.md#sources-and-ownership).
- Require every reference to resolve unambiguously. One artifact may satisfy several groups. A required one_of needs at least one supported alternative. An all_of needs every member. A required criterion makes its referenced groups mandatory. A selected optional group must be complete. Validate file type and content separately. Route unsupported inspection of a permitted format to manual review.
- Store each snapshot file once under its package root. Paths in FileEntry are package-relative and unique per package. Bind the artifact ID to its approved source, including declared support files. Preserve the lesson and rubric bytes. No absolute working paths or arbitrary commands in the review request.
- Compute input_digest over a canonical JSON object containing instance, profile, environment and inputs sorted by artifact ID then path, using the UTF-8 serialization in section 3. Bind runtime dependencies and runner configuration in the profile. Require the same input entries in the submission. Require a profile for any criterion that needs a run. A required run must be engine-issued, successful, have exit code zero and match the captured input digest. A null exit code indicates interruption. If no profile is required the run may be null.
- Hash the stored submission manifest separately. Include every submitted file digest, including reflections. Recheck referenced bytes transitively. Attempts start at 1 and increase by one within an instance. Require the immediate prior submission after attempt 1. An operation ID identifies one request and one resulting submission.

### Review and assessment

```text
Citation {artifact?: ID, run?: Ref, location: S}
Finding {criterion: ID, outcome: "pass"|"rework"|"insufficient",
         citations: Citation[], reason: S}
Review {schema: "review/2", id: ID, submission: Ref, rubric: Ref,
        channel: "local"|"online"|"manual", role: "reviewer",
        context: "restricted"|"unverified", model: S|null, instructions: Ref,
        findings: Finding[+], blocking_defects: S[], advice: S[], at: S}
Assessment {schema: "assessment/1", id: ID, skill: ID, rubric: Ref,
            response: Ref, defense: Ref|null, transfer: Ref|null,
            assistance: "independent"|"assisted"|"generated"|"mixed"|"unknown",
            provenance: S, context: "restricted"|"unverified", result: S,
            at: S, reassess_at: S|null, supersedes: Ref|null}
```

State Engine sets channel and context from the verified session. Ignore claims of authority in reviewer output. Store feedback separately from the accepted review reference. Each citation selects exactly one artifact or run in the submission. Check location against the captured bytes or run. Require exactly one finding for every required criterion, reject unknown IDs and duplicates, and require citations for passing findings. Missing evidence needs an explicit reason. Derive pass eligibility only from verified required checks, eligible review context, no blocking defects and the same pending references. Advice cannot veto. A manual import alone proves no provenance. Unverified context permits feedback only. Never serialize a reusable authorization capability in learner records.

Assessment results must belong to the pinned rubric. Supersession may reference only a prior record for the same skill. Reject cycles. Derive levels and reassessment flags by the [independence rules](DATA_ARCHITECTURE.md#review-and-independent-skill). Keep delivery findings separate from independent evidence.

### Replay, recovery and compatibility

Reserve workflow_version 3 for future instance-aware events. Use the common event fields, hashing and transition pairs from section 3 with a required instance Ref and operation_id. Retain the registered ENG task ID format for this workflow. Resolve published course identity through the contract. Use the instance ID as the replay key, verify its task binding and require its contract to remain fixed. Retakes begin at NOT_STARTED under a fresh key. Rework keeps the same key. Preserve the single global chain across versions. Legacy rows retain their original task keys and bytes. Keep the existing submission and review path shapes and conditional fields. Require both path IDs and hashes to match the pinned documents. On submission the event operation_id must equal the manifest operation_id. Check uniqueness across events. Never use a projected status to bypass replay checks.

```text
BackupEntry {path: Path, bytes: I, sha256: H}
Backup {schema: "backup/1", id: ID, at: S, code_version: S,
        formats: S[+], event_head: H|null, inventory: BackupEntry[+]}
Mapping {legacy_path: Path, original_hash: H, target?: Path,
         decision: "retain"|"map"|"conflict", reason: S}
Migration {schema: "migration/1", id: ID, backup: Ref, mappings: Mapping[]}
```

Include referenced contract resources, instance documents, evidence and assessment inputs in the authenticated inventory. Reject duplicate paths and incomplete chains. Resolve inventory and mapping paths relative to the archived project root. Require targets exactly for map decisions. Stop activation on conflicts. Authenticate before restoring and compare replay before switching generations. Follow the [recovery procedure](DATA_ARCHITECTURE.md#reads-recovery-and-migration).

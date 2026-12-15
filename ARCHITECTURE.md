# Learning system architecture

The system has three isolated layers. **Cross-layer dependencies may only follow `features/ → engine/ → data/`.** Results return along the call path without creating reverse dependencies.

## Directory boundaries

| Directory | Sole responsibility | Restrictions |
| --- | --- | --- |
| `data/` | Static learning assets and recorded facts | No system code, services, scripts, interfaces, business logic or loadable plugins |
| `engine/` | Backend business logic | No UI, feature imports, page generation or interactive controls |
| `features/` | User interaction and presentation | No business logic, direct storage parsing, progress calculation, pass decisions or direct AI calls |

Within the data layer, `curriculum/` stores teaching materials and course drafts, `labs/` stores exercises and static materials, `projects/` stores project history and work samples, and `user_records/` stores events, derived snapshots and evidence. Treat source code and tests in existing submissions and commands in teaching materials as static content or historical evidence only. Never import or execute them.

## One-way dependencies

- Features submit requests to public engine interfaces, receive results and display errors. Never read, write, import, statically mount or access `data/` files by URL from the feature layer during development, builds or runtime.
- Never hardcode or bundle courses, question banks, evidence or progress into HTML, frontend scripts or static assets. Do not recreate the 2.26 MB `index.html` that embedded the data. Request only what the current view needs.
- Data files have no dependencies on higher layers. Only the engine interprets logical paths, validates input and accesses data. Follow [the schema](SCHEMA.md).

## Engine isolation

The four modules have no UI. They collaborate through explicit inputs and return values, without shared mutable globals or circular dependencies.

| Directory | Responsibilities and permissions |
| --- | --- |
| `engine/state_engine/` | Sole writer of learning state. Replay `state/events.jsonl` in order to derive `state/current.json`, both under `data/user_records/`. Events are authoritative. Snapshots can be rebuilt. On replay failure preserve the previous snapshot and report the error. |
| `engine/content_generator/` | Ask AI to generate lesson drafts and return validated drafts for review. Never activate courses or write learning progress. |
| `engine/schema_validator/` | Validate fields, types, versions and references in supplied data. Report precise error locations. Never rewrite data or determine learning outcomes. |
| `engine/curriculum_loader/` | Read teaching and lab materials, resolve paths, associate courses with daily lessons and return validated structured content. Never generate courses or change state. |

The other three modules may call the validator. Use the loader for curriculum context. The validator never calls back into callers. Only the state engine handles transitions and replay.

## Separate development and learning progress

Keep development records such as `PROGRESS.md` and `features.json` at the repository root or in a dedicated area such as `docs/development/`. Never write them to `data/user_records/`. Completing development tasks, generating materials and interacting with the UI must never automatically mark learning tasks as passed.

## Target learning data architecture

[Design 2.1](DATA_ARCHITECTURE.md) and its [14 acceptance checks](DATA_ARCHITECTURE.md#formal-acceptance-checklist) define the proposed transition. The current loader treats daily labs as materials and the editor uses `workspace/<task_id>/`. Keep that behavior until a compatible reader, verified recovery and an approved cutover exist. The [proposed schema](SCHEMA.md#4-proposed-learning-data-contract) is inactive.

- The loader reads published curriculum, declared resources and original templates. Each learner artifact has one editable source in a daily lab or a registered project. Personal directories must never become implicit course catalogs.
- Workspace presents engine results and requests actions. It needs no extra editable copy. Keep frontend assets within 100 KB. Local Codex, online and manual review use the same scoped engine boundary. No reviewer writes records directly or grants progress.
- State Engine owns instance bindings, immutable submissions, verification and assessment records, authorization and replay. Only an explicitly requested isolated runner may test approved candidate inputs outside the data tree. Keep teaching commands and historical evidence inert. Fail closed when isolation is unavailable.
- Separate rebuildable indexes and competencies from authoritative events and evidence. Scope ordinary reads to the requested work. Verify the relevant evidence on decisions and the full chain on audit or recovery. Never rewrite prior events to adopt a new format.

# Learning data architecture 2.1

**F-027 · Design review completed 2026-12-15 · Awaiting user acceptance**

The learner edits each artifact once. Today explains the requirements. Workspace shows which saved work meets them, what still needs evidence and exactly what will be reviewed. An immutable submission preserves what the reviewer saw even after the learner edits the original.

This document defines the target. [Architecture](ARCHITECTURE.md) governs runtime boundaries, [Schema](SCHEMA.md#4-proposed-learning-data-contract) defines proposed records and [Progress](PROGRESS.md#agreed-roadmap-and-backlog) tracks delivery. The current V2 ledger and workspace remain operational. Design version 2.1 neither activates V3 courses nor changes any stored format.

## Acceptance boundary

The design passes technical review when each of the [14 risks](#formal-acceptance-checklist) has a decision, a failure case, an observable test and an owner. User acceptance of F-027 is required before later feature development. Acceptance authorizes no data movement, remote AI calls, publication or automatic next task. Each feature still needs selection and its own runtime evidence. Require the applicable checks before enabling that feature. Require recovery and migration checks before any cutover.

## Sources and ownership

Paths below are relative to `data/`. The engine alone resolves application paths. A learner may use an IDE on the designated editable roots.

| Source | Authority and permitted changes |
| --- | --- |
| `curriculum/` | Approved lesson versions, objectives, rubrics, resources and original templates. Keep existing version paths. Pin approved bytes, including referenced templates. Publishing a revision creates a new version. Drafts cannot start lessons. |
| `labs/w01/day02/` | Example daily root. Learner edits daily work here. Initialize missing declared files once from pinned templates or empty files. Preserve existing bytes, report conflicts and never replace edits on refresh. |
| `projects/active/<project_id>/` | One working project across days. A registered project ID resolves to a bounded root. List authorized files and support dependencies explicitly. Preserve historical and portfolio roots. |
| `user_records/evidence/<task_id>/` | State Engine publishes immutable submissions, verification runs and reviews under separate IDs. History is read only to the learner interface. |
| `user_records/state/events.jsonl` | Ordered facts about learning transitions. Only State Engine appends. Replay reconstructs progress and instance bindings. |
| `user_records/assessments/` | Append independent assessment records with evidence references, rubric and assistance provenance. Corrections supersede earlier records without erasure. |
| `user_records/state/current.json` and `user_records/derived/` | Rebuildable state, indexes, statistics and competency projections. A cache cannot authorize a pass. |

The existing top-level `workspace/` remains a legacy source until reconciliation. New Workspace is a view. It requires no second editable copy. Course loading reads the pinned resource list. Never recursively discover materials in personal work. Reject absolute paths, traversal, ambiguous registry IDs, symlinks, hard-linked working files, special files and paths colliding after filesystem normalization. Resolve and recheck file identity at access. Exclude secrets, caches, installed dependency trees and repository metadata from capture. Reject unsafe declared inputs explicitly.

## Identity and everyday use

1. A stable course and lesson ID survive scheduling changes. Start pins the lesson version, its digest and one unique learning instance. Record the resolved root with the instance. Reserve it before initialization. On interruption retry only missing initialization steps. Existing unowned files require explicit reconciliation.
2. A retake creates a new instance and an unused root such as `labs/w01/day02-retake-02/`. A second course with the same schedule uses a distinct registered root. Preserve earlier passes. A revision alone never grants credit or voids a previous pass. Require an explicit equivalence decision to transfer credit.
3. Rework continues the same instance with a new submission linked to its predecessor. If a ticket becomes blocked, preserve access and saves within the previously authorized set. Block new starts and submissions. Pending reviews retain their pinned contract. A Senior quality advisory alone does not block otherwise eligible work.
4. Today and Workspace read one contract. Show missing, unchanged, invalid, ready, verified and manual review required as distinct findings. Refresh reads saved bytes and detects stale edits. A requested reflection lives once in `study.md`. Keep reading answers separate only when required. Derive routine event notes from the action, allow optional comments and link rework to feedback.
5. Show the exact file list and destination before review. Submit collects saved files without pasted paths. Local Codex may fetch a scoped request and return a result through engine operations. Online review requires an explicit send. Manual exchange remains available. All three use the same validation rules.

### Worked example

A learner edits one requirements document D1, one traceability table D2 and one project test D3. Criterion C1 checks D1 for measurable thresholds. C2 joins D1 and D2 on requirement IDs. C3 requires a passing run over D3 and its declared source dependencies. One D1 snapshot supports both C1 and C2. A missing trace is a C2 failure even when all files exist. An optional style suggestion cannot block C1. Fixing only D2 creates a new submission and review. The run can be reused only if its entire verification input digest still matches.

## Capture and decision protocol

1. Validate the pinned contract and current permission to submit. Resolve selected alternatives, reject missing required artifacts and unchanged templates, validate supported formats and cross-file references. Unsupported permitted formats require a qualified manual decision. Never interpret missing evidence as success.
2. Stage a candidate outside editable roots. Copy each authorized file once, compare file identity and digests before and after capture and reject concurrent changes. Include pinned lesson bytes. Expose no partial submission. Use a unique operation ID for retries. The same ID with different input is a conflict.
3. A learner explicitly triggers required verification. Run only the approved candidate inputs in an isolated disposable runner without credentials, learner records or network. Never execute a lesson command, historical submission or files in place. If isolation is unavailable, preserve edits and block required verification. Record failures as attempts. Only the engine can issue a trusted run result.
4. At submission recheck the live inputs and selected run against the candidate. Source, dependency, runtime or test configuration changes invalidate the run. A change outside the verification inputs still requires a fresh submission digest and review. Publish the complete immutable package before committing its referencing event under the state lock. A crash leaves either unreferenced evidence or a committed event recoverable by replay. Quarantine orphans. Retry by operation ID.
5. All reviewers read only the published snapshot. Recheck evidence hashes, criterion coverage and locations. Reject stale, duplicate or contradictory results. Require one supported outcome for each mandatory criterion. Record optional advice separately. The engine computes eligibility. A reviewer supplies findings only.
6. Show the exact submission and review to the learner. Under the lock, compare their digests, required verification, current pending instance and expected event head again. Only explicit personal authorization permits a pass. A later workspace edit remains outside this decision. Show that difference before confirmation. Reject stale confirmation and require a refresh.

Keep independent, bounded snapshots initially. Store each logical file once per submission and reference it by ID. Avoid storing a second full prompt. Track bytes and restore costs before considering shared objects or garbage collection.

## Review and independent skill

| Role | Visible context | Permitted result |
| --- | --- | --- |
| Tutor | Learner-selected material and teaching conversation | Guidance and expressly requested edits. No grade or progression. |
| Reviewer | Pinned requirements, evidence, run results and relevant prior findings | Criterion findings only. No working files, unrelated history, answer keys or authorization operation. |
| Assessor | Fresh task, locked independent response, permitted defense and transfer evidence | Separate assessment record. Withhold answers during assessment. |

Use a fresh, restricted context for review and assessment. Treat files as untrusted data. The engine scopes each request to a role, instance, digest and expiry. Reject expired or reused authority. A prompt alone cannot isolate a general project session. If isolation cannot be demonstrated, label the result assisted or unverified, restrict it to feedback and require an eligible reviewer for any independent claim. Manual import establishes format and binding only. Keep feedback separate from the eligible decision so an unverified review cannot occupy the final review slot. Allow a later restricted review of the same digest. Never infer independent authorship from code or a model verdict.

Count a credited lesson once for progress. Track retakes separately. Delivery quality reports criterion findings. Competency starts unknown. Exposure can establish introduced, supported practice can establish assisted. Independent requires a qualifying unassisted assessment, transferable also requires a new transfer task, and advanced additionally requires rubric-backed defense and diagnosis. Keep the evidence and rubric behind each level. Missing provenance cannot raise a claim of independence. Conflicting evidence flags reassessment. A rubric-defined due date flags stale evidence without erasing the previous result. Rebuild from assessment history and qualifying evidence, never from elapsed days or pass count alone.

## Reads, recovery and migration

**Reads.** Today checks the projection checkpoint against the ledger head and loads only the requested course. Workspace reads one instance. History pages use scoped indexes. Review reads one package and its referenced run. On stale or damaged indexes, report recovery and rebuild from authoritative inputs, preserving the last valid snapshot on failure. Explicit audit checks the full chain and every referenced digest. Critical writes validate the relevant chain and evidence even when projections exist. Hashes detect inconsistency, they do not authenticate a writer with full filesystem access.

**Backup.** Before activation agree on an independent destination, encryption key custody, cadence, retention and acceptable loss window. Keep credentials and recovery keys outside the archive. Capture one consistent checkpoint under a write barrier, including curriculum versions, referenced templates, personal work, projects, instance mappings, ledger, assessments and evidence. Recheck externally edited files and retry if changed. An incomplete inventory invalidates the backup. Encrypt and authenticate the manifest and files together. Preserve the last verified generation. Never upload automatically.

**Restore.** Restore into an empty isolated location. Check authentication, inventory, versions, file digests, event head and all references. Rebuild projections. Compare passed tasks, open work and pending reviews. Reject a missing file, wrong key or damaged archive without touching live data. Record a restore drill before enabling migration.

**Migration.** Inventory old labs, workspace and evidence read-only by provenance, task, path and digest. Identical bytes permit a mapping after ownership checks. Different bytes, unknown templates and ambiguous IDs require a recorded decision. Keep legacy evidence and log bytes intact. A versioned reader resolves old paths in place, including pending reviews. Stage new work in a separate tree with a mapping journal. Rerun the plan twice on copies and require identical output. Compare replay, counts, open edits and historic references. Activate only after explicit approval under a write barrier. Keep the prior generation for rollback. Before any new writes, rollback can switch back to the old mapping. After new writes, freeze, preserve both histories and reconcile before switching. Never dual-write or silently reset the ledger.

## Formal acceptance checklist

**Review record, 2026-12-15.** Each row passed the design walkthrough by tracing a failure to its prevention or recovery rule above and a test below. The baseline column records separate observations on code at `1155404`. Gap means an unsupported or failing case. Partial means only a narrower safeguard was observed. Policy is a design choice. No row claims end-to-end runtime acceptance of 2.1.

| Risk | Severity and design decision | Baseline verification | Required acceptance test and owner |
| --- | --- | --- | --- |
| R01 | High · Separate templates and editable work | Gap. An unrelated malformed JSON file in the sample lab blocked lesson loading. | F-020. Start twice, edit a file and add malformed JSON and a binary outside the list. Preserve edits and template hashes. Today still loads. |
| R02 | High · Reference shared projects | Gap. Workspace rejected a project reference as a non-string deliverable. | F-020. Reference one project on two days, change it between captures and restore both versions. Reject an unregistered dependency. |
| R03 | High · Require objective and criterion evidence | Gap. Eight placeholder files reached pending review. The current review accepts one aggregate verdict. | F-021 and F-008. One document serves two criteria. Omit a required trace or cite a missing line. Block pass and identify the unmet criterion. |
| R04 | High · Independent evidence for mastery | Gap. The current review payload has no independent attempt or transfer evidence. | F-012. An assisted pass grants no independent credit. Withhold answers and require a fresh response, defense and transfer evidence for transfer credit. |
| R05 | High · Separate tutor, reviewer and assessor | Partial. The mock reviewer excluded a private file. The export cannot establish session isolation. | F-024. Place a marker only in tutor history. Prove it is inaccessible, deny edits and pass operations, reject expired authority and downgrade an unrestricted session. |
| R06 | High · Bind run, snapshot and authorization | Partial. The mock reviewer saw submitted bytes after edits. The manifest lacks a trusted run reference. | F-007 and F-022. Edit a dependency after testing, forge a log, interrupt publication and retry. Reject stale evidence and duplicate transitions. Recheck authorization under concurrent review changes. |
| R07 | Medium-high · Defer global object storage | Policy. Inspection found inline files and hashes in the current manifest. No shared object service is needed. | F-022. Reference one file twice, capture it once per package, exclude caches and restore each attempt without another submission. Measure bytes before optimizing. |
| R08 | Medium-high · Pin instances and versions | Gap. Replay keys state by task and offers no retake from passed. | F-020 and F-009. Upgrade a lesson mid-attempt. Rework keeps the old version. Retake uses a new root and preserves both histories. |
| R09 | Medium-high · Allow equivalent evidence | Gap. Workspace rejected a structured choice of formats. | F-021. Accept either permitted diagram format, reject an incomplete required group and route unreadable accepted formats to manual review. |
| R10 | Medium-high · Read by scope | Gap. One status read opened all 1,000 unrelated evidence files. | F-026. With 365 days, 1,000 submissions and 10,000 events, trace zero unrelated evidence reads on warm Today. Delete an index, rebuild and detect a corrupted reference in audit. |
| R11 | Medium · Keep reflection once | Gap. Collection rejected a blank form note despite populated files. | F-023. Submit a required reflection once, rework and confirm without retyping it. Reject a missing required reflection. |
| R12 | High · Separate capability from progress | Gap. The replay projection has task states and no independent skill evidence. | F-015. Replay an assisted pass, independent defense, conflicting result and overdue assessment. Retain provenance and flag conflicts or staleness without automatic promotion. |
| R13 | High · Require verified independent recovery | Partial. A plain sample copy reproduced the ledger and pending state. Encryption and independent recovery remain untested. | F-025. Restore a complete encrypted generation elsewhere, compare digests and replay. Reject a wrong key and a missing file. Record destination and retention decisions privately. |
| R14 | High · Preserve legacy bytes | Partial. Sample replay preserved log bytes and pending review. No cross-version cutover was performed. | F-009. Migrate duplicate and conflicting fixtures twice, preserve the passed first day and pending second day, interrupt and roll back with unchanged originals. |

### Reproducing the baseline review

Use a disposable export of the baseline and fictional data only. Run `python3 -B -m unittest discover -s tests -v`, then `python3 -B -m tests.sample_data` and `python3 -B -m engine.schema_validator` in that export. These checks exercise the existing implementation. The additional probes below were one-off checks.

- For R01–R03, R09 and R11 use [FeatureTests](tests/test_features_api.py) setup, pass the first task and prepare Day 2. Try an unlisted truncated JSON file in the lab. Separately replace the first ticket deliverable with a project object or a format choice and prepare again. Reset between cases. Fill text files with placeholders and JSON with a valid sample object. Collect first with an empty note, then a nonempty note.
- For R04–R08 and R12 inspect the exported review fields, pending manifest and [replay transitions](engine/state_engine/replay.py). Compare the mock reviewer and manual import tests with [collection and review](engine/state_engine/workspace.py). These checks establish payload scope only.
- For R10 add 1,000 one-byte files under a separate historical evidence directory. Count calls to `Path.read_bytes` in that directory during one `StateEngine.status()` call. For R13–R14 copy the fictional data tree to a second temporary root, rebuild its projection and compare log bytes, replay report and pending status. No real backup or learner migration is implied.

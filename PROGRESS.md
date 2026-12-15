# Learning system development progress

Current phase **4.2** · Updated **2026-12-15** · [Collaboration process](PROCESS.md) · [Daily guide](DAILY.md)

This summary draws on existing delivery records. The 4.2 design has been accepted. Each implementation has its own acceptance record.

## Current task

No active implementation. F-017 is awaiting acceptance.

## Parking lot

Use the [parking lot workflow](PROCESS.md#parking-lot) to track side issues here.

| ID | Raised during | Issue and impact | Discussion, options and open questions | Status and next decision |
| --- | --- | --- | --- | --- |

## Current phase

| ID | Feature | Status | Verified | Next steps and acceptance criteria |
| --- | --- | --- | --- | --- |
| F-001 | Double-click to launch Today | Awaiting acceptance | Startup tests simulated both free and occupied default ports | On a Mac, double-click start.command and confirm that today’s lesson opens automatically. Launch again and confirm it opens on an available port |
| F-002 | Workspace and automatic evidence collection | Awaiting acceptance | Verified eight Day 2 deliverables, save conflicts and submission snapshots in a temporary copy | Confirm that loading preserves edits and submission requires no manual evidence paths. Use a temporary copy for trial submissions |
| F-003 | AI review and personal authorization | Awaiting acceptance | Mock AI, manual import, digest matching, rework and authorization checks passed | Use a temporary assignment and configured model to verify online review, feedback linked to the current submission and no automatic pass |

### Phase 4.2 test record

The 2026-12-14 delivery report recorded 21 passing tests and 18,987 bytes of frontend assets. HTTP tests used socket pairs in a restricted environment. Browser launch and live model calls still need verification.

Rerun with `python3 -B -m unittest discover -s tests -v` and `python3 -B -m engine.schema_validator` in a temporary copy with sample data.

Follow-up comparisons found intermittent `BrokenPipeError` in `test_isolation` and `test_invalid_requests` with socket pairs. A placeholder assignment with failing logs could still be submitted in a temporary Day 2 copy. F-005 and F-007 track these issues respectively.

## Agreed roadmap and backlog

The direction for 4.3–4.6 was confirmed on 2026-12-14. IDs, breakdown and order below are implementation recommendations. Unscheduled work has yet to start. See `docs/learning-data-review` at `9d55d24` for F-018 through F-027 and `docs/feature-acceptance` at `9483649` for subsequent acceptance decisions. The next available ID is F-031.

### Phase 4.3 test safety

Registered on 2026-12-15 after a test service displayed Day 3 while the learner was still working on Day 2. The three features below are deferred until the current acceptance round ends. Keep F-018 first after F-006 acceptance, followed by F-019. After both prerequisites are met, schedule F-028 → F-029 → F-030 before F-007. Start each feature only on explicit selection.

| ID | Feature | Status | Mode | Automated checks | Human decision | Next step |
| --- | --- | --- | --- | --- | --- | --- |
| F-028 | Distinguish and isolate test sessions | Unscheduled | HYBRID | Pending. Launch two isolated fixtures concurrently. Verify a persistent test label on Today, Workspace and review after navigation and reload. Test saves and submissions must leave the other fixture unchanged. | Pending. Confirm the test session is immediately recognizable with both windows open. | Define the test launch mode and label before testing cleanup. |
| F-029 | Stop test services automatically | Unscheduled | AUTO | Pending. On success, failure and interruption, verify the test listener exits and releases its port. Leave other services and files intact. Test launches must avoid the default learning port. | N/A | Exercise teardown with concurrent fixture servers and check port reuse. |
| F-030 | Separate feature acceptance from learning progress | Unscheduled | HYBRID | Pending. Simulate Day 2 submission, approval and feature acceptance in a test copy. Verify a separate learner fixture stays on Day 2 with unchanged events and snapshot. Reject test evidence there. Verify only a valid review and personal confirmation for that learner's own submission can advance it. | Pending. Confirm the review screen distinguishes a simulated pass from acceptance of actual work. | Cover UI and direct engine requests with synthetic records before F-007. |

### Existing roadmap

| ID | Phase and user goal | Priority | Status | Acceptance criteria | Next steps |
| --- | --- | --- | --- | --- | --- |
| F-004 | 4.3 Local version control | P0 | Awaiting acceptance | AI creates or reuses a task branch and commits only specified files after validation. Code can be rolled back. Personal records, assignments and keys stay out of Git | Local baseline `5c96593`. Temporary repositories verified automatic commits, reuse, sensitive path and credential blocking, no commit on failed tests and rollback preserving 18 sample files and assignments. All 23 tests and sample validation passed. [PR #1](https://github.com/Muhongfan/self-learning-sys/pull/1) merged `feat/f-004-local-workflow` at `e48c8ff`. Local main fast-forwarded. Teaching and lab materials remain excluded. Rollback with real records remains untested |
| F-005 | 4.3 Stable regression tests | P0 | Awaiting acceptance | Repeated runs of both rejected requests return expected codes without broken pipes and retain the real HTTP handler | Reproduced a broken pipe when sending a body after early rejection. Queued small requests on a socket pair before starting the real handler. Both cases passed 50 runs each and all 21 tests passed. Real TCP remains untested |
| F-006 | 4.3 Course readiness checks | P0 | Unscheduled | W1D2 can continue. W2D1 shows missing tickets and W3D1 shows draft status. Neither can start formally or go to review | Read status from actual tickets and reuse legacy weekly readiness cases |
| F-007 | 4.3 Bind real tests to evidence | P0 | Unscheduled | Block review after failed or missing tests, source edits or forged logs. Save actual output, environment and source digest on success | Test failure paths in a Day 2 copy before adding isolated execution |
| F-008 | 4.3 Per-criterion review and personal authorization | P0 | Unscheduled | Each criterion has reasoning and snapshot evidence. Missing items, major defects, replaced reviews or missing authorization prevent passing | Unify rules for AI, manual imports and external paths |
| F-009 | 4.3 Historical evidence audit and compatibility | P1 | Unscheduled | Replay historical events unchanged, locate tampering and provide a way to resume legacy pending reviews | Save historical compatibility examples first. Design version fields with F-007 |
| F-010 | 4.4 Browse V3 courses | P1 | Unscheduled | Browse goals, reading, practice, self-checks and reflection by phase, week and day without recording events | Reuse the loader and verify on-demand single-lesson views |
| F-011 | 4.4 Course approval and publication | P1 | Unscheduled | Approved courses have versions, sources and reversible publication records. Drafts never automatically become daily lessons | Fill Week 2 gaps first. Design separate V2 additions and V3 publication mappings |
| F-012 | 4.5 Independent assessment | P1 | Unscheduled | Withhold answers during assessments. Allow review after submission and trace original answers, defense and transfer questions | Model the workflow on W1D7 |
| F-013 | 4.5 Weekly acceptance and remediation | P1 | Unscheduled | Show specific gaps and remedial exercises when criteria are unmet. Time alone never advances progress | Check legacy weekly thresholds, scoring dimensions and milestones |
| F-014 | 4.6 Calendar and submission history | P2 | Unscheduled | Show activity, submissions and revisions by local date. Statistics trace to events without writes | Build read-only queries from events and snapshots and verify date boundaries |
| F-015 | 4.6 Skills matrix and weekly reports | P2 | Unscheduled | Trace trends, weaknesses, rework causes and phase reports to acceptance records. Mark missing data as unknown | Aggregate criteria and scores from F-008 and F-013 |
| F-016 | English translation | | Awaiting acceptance | Use English throughout tracked documents, UI, prompts, messages and tests while preserving learner data and course materials | All 23 tests and sample schema validation passed in a temporary copy. JavaScript syntax passed. Static assets total 19,158 bytes. Check Today, Workspace and AI Lesson Builder in a browser and verify English output with a configured model |
| F-017 | Keep side discussions separate from active work | | Awaiting acceptance | Discuss, park and retrieve an issue without changing the active task. Never fix side issues in the discovery turn. End every development reply with the required TODO section and either an empty marker or a deferral question. Require explicit scope changes or task selection | Checked links, heading, empty marker and scope rules. Try a side suggestion and a blocking issue, then recall the parked item by ID and resume across sessions |

## Selective migration

Use `senior-engineering-accelerator` as a behavioral reference. Avoid runtime imports from the legacy project, dependencies on its environment and duplicate copies of teaching materials. Only this project’s state engine writes official progress. Never dual-write the legacy ledger. Preserve the [layer boundaries](ARCHITECTURE.md) and [event contract](SCHEMA.md).

| Legacy reference | Implementation here |
| --- | --- |
| ready in `tools/accelerator.py` and `tools/check_ready.py` | curriculum_loader reads actual tickets, schema_validator checks structure and state_engine decides allowed actions. Distinguish missing lessons, drafts, unmet prerequisites and environment mismatches |
| `tools/artifact_ownership.py`, `tools/learner_results.py`, `tools/lab_run.py` | Split file manifests, test execution and evidence archiving within state_engine. Reuse only result formats and test cases. Never pass lesson commands to a shell |
| verify_package and check_review in `tools/learning.py`, approve in `tools/study_day.py` | schema_validator checks the evidence structure. state_engine centralizes decisions and writes. On personal confirmation recheck the displayed submission, review digest and event head |
| `tools/v3_day.py`, `tools/check_v3_teaching.py` | Begin with read-only views. content_generator creates drafts only. Define separate course maintenance entry points and version rules before publication. Keep the loader read-only and V3 IDs out of the V2 ledger |
| assessment in `tools/accelerator.py` and `tools/progress_audit.py` | Verify assessments and remediation evidence before deriving statistics from events. Match legacy thresholds to the current course version |

## First end-to-end example

1. Preserve the original ledger and passed Day 1 evidence in a temporary copy. First write tests for failure, tampering, omissions and success. Cover web APIs, external evidence and direct engine appends. Test historical replay separately from new writes.
2. Distinguish learner originals from system outputs for the eight W1D2 deliverables. The learner provides reading notes, study notes, three practice files and test code. The runner produces the environment lock and real test log. The ticket requires Python 3.13.x. Check availability and explain any missing environment.
3. Require the user to trigger tests explicitly. Run only a snapshot of learner code from an independent workspace under a controlled configuration. Isolate records, secrets and network access. Limit time and resources. If isolation is unavailable, preserve edits, skip automatic execution and make no verification claim. Never execute materials or historical evidence under data or arbitrary page commands.
4. On failure retain only an attempt record. On success bind the course version, input digests, actual exit code, environment and output. Revalidate after input changes. Recheck every entry point before persisting state, even if UI buttons are disabled. Version new packages and prevent new submissions from masquerading as legacy ones to bypass checks.
5. Review each item against the same snapshot. Require personal confirmation to pass. Replay the ledger in a temporary copy and confirm real records remain unchanged. Keep frontend assets within 100 KB. Deliver incrementally. Preserve recorded events on code rollback and verify read compatibility.

Defer the legacy large static dashboard, duplicate CLI flows and complex submission approvals. Track work in this table. Record persistent format or permission decisions separately. Evaluate CI once local regression tests are stable.

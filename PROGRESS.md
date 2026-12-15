# Learning system development progress

Current phase **4.2** · Updated **2026-12-15** · [Collaboration process](PROCESS.md) · [Daily guide](DAILY.md)

This summary draws on existing delivery records. The 4.2 design has been accepted. Each implementation has its own acceptance record.

## Current task

No active implementation. The user accepted the F-027 design on 2026-12-15. R01–R14 remain open for implementation acceptance. The 2026-12-15 technical review covered 14 of 14 design controls. Baseline evidence showed nine gaps, four partial safeguards and one storage policy decision. All 23 baseline tests and fictional schema validation passed in a temporary export. Runtime acceptance of 2.1, migration and real backups remain outstanding. F-006 and F-017 still await acceptance.

## Parking lot

Use the [parking lot workflow](PROCESS.md#parking-lot) to track side issues here.

On 2026-12-15 the user brought design review and feature registration forward. Design acceptance starts no follow-up implementation. Preserve the F-001 through F-006 acceptance round.

| ID | Raised during | Issue and impact | Discussion, options and open questions | Status and next decision |
| --- | --- | --- | --- | --- |
| P-001 | F-006 review | Missing or duplicate registry IDs can cause lookup errors or select the wrong ticket | Consider shared registry validation with file, row and field diagnostics before lookup | Promoted to F-018. Selected first after F-006 acceptance |
| P-002 | F-006 review | Reverting a ticket to draft during work can hide the editor and prevent saving existing edits | Consider allowing saves to previously listed files while still blocking submission | Promoted to F-019. Selected after F-018 and before F-007 |
| P-003 | F-002 and F-003 acceptance | Duplicate work files and repeated notes make it unclear which copy to edit. Scanning all personal files as course materials can break lesson loading. | Consider one editable source per artifact, separate templates, daily work in `data/labs/wxx/dayxx/`, shared project references and a Workspace review page. Decide how to identify course versions, preserve edits on draft changes and reuse one reflection. | Promoted to F-020, F-021 and F-023. Implementation deferred. |
| P-004 | F-002 and F-003 acceptance | File presence alone cannot show that work meets requirements. Manual review requires copying prompts and results. | Map requirements to accepted evidence formats. Bind tests, rubric and review to one immutable submission. Consider local Codex review through the engine with personal approval. Separate optional advice from blocking findings. | Promoted to F-007, F-008, F-021 and F-024. Implementation deferred. |
| P-005 | F-002 and F-003 acceptance | Copying entire directories and scanning all history can increase storage and load time. Git excludes learner files, so code recovery alone cannot restore them. | Snapshot only authorized inputs, preserve old evidence and replay, and evaluate on-demand reads and encrypted backup restoration. Measure before introducing global deduplication. | Promoted to F-009, F-022, F-025 and F-026. Implementation deferred. |
| P-006 | F-003 acceptance | Assisted work can pass review without demonstrating independent skill. | Keep delivery quality, understanding and independent performance separate. Decide what evidence a separate assessment needs before updating competency records. | Promoted to F-012 and F-015. Implementation deferred. |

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

The direction for 4.3–4.6 was confirmed on 2026-12-14. IDs, breakdown and order below are implementation recommendations. Unscheduled work has yet to start. The three pending 4.2 manual checks retain their IDs. The next available ID is F-028.

**Implementation acceptance.** Apply the [F-027 acceptance checklist](DATA_ARCHITECTURE.md#formal-acceptance-checklist) to each linked feature. Record test evidence and unresolved risks before closing its checks. The F-006, F-018 and F-019 entries below reflect the separate `feat/f-006-course-readiness` branch at `63dd862`. Its implementation is absent from this documentation branch. Preserve the selected sequence after F-006 acceptance, F-018 then F-019 before F-007. Coordinate the draft-save boundary with F-020. Registration selects no additional implementation.

| ID | Phase and user goal | Priority | Status | Acceptance criteria | Next steps |
| --- | --- | --- | --- | --- | --- |
| F-004 | 4.3 Local version control | P0 | Awaiting acceptance | AI creates or reuses a task branch and commits only specified files after validation. Code can be rolled back. Personal records, assignments and keys stay out of Git | Local baseline `5c96593`. Temporary repositories verified automatic commits, reuse, sensitive path and credential blocking, no commit on failed tests and rollback preserving 18 sample files and assignments. All 23 tests and sample validation passed. [PR #1](https://github.com/Muhongfan/self-learning-sys/pull/1) merged `feat/f-004-local-workflow` at `e48c8ff`. Local main fast-forwarded. Teaching and lab materials remain excluded. Rollback with real records remains untested |
| F-005 | 4.3 Stable regression tests | P0 | Awaiting acceptance | Repeated runs of both rejected requests return expected codes without broken pipes and retain the real HTTP handler | Reproduced a broken pipe when sending a body after early rejection. Queued small requests on a socket pair before starting the real handler. Both cases passed 50 runs each and all 21 tests passed. Real TCP remains untested |
| F-006 | 4.3 Course readiness checks | P0 | Awaiting acceptance | W1D2 can continue. W2D1 shows missing tickets and W3D1 shows draft status. Neither can start formally or go to review. If all other readiness checks pass, an unmet Senior course quality standard (F-011) alone must not block starting a lesson or submitting work for review. | Read-only checks confirmed W1D2 ready with eight deliverables, W2D1 missing and W3D1 draft. 30 tests passed, including Senior notices, direct writes, workspace and external submissions, ticket changes and replay. Sample validation and JS syntax passed (20,228 static bytes). Headless Chrome showed the notice alongside workspace, start and submit controls on fictional data. For acceptance, try the readiness check on the F-006 branch on a temporary ticket with senior_quality set to NOT_MET. F-011 scoring and publication remain out of scope |
| F-018 | 4.3 Validate course registry IDs (P-001) | | Unscheduled | Missing, malformed and duplicate IDs produce a diagnostic identifying the registry file, row and field. Lesson and readiness lookups never select an ambiguous ticket. Valid historical events still replay unchanged | First after F-006 acceptance. Test invalid registry copies and consistent lookup behavior across the loader and state engine |
| F-019 | 4.3 Preserve workspace edits when a ticket becomes a draft (P-002) | | Unscheduled | For an active task reverted to draft, existing work remains accessible and edits to authorized files can be saved and reloaded. New starts and submissions remain blocked. File scope and conflict checks still apply | After F-018, before F-007. Define the editable file set and test ticket changes during editing in a temporary workspace |
| F-007 | 4.3 Bind real tests to evidence | P0 | Unscheduled | Block review after failed or missing tests, source edits or forged logs. Save actual output, environment and source digest on success R06. Invalidate changed verification inputs and reject runs from unrelated candidates. | Test failure paths in a Day 2 copy before adding isolated execution |
| F-008 | 4.3 Per-criterion review and personal authorization | P0 | Unscheduled | Each criterion has reasoning and snapshot evidence. Missing items, major defects, replaced reviews or missing authorization prevent passing R03 and R06. Reject duplicate findings, invalid citations and stale confirmations. Separate advice from blockers. | Unify rules for AI, manual imports and external paths |
| F-009 | 4.3 Historical evidence audit and compatibility | P1 | Unscheduled | Replay historical events unchanged, locate tampering and provide a way to resume legacy pending reviews R08 and R14. Require repeatable conflict handling, unchanged legacy hashes, retake isolation and rollback drills. Require F-025 before live migration. | Save historical compatibility examples first. Design version fields with F-007 |
| F-010 | 4.4 Browse V3 courses | P1 | Unscheduled | Browse goals, reading, practice, self-checks and reflection by phase, week and day without recording events | Reuse the loader and verify on-demand single-lesson views |
| F-011 | 4.4 Course approval and publication | P1 | Unscheduled | Approved courses have versions, sources and reversible publication records. Drafts never automatically become daily lessons | Fill Week 2 gaps first. Design separate V2 additions and V3 publication mappings |
| F-012 | 4.5 Independent assessment | P1 | Unscheduled | Withhold answers during assessments. Allow review after submission and trace original answers, defense and transfer questions R04. Record assistance provenance. Require restricted independent evidence and transfer tasks for transfer credit. | Model the workflow on W1D7 |
| F-013 | 4.5 Weekly acceptance and remediation | P1 | Unscheduled | Show specific gaps and remedial exercises when criteria are unmet. Time alone never advances progress | Check legacy weekly thresholds, scoring dimensions and milestones |
| F-014 | 4.6 Calendar and submission history | P2 | Unscheduled | Show activity, submissions and revisions by local date. Statistics trace to events without writes | Build read-only queries from events and snapshots and verify date boundaries |
| F-015 | 4.6 Skills matrix and weekly reports | P2 | Unscheduled | Trace trends, weaknesses, rework causes and phase reports to acceptance records. Mark missing data as unknown R12. Rebuild competency separately from completion and flag conflicting or stale evidence. | Aggregate criteria and scores from F-008 and F-013 |
| F-016 | English translation | | Awaiting acceptance | Use English throughout tracked documents, UI, prompts, messages and tests while preserving learner data and course materials | All 23 tests and sample schema validation passed in a temporary copy. JavaScript syntax passed. Static assets total 19,158 bytes. Check Today, Workspace and AI Lesson Builder in a browser and verify English output with a configured model |
| F-017 | Keep side discussions separate from active work | | Awaiting acceptance | Discuss, park and retrieve an issue without changing the active task. Never fix side issues in the discovery turn. End every development reply with the required TODO section and either an empty marker or a deferral question. Require explicit scope changes or task selection | Checked links, heading, empty marker and scope rules. Try a side suggestion and a blocking issue, then recall the parked item by ID and resume across sessions |
| F-020 | Daily work, versions and shared projects (P-003) | | Unscheduled | R01, R02, R08. Pin templates and instance roots. Initialize missing files only. Two lessons can share one project. Retakes preserve prior work. | Verify conflicting roots, interrupted starts and draft saves on copies. |
| F-021 | Map objectives to evidence (P-003, P-004) | | Unscheduled | R03, R09. Reuse one artifact across criteria, accept permitted alternatives and identify missing evidence or manual inspection needs. | Validate a Day 2 trace and a diagram choice. |
| F-022 | Immutable evidence capture (P-005) | | Unscheduled | R06, R07. Store one copy per selected file per package. Exclude unrelated files. Retry safely after interruption and reconstruct each attempt. | Test changes during capture. Measure before considering shared storage. |
| F-023 | Workspace review and reflection (P-003) | | Unscheduled | R11. Refresh IDE edits, show completeness, collect saved work without pasted paths and reuse one reflection through rework. | Exercise both decisions with a temporary assignment. |
| F-024 | Local Codex review and role boundaries (P-004) | | Unscheduled | R05. Exchange a scoped review without copy and paste. Deny tutor history, workspace writes and pass operations. Limit unverified contexts to feedback. | Test expiry and role isolation across review channels. |
| F-025 | Encrypted backup and recovery (P-005) | | Unscheduled | R13. Restore a consistent generation independently, verify references and reject damage without changing live files. | Decide destination, retention, cadence and key custody before any real backup. |
| F-026 | Scoped reads and rebuildable indexes (P-005) | | Unscheduled | R10. Warm Today reads zero unrelated evidence files. Recover missing indexes and detect corrupted evidence during audit. | Trace reads on the checklist scale fixture. |
| F-027 | Learning data architecture 2.1 design | | Complete | All R01–R14 have a design decision, baseline observation, observable acceptance scenario and owner. Align architecture, data contract and roadmap. | User accepted the [design](DATA_ARCHITECTURE.md) on 2026-12-15. Retain all 14 checks for feature implementation. No feature activation. |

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

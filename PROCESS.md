# Feature development

Track the current phase, requirements and acceptance results in [PROGRESS.md](PROGRESS.md). Follow the [architecture](ARCHITECTURE.md) and consult [SCHEMA.md](SCHEMA.md) for data formats. Keep development records in project documents only.

## Making a request

Describe the situation, problem and desired outcome. Screenshots, priorities, constraints and acceptance criteria are optional. You do not need to assign an ID or design a solution.

- **Discussion** — “I ran into this problem. What are my options?” Discuss without scheduling.
- **Registration** — “Add that idea to the backlog for later.” Assign an ID, observable acceptance criteria and an [acceptance mode](#acceptance-modes).
- **Development** — “Implement F-004 and keep the existing entry point.” Work by ID. A direct implementation request can be registered and implemented in the same turn.
- **Progress** — “Read PROGRESS.md and tell me what I can try, what is blocked and what comes next.”
- **Acceptance or feedback** — “I accept F-004” or “F-004 still fails when…”. Keep the same ID for unmet criteria and record reproduction steps and expected results.

## Parking lot

Use your own words. The examples below describe intent. No special commands are required.

| What you say | What the assistant does |
| --- | --- |
| “Is this a problem?” | Answer briefly, identify any impact on the current goal and continue from the interrupted step. A question alone creates no task. |
| “Remember this” or “Leave it for later” | Save the discussion in the [parking lot](PROGRESS.md#parking-lot), report its ID and resume the current task. |
| “What did we decide about P-001?” | Recall the conclusion and open questions without starting work. |
| “Include this in the current task” | On explicit follow-up, update the criteria if the change serves the same goal. Keep independent fixes separate. |
| “Pause this and fix that first” | Record the branch, last verified step, outstanding edits and next step. Mark the current task paused, preserve its work and follow the Git safety policy before switching. |
| “Resume the previous task” | Check the recorded scope, branch, last verification, outstanding edits and next step against the working tree. Continue only when they match. |
| “Show me what’s left” | Summarize open items and recommend a next step. Wait for a selection. |
| “Implement P-001 next” | Record the selection. Wait for acceptance of the active task before starting the selected work unless the user explicitly pauses and switches tasks. |

### Deciding what belongs

Before implementation, record the active ID, goal and scope exclusions under [Current task](PROGRESS.md#current-task). Keep the acceptance criteria in the feature row. Limit edits to that single goal, including correcting regressions introduced by those edits.

Treat incidental suggestions and issues discovered during inspection alike. Discuss and park them without changing their code in the same turn. Resume the original task where you left off. If a separate issue prevents meeting the agreed criteria, explain what is blocked and wait for a decision before touching it. Pause affected operations immediately for serious safety or data risks.

### Development replies

End every development reply with a separate section headed exactly `### 📝 延后处理清单 (TODO)`. Put all other handoff details before it.

- If there are no side issues to report, write `暂无`.
- Otherwise list each issue raised or discovered during the task, its ID if available, likely impact and recommended next step. End by asking whether to handle these items after the current task is accepted.
- Agreement to defer sets timing only. Acceptance alone never starts parked work. Wait for an explicit selection before implementation.

### Recording discoveries

During development, capture concrete unrelated bugs, improvements and unresolved decisions at the next progress update. Keep the current implementation focused. A standalone discussion stays read-only unless the user asks to save it. An explicit request to park an issue authorizes a documentation update only. A request to register it in the formal backlog follows the registration process above.

### Keeping context

When a paused task's checkpoint disagrees with the branch or code, keep the task paused or blocked. Preserve the original checkpoint, including the expected edit. Only a blocker note in the progress record is allowed. Report the affected file and expected and observed state without exposing private content. Ask the user which state to use and wait for a decision before editing, switching branches or marking work complete. A checkpoint conflict belongs to the paused task. Report it in the handoff body.

Search existing feature and parking lot entries first, including checkpoints on paused branches before switching. Reuse an existing ID and add only new context. Otherwise assign the next unused P-number starting at P-001. Record the originating task, symptom, impact, discussion outcome, options, remaining questions and next decision. Exclude private data. Mark items open or deferred. Update their status when the user selects, dismisses, includes or promotes them. Retain the decision and any destination F-number for traceability. Never reuse an ID.

If work is paused on an unmerged branch, tell the user where the checkpoint lives. At handoff, report the current result, remaining checks and open or deferred items by ID. Clear the active entry when implementation stops. Preserve paused checkpoints in the corresponding feature rows. Start another task only when the user has selected it. Selecting the next task does not imply acceptance of the previous one.

## Acceptance modes

Classify each criterion at registration, including direct implementation requests. Prefer a reproducible code check whenever it can establish the outcome. Reserve human acceptance for experience, quality or policy decisions that need the user's judgment. Derive the feature mode from its required criteria.

| Mode | Required evidence | When to mark Complete |
| --- | --- | --- |
| AUTO | All criteria have automated checks. | All required checks pass on the delivered revision. Record completion without asking for confirmation. |
| HYBRID | Automated checks plus named human judgments. | All required checks pass and the user has accepted the human criteria. Ask only about pending judgments. |
| MANUAL | The user decides the outcome. Technical checks may support the decision. | The user explicitly accepts the design or product decision. |

Use the [feature records](PROGRESS.md#acceptance-records) as the template. For every new ID specify the expected outcome, check type and scope, human decision, separate results and next step. Use N/A only where the mode has no such requirement. When requirements change, review the mode and rerun affected checks. Preserve prior results with their scope. Never drop a criterion to work around a missing test.

### Evidence and handoff

1. Use unit tests for rules, integration tests for boundaries and end-to-end tests for workflows. Add regression, recovery and performance checks where the criteria call for them. Write only to disposable copies. Protect real learner records.
2. Verify agent behavior in a controlled agent session with observable actions and repository state. For recovery use a fresh session without the old conversation. Parsing documents or mocking a session only verifies those narrower checks.
3. Record the date, revision or candidate, command or scenario, expected and actual results, remaining gaps and any user decision under the same ID. Distinguish passed, partial, failed, blocked and not run. A passing general suite cannot substitute for missing feature coverage. Never claim a live integration from a mock.
4. Keep incomplete work open. Record a blocker and recovery step when required checks cannot run. Use Awaiting acceptance when ready for user judgment. Keep feedback and failed criteria on the original ID. Include the verified scope, unmet checks, minimal manual steps and next action at handoff.
5. Apply this policy prospectively to outstanding work. Retain explicit historical acceptance and disclose unverified scope. Feature completion never authorizes a learning pass, release or new implementation. Git validation applies to all modes.

## Maintaining progress

1. Read the progress table first. Use the next unused F-number. Keep IDs stable across phases. Put unscheduled requests in the backlog and leave unknown priorities blank.
2. Record the user goal, acceptance criteria and next step. Use the planned phase. Flag scope decisions that need user input separately.
3. Update the same entry at implementation start, when blocked, after verification and upon receiving acceptance feedback. Update the date, verified scope, remaining work and blockers. Compare code and records before resuming across sessions.
4. Follow [evidence and handoff](#evidence-and-handoff). Provide trial steps only for outstanding human criteria.
5. Apply the [completion rule for the recorded mode](#acceptance-modes). Record the date and basis for completion.

| Status | Meaning |
| --- | --- |
| Unscheduled | Registered and awaiting scheduling |
| In development | Implementation or repair underway |
| Paused | Work set aside by request with a checkpoint for resumption |
| Blocked | State the cause and what would allow work to resume |
| Awaiting acceptance | Ready to try with remaining checks identified |
| Complete | Meets the agreed acceptance standard |

Keep routine records in PROGRESS.md. For complex features, add design, decisions and test notes under the same ID below the table. Avoid duplicate task lists.

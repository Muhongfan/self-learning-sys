# Working on learning-sys

At the start of each new session involving development, requirements, acceptance or progress, read the latest versions of these files at the project root in order, without waiting for a reminder.

1. Read `ARCHITECTURE.md` to confirm the three layers and dependency direction.
2. Read `PROCESS.md` to distinguish discussion, registration, implementation and acceptance based on user intent.
3. Read `PROGRESS.md` to check the current phase, feature IDs, acceptance criteria and open work. Compare the code with the record before resuming a task.

Handle only the current request. Discussion alone does not create a task. Opening the project does not start development. Consult `SCHEMA.md` when working with data formats.

Follow `features/ → engine/ → data/`. Keep business rules in the engine and total frontend static assets at or below 100 KB. Run all write tests on temporary copies. Never modify real learner records during tests.

Update `PROGRESS.md` during development, when blocked, after verification and at acceptance as specified in `PROCESS.md`. Reread the latest progress before writing and preserve updates to other tasks. At handoff, state what you verified, what remains unverified and what comes next. Never put development progress in learner records.

## Feature acceptance

Apply the [acceptance modes](PROCESS.md#acceptance-modes) to every existing and future feature. At registration, record the mode and assign each criterion to an automated check or a specific user decision in [PROGRESS.md](PROGRESS.md#acceptance-records). Keep the two results separate.

- Run all applicable automated checks yourself. Record the tested revision, scope, results and gaps. Missing, failed, skipped or stale checks cannot establish a pass. Document checks alone cannot verify agent behavior.
- For AUTO, mark Complete as soon as all agreed checks pass. For HYBRID, require both passing checks and user acceptance of the human criteria. For MANUAL, require explicit user acceptance. Ask only for outstanding judgments. Preserve earlier acceptance decisions.
- These modes govern software delivery only. They never grant learner authorization, change learning progress, waive Git checks or start another task.

## Single responsibility

Keep one implementation active at a time. Record its goal, boundaries and acceptance criteria in [PROGRESS.md](PROGRESS.md#current-task). Follow the [parking lot workflow](PROCESS.md#parking-lot) when a side issue comes up.

- Change only what the agreed goal requires. Correct regressions caused by your own edits. Never bundle unrelated fixes, optimizations or refactoring into the task.
- Whether the user mentions a side issue in passing or you discover it during inspection, discuss it briefly and park it. Never implement it in the same turn. Resume unaffected work. Keep standalone discussions read-only.
- If a separate issue blocks progress, pause the affected work, explain the dependency and wait for the user's decision. Report serious safety or data risks immediately. Require explicit direction to change scope or switch tasks.
- Before resuming a paused task, compare its checkpoint with the actual branch and pending edits. On a mismatch, stop before any work on the task, even if an append seems safe. Preserve the checkpoint and all edits, report the difference and wait for explicit instructions. A request to resume alone cannot resolve a mismatch.
- End every development reply with the exact heading `### 📝 延后处理清单 (TODO)` and follow the [reply format](PROCESS.md#development-replies). Write `暂无` when empty. Otherwise summarize each issue, its impact and a suggested next step, then ask whether to wait until the current task is accepted.

## Git Workflow

For every task, read the project documents in the order above, then read and follow the [Git safety policy](GIT_POLICY.md). Run `git status` and `git branch --show-current`. Discussions and assessments are read-only.

- Use lightweight **GitHub Flow** for daily development. Keep `main` as the sole long-lived branch. Do not adopt Git Flow or introduce develop, release, staging or production branches without an explicit user request.
- Once a baseline exists, reuse the unmerged short-lived branch for the same task. Multiple commits are allowed. Start new tasks from verified `main` using `<type>/<feature-id>-<short-description>`, e.g. `fix/f-005-http-regression`. For unnumbered work use names like `docs/git-workflow`. Before the first commit, follow section 4 of the safety policy.
- When the user requests changes to code, project documentation or approved content, the AI automatically performs both steps below without a separate commit request. Honor an explicit request to skip committing this time. Skip both steps for read-only requests.
  1. Before editing, choose the task branch and run `python3 -B tools/task.py start <branch>` to create or switch to it. Never reuse a name belonging to a different task. If the new branch lacks this tool, pause editing and explain that F-004 must first be integrated through a PR.
  2. After completing the task and updating progress, review the diff and read new files in full. Run `python3 -B tools/task.py finish <branch> "<type>(<scope>): <summary>" <file1> <file2> ...`. Supply only explicit paths for this task. No directories or wildcards. The tool commits locally after successful validation. Report the branch, commit ID, check results and remaining changes. On failure, preserve the changes, fix the problem and retry without bypassing the tool.
- Obtain separate authorization under section 7 for pushing, creating PRs, merging, tagging, publishing and deleting branches. Integrate daily work into `main` only through authorized PRs.

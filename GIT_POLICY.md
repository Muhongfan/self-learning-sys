# learning-sys Git safety policy

See [AGENTS.md](AGENTS.md#git-workflow) for daily work. These rules cover every branch, including private repositories. Section 4 covers initial setup. Section 7 governs authorization.

## 1. Preflight and branches

- After reading the project documents, run `git status` and `git branch --show-current`. Keep discussions, assessments and progress checks read-only. Do not switch branches or write to the repository.
- Distinguish task changes from existing user work. Leave unrelated edits untouched. If switching could overwrite edits, the index contains another task or ownership is unclear, pause affected operations and ask how to preserve or isolate the changes. Never stash, commit or discard them on your own.
- Once a baseline exists, reuse the unmerged short-lived branch for the same task. Start new tasks from verified `main`. Check local branches and upstreams first. If a remote exists, verify its target and fetch current refs. Update the local baseline only by safe fast-forward. Report divergence or an unverifiable remote. Never automatically run `pull --rebase`, rewrite history or guess the starting point.
- Protect `main`, `master`, `develop` and `production`. No direct commits, direct pushes or local merges into these branches. Integrate routine work into `main` only through authorized PRs. Section 4 defines the sole initial baseline exception.

## 2. Staging and commits

1. Once authorized to commit, inspect working tree changes, untracked file contents and existing staged changes. Apply the privacy and quality checks in sections 5 and 6.
2. Use `git add -- <explicit-path>`. Never stage everything, force-add or use `git commit -a`. For files with unrelated changes, stage only clearly separable task changes.
3. Before committing, run `git status`, `git diff --cached --name-status`, `git diff --cached --check` and `git diff --cached`. Review the entire index. Stop if it contains unexpected files, secrets or unreviewed binary content. Never echo sensitive values in reports.
4. Commit noninteractively with a command such as `git commit -m "fix(api): handle rejected requests"`. Use `<type>(<scope>): <imperative summary>`. Allowed types are feat, fix, docs, refactor, test and chore. Never launch an interactive editor or bypass hooks.
5. Verify the commit ID and working tree afterward. Stay on the task branch. Multiple commits per task are allowed.

## 3. Pushing and protecting history

- Before pushing, verify remote ownership, target branch, all outgoing commits and diffs. Check history for sensitive content. First push a task branch with `git push -u origin <branch-name>`. Verify its upstream before subsequent pushes. Push only the specified ref.
- Force pushes (including force-with-lease), rewriting published history, hard resets, cleaning untracked files, overwriting local changes and deleting branches require explicit authorization for the specific operation and scope in the current turn. Ordinary push approval excludes these actions. Never overwrite existing remote history or clean real learner records.
- After pushing, verify the remote commit ID and report the repository, branch, commit and check results. Disclose any verification gaps.

## 4. Initial setup

- Check the repository root, whether HEAD has a commit, remote configuration and any existing target history. Obtain approval before `git init` in an uninitialized directory. Without a baseline, do not pull or branch from a nonexistent commit. You may prepare rules and candidate files in the current workspace.
- Before the first commit, review ignore rules, candidate files and a clean copy. Only explicit authorization to create the first local baseline permits one initial commit on an unborn `main`.
- Obtain separate authorization to create a GitHub repository. Default to private. Verify owner, repository URL, visibility and an empty remote. Only explicit authorization in the current turn for the first publication of `main` permits one `git push -u origin main`. If the remote has history, stop the initial publication, check the shared baseline and integrate through a task branch and PR.
- Follow the daily workflow once the local baseline exists. The initial publication exception never covers routine commits.

## 5. Project data and privacy

- Never track `data/user_records/`, `data/projects/`, `workspace/`, root-level `migration-*`, real assignments, personal evidence, reviews, secrets, credentials, `.env*`, dependency directories, build artifacts or temporary debugging scripts. These restrictions follow content copied, renamed or moved into documentation.
- Keep teaching and lab materials local by default. Review sources, redistribution rights and personal information before adjusting [.gitignore](.gitignore) within the approved scope. Review new data directories before tracking.
- Check rules with `git check-ignore -v` and tracked paths with `git ls-files`. Ignore rules cannot remove existing tracked content or history. If exposure is possible, stop publication, report the affected scope and handle it separately.
- Back up personal data separately with encryption. Code rollbacks must preserve existing events and assignments. Verify read compatibility.

## 6. Reproducibility and quality

- Run configured lint, type checks and relevant tests before committing. For documentation-only changes check links, rule consistency and diffs. Test both ignored and retained paths for ignore changes.
- For the initial baseline and system code changes, run `python3 -B -m unittest discover -s tests -v` and `python3 -B -m engine.schema_validator` in a temporary copy. Also verify startup from a clean checkout before first publication. Use independent fixtures so validation works without real personal records. Run write tests only on temporary copies.
- Preserve `features/ → engine/ → data/` and keep total frontend static assets within 100 KB. Report existing failures, new failures and unverified items separately. Pause commits if required checks fail or cannot run. Fix and retest issues introduced here. Record unrelated issues through the project process.

## 7. AI authorization

- Discussions and assessments are read-only. For explicitly requested changes to code, project documents or approved content, the AI has standing authorization to create or reuse task branches and commit locally on completion under AGENTS.md. The user may opt out of a commit for the current request. Never monitor saves in the background, automatically include others’ work or commit directly to protected branches.
- Use `tools/task.py`. Start with a clean working tree and finish with an empty index before staging. Build the candidate snapshot in a temporary index and test in a temporary directory. Generate independent fixtures with `python3 -B -m tests.sample_data` for full validation. Check the actual commit tree against the validated tree. Skip empty commits. Never commit after a failed check. Preserve and isolate unrelated existing changes.
- The tool excludes all of `data/` and `workspace/` from automatic commits. Project documents may be committed automatically. Review teaching and lab materials separately and adjust inclusion rules first. Path and common credential checks apply only to this tool. A human or AI must still review the content.
- Pushing, opening a PR, merging a PR, creating or pushing tags, publishing a release, deleting a branch, creating a remote repository and changing visibility each require explicit authorization. One instruction may authorize several operations. Pushes and high-risk operations in section 3 require authorization in the current turn.
- Stop after the local commit. Task completion, passing tests and user acceptance never automatically trigger a push, merge or release. Tag only verified stable versions on request using `v<major>.<minor>.<patch>`. Phases, feature IDs and workflows never generate tags automatically.

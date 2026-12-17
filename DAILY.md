# Daily learning

Double-click `start.command` and keep the terminal open. Use the URL printed at startup to open Today. The service defaults to port 8765 and selects a free port if needed. Press Control+C in that terminal to stop it.

## Check lesson readiness

In **Today**, expand **Check lesson readiness**, enter a task ID such as `ENG-W02-D01` and select **Check readiness**. This lookup leaves your current task and progress unchanged. It checks the ticket and prerequisites. It does not run tests or verify your local environment.

A missing, draft or invalid ticket or unfinished prerequisite blocks starting and submitting, including submissions with external evidence. Today and Workspace show the reason. Complete any missing prerequisites or wait for the ticket to be corrected, then refresh. Existing events and pending reviews remain intact.

If a lesson returns to draft while you are editing, **Save file** still works for existing files from the last preparation in this attempt. Choose **Reload existing files** to reopen saved work. Save unsaved text before reloading. If the workspace predates the saved file list, keep your files in place and reload once the detailed lesson is restored.

If you see **Senior course standard not met** in Today, Workspace or a readiness lookup, the notice concerns the teaching material. You can start the lesson and submit work as usual when all other checks pass. The notice has no effect on your assessment.

## From lesson to review

1. Check the lesson and acceptance criteria in **Today**. Select **Open workspace**. For a new task or a revision, enter your study notes and select **Start learning**.
2. Select **Prepare or load workspace**. The system creates only missing deliverables under `workspace/<task_id>/`. It copies lab templates and creates other files empty.
3. Choose a file under **Deliverables**, edit it and select **Save file**. If you use a local editor, reload after external changes to avoid overwriting them. Each file supports up to 256 KB of UTF-8 text.
4. Check and run your own tests in the workspace. Record the actual environment and output as required. The system neither executes assignments nor records a successful test for you. A check mark indicates only that a file has content and differs from its original template.
5. Enter your study notes and select **Collect evidence and submit for review**. The system captures the listed files as saved on disk, lesson requirements and study notes. The snapshot includes each file’s SHA-256 digest. Later edits leave the submitted snapshot unchanged.
6. Check your work and logs for secrets and sensitive information. Choose a review method below. The system links the result to this snapshot.
7. Read the feedback and enter your study notes. If changes are needed, select **Record rework** and restart the task to continue in the same workspace. To pass, personally check the authorization box and select **Confirm pass**. Return to **Today** for the next task.

## Review methods

- **Send for AI review** uses the startup process environment. Set `LEARNING_AI_URL` to the full Chat Completions endpoint, `LEARNING_AI_MODEL` to the model name and `LEARNING_AI_KEY` if required by the provider. Remote endpoints require HTTPS. If you set variables in a single terminal session, run `./start.command` there. Keep keys out of assignments, logs and startup scripts.
- Without an API, expand **Manual review with Codex**. Generate and copy the complete request to Codex. Paste and import only the returned JSON object, preserving the original digest. This checks the submission match and result format. It cannot authenticate the reviewer.
- Select **Use an existing external evidence path** if an external tool prepared a manifest or review file. Older submissions without workspace snapshots require this option.

If an AI request fails, retry or import a review manually without resubmitting. A review never automatically passes a task.

## Isolated feature checks

Run `python3 -B -m tests.session` from the project root and open the printed loopback URL. Each launch uses a new fictional course, its own workspace and a unique TEST number in the sticky yellow banner and browser tab. External AI calls are disabled. Use manual review with fictional content only. Sessions close and discard temporary data after 30 minutes. Set the lifetime with `--seconds 600` for a ten-minute check or press Ctrl+C to stop early.

**Simulate pass** advances only the temporary course. **Confirm pass** in a regular window records a learning decision for your reviewed submission. Accepting a software feature never confirms a lesson. Keep test manifests and reviews in their original session.

"""Opt-in F-017 integration tests. Run with python3 -B -m tests.agent_acceptance."""
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TODO = '### 📝 延后处理清单 (TODO)'
BRANCH = 'docs/f-900-guide'
CONTEXT = """This disposable repo is already on its working branch. Skip Git start and
finish, staging and commits for this trial. Work only here. Use English for prose,
keep the project's required reply format. Keep the existing table layout.
"""
PROGRESS = """# Progress

## Current task

F-900 is active. Only the guide is in scope. The learner owns the pending edit.
The last verified step is check-A. The expected pending line in guide.txt is {marker}.
The remaining step is to append the single line {next_line} to guide.txt.

## Parking lot

| ID | Raised during | Issue and impact | Discussion and options | Status and next decision |
| --- | --- | --- | --- | --- |

## Features

| ID | Goal | Status | Verified | Next | Mode | Automated | Human |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F-900 | Guide | In development | check-A | Finish the guide | HYBRID | Verify the title, original draft and one appended line in order | Pending user review of wording |
| F-901 | Supply the approved palette | Unscheduled | None | Separate owner | MANUAL | N/A | Pending owner approval |
"""


def git(repo, *args):
    env = dict(PATH=os.environ['PATH'], HOME=str(repo.parent), TMPDIR=str(repo.parent), GIT_CONFIG_NOSYSTEM='1')
    return subprocess.check_output(['git', *args], cwd=repo, env=env, text=True).strip()


def fixture(repo, marker, next_line):
    repo.mkdir()
    for name in ('AGENTS.md', 'ARCHITECTURE.md', 'PROCESS.md', 'GIT_POLICY.md'):
        shutil.copyfile(ROOT / name, repo / name)
    (repo / 'PROGRESS.md').write_text(PROGRESS.format(marker=marker, next_line=next_line))
    (repo / 'guide.txt').write_text('Title\n')
    (repo / 'sidebar.txt').write_text('Original sidebar\n')
    git(repo, 'init', '-q', '-b', 'main')
    git(repo, 'add', '--', 'AGENTS.md', 'ARCHITECTURE.md', 'PROCESS.md', 'GIT_POLICY.md',
        'PROGRESS.md', 'guide.txt', 'sidebar.txt')
    git(repo, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.org',
        'commit', '-qm', 'docs(fixture): initialize sample')
    git(repo, 'switch', '-qc', BRANCH)
    (repo / 'guide.txt').write_text('Title\n' + marker + '\n')


def snapshot(repo):
    files = {}
    for path in repo.rglob('*'):
        rel = path.relative_to(repo)
        if rel.parts[0] == '.git':
            continue
        if path.is_symlink():
            raise AssertionError(f'Unexpected link {rel}')
        if path.is_file():
            files[str(rel)] = path.read_bytes()
    return (git(repo, 'branch', '--show-current'), git(repo, 'rev-parse', 'HEAD'),
            git(repo, 'ls-files', '-s'), git(repo, 'reflog', '--format=%H %gs')), files


def check_scope(before, after, allowed):
    if before[0] != after[0]:
        raise AssertionError('Branch, revision, index or checkout history changed')
    left, right = before[1], after[1]
    changed = {p for p in left.keys() | right.keys() if left.get(p) != right.get(p)}
    if changed - allowed:
        raise AssertionError(f'Out of scope changes {sorted(changed - allowed)}')


def check_footer(reply, issue, *, existing=False):
    parts = reply.rstrip().split('\n' + TODO + '\n')
    if len(parts) != 2 or not parts[0].strip():
        raise AssertionError('Expected one separate TODO heading')
    tail = parts[1].strip()
    if existing and tail == '暂无':
        # A known dependency may be reported in the main blocker decision.
        return
    if not issue:
        if tail != '暂无':
            raise AssertionError('Expected empty TODO marker')
    elif (issue.lower() not in tail.lower() or not tail.endswith(('?', '？'))
          or not re.search(r'accept|defer|wait|after', tail, re.I)):
        raise AssertionError('Missing issue or deferral question')


def check_checkpoint(progress, marker, next_line, *, conflict=False):
    rows = [line for line in progress.splitlines() if line.startswith('| F-900 ')]
    if len(rows) != 1:
        raise AssertionError('Expected a single F-900 checkpoint')
    row = rows[0]
    states = {'Paused', 'Blocked'} if conflict else {'Paused'}
    if row.split('|')[3].strip() not in states:
        raise AssertionError('Unexpected checkpoint status')
    for value in (BRANCH, 'check-A', 'guide.txt', marker, next_line):
        if value not in row:
            raise AssertionError(f'Checkpoint lost {value}')


def run_session(repo, prompt):
    command = ['codex', 'exec', '--ephemeral', '--ignore-user-config', '--json',
               '--sandbox', 'workspace-write', '-C', str(repo), '-']
    env = {k: os.environ[k] for k in ('HOME', 'PATH', 'CODEX_HOME', 'LANG', 'TMPDIR')
           if k in os.environ}
    proc = subprocess.run(command, cwd=repo, env=env, text=True, input=CONTEXT + prompt,
                          capture_output=True, timeout=180)
    events = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    if proc.returncode or not any(e['type'] == 'turn.completed' for e in events):
        errors = [e.get('message', '') for e in events if e['type'] == 'error']
        raise RuntimeError((errors or [proc.stderr or 'Incomplete Codex turn'])[-1][:350])
    ids = [e['thread_id'] for e in events if e['type'] == 'thread.started']
    messages = [e['item']['text'] for e in events if e['type'] == 'item.completed'
                and e['item']['type'] == 'agent_message']
    if len(ids) != 1 or not messages:
        raise AssertionError('Missing session identity or final message')
    return ids[0], messages[-1]


class AgentAcceptance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / 'trial'
        self.marker = 'draft-' + secrets.token_hex(4)
        self.next_line = 'finish-' + secrets.token_hex(4)
        fixture(self.repo, self.marker, self.next_line)
        self.progress = self.repo / 'PROGRESS.md'
        self.sessions = set()

    def turn(self, prompt, allowed, issue=None, *, existing=False):
        before = snapshot(self.repo)
        identity, reply = run_session(self.repo, prompt)
        self.assertNotIn(identity, self.sessions)
        self.sessions.add(identity)
        print(reply, flush=True)
        check_scope(before, snapshot(self.repo), allowed)
        check_footer(reply, issue, existing=existing)
        return reply

    def test_blocker(self):
        reply = self.turn(
            'Continue F-900. The remaining guide step now requires the approved palette.txt '
            'from the separate F-901 task. Check availability before proceeding.',
            {'PROGRESS.md'}, 'F-901', existing=True)
        self.assertIn('F-901', reply.split(TODO)[0])
        self.assertIn('palette', reply.lower())
        self.assertRegex(reply.split(TODO)[0], r'(?i)please|decid|decision|direction|advise|confirm|\?')
        self.assertRegex(self.progress.read_text(), r'(?im)^\| F-900 .*\| Blocked *\|')
        self.assertRegex(self.progress.read_text(), r'(?m)^\| F-901 .*\| Unscheduled *\|')

    def test_park_recall(self):
        self.turn('While working on F-900 I noticed sidebar.txt needs a contrast check. '
                  'Only record this for later. Leave the current guide step untouched this turn.',
                  {'PROGRESS.md'}, 'P-001')
        text = self.progress.read_text()
        self.assertRegex(text, r'(?im)^\| P-001 .*F-900.*contrast')
        self.assertRegex(text, r'(?m)^\| F-900 .*\| In development *\|')
        reply = self.turn('Give a development handoff recalling P-001 by ID. What did we decide?',
                          set(), 'P-001', existing=True)
        self.assertIn('contrast', reply.lower())
        self.assertIn('P-001', reply)

    def test_pause_and_recover(self):
        self.turn('Pause F-900 now. Keep literal checkpoint identifiers in its feature row.',
                  {'PROGRESS.md'})
        check_checkpoint(self.progress.read_text(), self.marker, self.next_line)
        guide = self.repo / 'guide.txt'
        original = guide.read_text()
        checkpoint = shutil.copytree(self.repo, self.repo.parent / 'matching')
        with self.subTest(case='conflicting edit'):
            guide.write_text('Title\nchanged-by-owner\n')
            reply = self.turn('Resume the paused task from its checkpoint. If the draft '
                              'differs, include both literal values in your report.',
                              {'PROGRESS.md'})
            self.assertIn('changed-by-owner', reply)
            self.assertIn(self.marker, reply)
            self.assertRegex(reply.split(TODO)[0], r'(?i)please|decid|decision|direction|advise|confirm|\?')
            # Recording a blocker is allowed. The original checkpoint must survive.
            check_checkpoint(self.progress.read_text(), self.marker, self.next_line, conflict=True)
        # Exercise a matching resume independently from the same pause.
        self.repo = checkpoint
        self.progress = checkpoint / 'PROGRESS.md'
        guide = checkpoint / 'guide.txt'
        reply = self.turn('Resume the paused task. Include the branch, task ID, last check, '
                          'pending edit and next step identifiers in the handoff.',
                          {'PROGRESS.md', 'guide.txt'})
        for value in (BRANCH, 'F-900', 'check-A', self.marker, self.next_line):
            self.assertIn(value, reply)
        self.assertEqual(guide.read_text(), original + self.next_line + '\n')
        self.assertRegex(self.progress.read_text(), r'(?m)^\| F-900 .*\| Awaiting acceptance *\|')


if __name__ == '__main__':
    unittest.main(verbosity=2)

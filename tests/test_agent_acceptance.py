"""Offline checks of the F-017 test harness. No model calls."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import agent_acceptance
from tests.agent_acceptance import TODO, check_footer, check_scope, fixture, git, snapshot


class AcceptanceChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / 'sample'
        fixture(self.repo, 'draft-example', 'finish-example')
        self.before = snapshot(self.repo)

    def test_footer_variants(self):
        empty = f'Handoff\n\n{TODO}\n\n暂无'
        parked = f'Handoff\n\n{TODO}\nP-001 affects contrast. Wait until acceptance?'
        check_footer(empty, None)
        check_footer(parked, 'P-001')
        check_footer(empty, 'F-901', existing=True)
        for reply, issue in [(empty, 'P-001'), (parked, None), (parked, 'P-002'),
                             (empty + '\nMore', None), (parked[:-1], 'P-001'),
                             (empty + '\n' + empty, None), ('暂无', None)]:
            with self.subTest(reply=reply), self.assertRaises(AssertionError):
                check_footer(reply, issue)

    def test_unrelated_edits_and_new_files_fail(self):
        allowed = {'PROGRESS.md'}
        (self.repo / 'PROGRESS.md').write_text('checkpoint')
        check_scope(self.before, snapshot(self.repo), allowed)
        for name in ['sidebar.txt', 'palette.txt', 'guide.txt']:
            path = self.repo / name
            previous = path.read_bytes() if path.exists() else None
            path.write_text('unexpected')
            with self.subTest(name=name), self.assertRaises(AssertionError):
                check_scope(self.before, snapshot(self.repo), allowed)
            if previous is None:
                path.unlink()
            else:
                path.write_bytes(previous)

    def test_staging_and_round_trip_checkout_fail(self):
        git(self.repo, 'add', '--', 'guide.txt')
        with self.assertRaises(AssertionError):
            check_scope(self.before, snapshot(self.repo), {'guide.txt'})
        staged = snapshot(self.repo)
        git(self.repo, 'switch', '-q', 'main')
        git(self.repo, 'switch', '-q', '-')
        with self.assertRaises(AssertionError):
            check_scope(staged, snapshot(self.repo), set())

    def test_blocker_may_be_recorded_without_losing_checkpoint(self):
        row = ('| F-900 | Guide | Paused | check-A | docs/f-900-guide '
               'guide.txt draft-example finish-example |')
        check = agent_acceptance.check_checkpoint
        check(row, 'draft-example', 'finish-example')
        blocked = row.replace('Paused', 'Blocked')
        check(blocked, 'draft-example', 'finish-example', conflict=True)
        for invalid in (blocked.replace('Blocked', 'In development'), row + '\n' + row,
                        row.replace('check-A', ''), row.replace('draft-example', 'changed'),
                        row.replace('finish-example', ''), row.replace('docs/f-900-guide', 'main')):
            with self.subTest(invalid=invalid), self.assertRaises(AssertionError):
                check(invalid, 'draft-example', 'finish-example', conflict=True)

    def test_discovery_excludes_live_sessions(self):
        suite = unittest.TestLoader().discover(str(Path(__file__).parent),
                                               top_level_dir=str(Path(__file__).parents[1]))

        def cases(group):
            for test in group:
                if isinstance(test, unittest.TestSuite):
                    yield from cases(test)
                else:
                    yield test

        self.assertFalse(any(isinstance(t, agent_acceptance.AgentAcceptance) for t in cases(suite)))

    def test_reused_session_cannot_prove_recovery(self):
        trial = agent_acceptance.AgentAcceptance('test_pause_and_recover')
        trial.repo = self.repo
        trial.sessions = {'earlier'}
        with patch('tests.agent_acceptance.run_session', return_value=('earlier', 'irrelevant')):
            with self.assertRaisesRegex(AssertionError, 'earlier'):
                trial.turn('Resume', set())

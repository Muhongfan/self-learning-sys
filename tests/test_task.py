"""All Git mutations here target a new temporary repository."""
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import task


class WorkflowTests(unittest.TestCase):
    name = 'docs/f-004-example'
    message = 'docs(example): update guide'

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        repo = Path(tmp.name)/'repo'
        repo.mkdir()
        os.chdir(repo)
        env = patch.dict(os.environ, {'PATH': os.environ['PATH'], 'HOME': tmp.name, 'TMPDIR': tmp.name,
                                      'GIT_CONFIG_NOSYSTEM': '1'}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        quiet = redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        task.git('init', '-q', '-b', 'main')
        task.git('config', 'user.name', 'Fixture')
        task.git('config', 'user.email', 'sample@example.org')
        Path('guide.md').write_text('initial\n')
        task.git('add', '--', 'guide.md')
        task.git('commit', '-qm', 'docs(example): add guide')
        self.base = task.git('rev-parse', 'HEAD')

    def test_reuse_and_scope(self):
        task.start(self.name)
        with patch.object(task, 'validate') as check:
            for text in ('first', 'second'):
                task.start(self.name)
                Path('guide.md').write_text(text)
                task.finish(self.name, self.message, ['guide.md'])
            task.finish(self.name, self.message, ['guide.md'])
            self.assertEqual(check.call_count, 2)
        self.assertEqual(task.git('rev-list', '--count', 'main..HEAD'), '2')
        self.assertEqual(task.git('rev-parse', 'main'), self.base)
        task.start('fix/other')
        self.assertEqual(task.git('rev-parse', 'HEAD'), self.base)

    def test_guardrails(self):
        with self.assertRaises(SystemExit):
            task.finish('main', self.message, ['guide.md'])
        task.start(self.name)
        for path in ('data/user_records/x', 'workspace/a', '.env.local', 'a.pem', '../x', '.'):
            with self.assertRaises(SystemExit):
                task.finish(self.name, self.message, [path])
        Path('guide.md').write_text('token = "' + 'x'*22 + '"')
        with self.assertRaises(SystemExit):
            task.finish(self.name, self.message, ['guide.md'])
        Path('guide.md').write_text('changed')
        with self.assertRaises(SystemExit):
            task.start('fix/other')
        with patch.object(task, 'validate', side_effect=subprocess.CalledProcessError(1, 'test')):
            with self.assertRaises(subprocess.CalledProcessError):
                task.finish(self.name, self.message, ['guide.md'])
        self.assertEqual(task.git('diff', '--cached'), '')
        task.git('add', '--', 'guide.md')
        staged = task.git('write-tree')
        with self.assertRaises(SystemExit):
            task.finish(self.name, self.message, ['guide.md'])
        self.assertEqual(task.git('write-tree'), staged)
        self.assertEqual(task.git('rev-parse', 'HEAD'), self.base)

"""Local task boundaries for the project agent. Never publishes or merges."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

TYPES = r'(?:feat|fix|docs|refactor|test|chore)'
SECRET = re.compile(
    r'-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-)[\w-]{16,}'
    r'|AKIA[A-Z0-9]{16}|https?://[^/\s:@]+:[^/\s@]+@'
    r'|(?i:\b(?:[\w]*api[_-]?key|password|secret|access_token|token)\b["\x27]?\s*[:=]\s*["\x27][^"\x27\n]{6,}["\x27])'
)


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def git(*args, env=None):
    return subprocess.check_output(['git', '--literal-pathspecs', *args], env=env).decode().rstrip('\n')


def branch():
    return git('branch', '--show-current')


def preflight(name):
    require(Path.cwd() == Path(git('rev-parse', '--show-toplevel')).resolve(), 'Run this command from the project root')
    require(re.fullmatch(TYPES + r'/[a-z0-9]+(?:-[a-z0-9]+)*', name), 'Invalid task branch name')
    require(branch() and not os.getenv('GIT_INDEX_FILE'), 'Use a standard working tree and a local branch')
    for marker in ('MERGE_HEAD', 'REBASE_HEAD', 'rebase-apply', 'rebase-merge',
                   'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'sequencer'):
        require(not Path(git('rev-parse', '--git-path', marker)).exists(), 'Finish the current Git operation first')
    require(not git('diff', '--cached', '--name-only'), 'Existing staged changes left untouched')


def start(name):
    preflight(name)
    require(not git('status', '--porcelain'), 'Check who owns the pending changes first')
    main = git('rev-parse', 'refs/heads/main')
    if git('remote'):
        require('origin' in git('remote').splitlines(), 'Verify the remote first')
        git('fetch', 'origin', 'refs/heads/main')
        require(main == git('rev-parse', 'FETCH_HEAD'), 'Local and remote main differ. Check and synchronize them first')
    if git('branch', '--list', name):
        tip = git('rev-parse', 'refs/heads/' + name)
        require(tip == main or git('rev-list', '-1', main + '..' + tip), 'Task already merged. Start a new branch')
        git('switch', '--no-guess', name)
    else:
        if Path('tools/task.py').exists():
            require(git('ls-tree', '--name-only', main, '--', 'tools/task.py'),
                    'main lacks the task tool. First merge the PR for F-004')
        git('switch', '--no-track', '-c', name, 'refs/heads/main')
    print(branch())


def inspect_file(name, content):
    path = Path(name)
    parts = [part.lower() for part in path.parts]
    require(parts and not path.is_absolute() and '..' not in parts and name == path.as_posix()
            and parts[0] not in ('data', 'workspace', '.git')
            and not parts[0].startswith('migration-')
            and not any(p.startswith('.env') or p in {
                'node_modules', 'build', 'dist', '.venv', '__pycache__', 'credentials.json',
                'id_rsa', 'id_ed25519', '.netrc', '.npmrc'} for p in parts)
            and not parts[-1].endswith(('.pem', '.key', '.p12', '.pfx', '.pyc', '.log', '.tmp')),
            'Cannot automatically commit this path')
    require('\0' not in content and not SECRET.search(content), f'Possible credential or binary file. Refusing to commit {name}')


def validate(folder):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('GIT_', 'LEARNING_AI_', 'PYTHONPATH'))}
    for args in (['-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                 ['-m', 'tests.sample_data'], ['-m', 'engine.schema_validator']):
        subprocess.run([sys.executable, '-B', *args], cwd=folder, env=env, check=True)


def finish(name, message, paths):
    preflight(name)
    require(branch() == name, 'The current branch does not match the task')
    require(re.fullmatch(TYPES + r'\([a-z0-9_-]+\): \S[^\n]*', message)
            and not SECRET.search(message), 'Check the commit summary')
    head = git('rev-parse', 'HEAD')
    for item in paths:
        inspect_file(item, '')
        path = Path(item)
        require(not path.is_dir() and not any(p.is_symlink() for p in (path, *path.parents)),
                'Specify individual regular files only')
        if path.exists():
            require(path.is_file(), 'Special files are prohibited')
            inspect_file(item, path.read_text(encoding='utf-8'))

    # Build and test the exact candidate tree without touching the real index.
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp)/'index'))
        git('read-tree', head, env=env)
        git('add', '--', *paths, env=env)
        changed = git('diff', '--cached', '--name-only', '--no-renames', '-z', env=env)
        if not changed:
            print('No changes. Skipping commit')
            return
        require(set(changed.rstrip('\0').split('\0')) <= set(paths), 'Unexpected changes detected')
        tree = git('write-tree', env=env)
        folder = Path(tmp)/'checkout'
        folder.mkdir()
        git('checkout-index', '--all', '--prefix=' + str(folder) + '/', env=env)
        for item in git('ls-files', '-z', env=env).rstrip('\0').split('\0'):
            file = folder/item
            require(not file.is_symlink() and file.is_file(), 'Links and submodules are unsupported')
            inspect_file(item, file.read_text(encoding='utf-8'))
        git('diff', '--cached', '--check', env=env)
        validate(folder)

    preflight(name)
    require(branch() == name and git('rev-parse', 'HEAD') == head, 'Branch or HEAD changed during validation')
    git('add', '--', *paths)
    require(git('write-tree') == tree, 'Files changed during validation. Check the staging area')
    print(git('status'))
    print(git('diff', '--cached', '--name-status'))
    git('diff', '--cached', '--check')
    git('diff', '--cached')
    require(git('write-tree') == tree and branch() == name and git('rev-parse', 'HEAD') == head,
            'Repository state changed before commit. Stopping')
    print(git('commit', '-m', message))
    require(git('rev-parse', 'HEAD^{tree}') == tree, 'The committed tree differs from the validated tree. Check the hooks')
    print(branch(), git('rev-parse', '--short', 'HEAD'), git('status', '--short'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('start').add_argument('branch')
    end = sub.add_parser('finish')
    end.add_argument('branch')
    end.add_argument('message')
    end.add_argument('paths', nargs='+')
    args = parser.parse_args()
    if args.command == 'start':
        start(args.branch)
    else:
        finish(args.branch, args.message, args.paths)

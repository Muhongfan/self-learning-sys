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
    require(Path.cwd() == Path(git('rev-parse', '--show-toplevel')).resolve(), '请在项目根目录运行')
    require(re.fullmatch(TYPES + r'/[a-z0-9]+(?:-[a-z0-9]+)*', name), '任务分支名称无效')
    require(branch() and not os.getenv('GIT_INDEX_FILE'), '需要常规工作区和本地分支')
    for marker in ('MERGE_HEAD', 'REBASE_HEAD', 'rebase-apply', 'rebase-merge',
                   'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'sequencer'):
        require(not Path(git('rev-parse', '--git-path', marker)).exists(), '请先处理进行中的 Git 操作')
    require(not git('diff', '--cached', '--name-only'), '已有暂存内容，保留原状')


def start(name):
    preflight(name)
    require(not git('status', '--porcelain'), '有未处理改动，先核对归属')
    main = git('rev-parse', 'refs/heads/main')
    if git('remote'):
        require('origin' in git('remote').splitlines(), '先核实远端')
        git('fetch', 'origin', 'refs/heads/main')
        require(main == git('rev-parse', 'FETCH_HEAD'), '本地 main 与远端不同，请先核对并同步')
    if git('branch', '--list', name):
        tip = git('rev-parse', 'refs/heads/' + name)
        require(tip == main or git('rev-list', '-1', main + '..' + tip), '任务已合入，请另起分支')
        git('switch', '--no-guess', name)
    else:
        if Path('tools/task.py').exists():
            require(git('ls-tree', '--name-only', main, '--', 'tools/task.py'),
                    'main 尚未包含任务工具，需先通过 PR 集成 F-004')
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
            '禁止自动提交此路径')
    require('\0' not in content and not SECRET.search(content), f'疑似凭据或二进制文件，停止提交 {name}')


def validate(folder):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('GIT_', 'LEARNING_AI_', 'PYTHONPATH'))}
    for args in (['-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                 ['-m', 'tests.sample_data'], ['-m', 'engine.schema_validator']):
        subprocess.run([sys.executable, '-B', *args], cwd=folder, env=env, check=True)


def finish(name, message, paths):
    preflight(name)
    require(branch() == name, '当前分支与任务不符')
    require(re.fullmatch(TYPES + r'\([a-z0-9_-]+\): \S[^\n]*', message)
            and not SECRET.search(message), '请检查提交摘要')
    head = git('rev-parse', 'HEAD')
    for item in paths:
        inspect_file(item, '')
        path = Path(item)
        require(not path.is_dir() and not any(p.is_symlink() for p in (path, *path.parents)),
                '只允许明确的普通文件路径')
        if path.exists():
            require(path.is_file(), '禁止特殊文件')
            inspect_file(item, path.read_text(encoding='utf-8'))

    # Build and test the exact candidate tree without touching the real index.
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp)/'index'))
        git('read-tree', head, env=env)
        git('add', '--', *paths, env=env)
        changed = git('diff', '--cached', '--name-only', '--no-renames', '-z', env=env)
        if not changed:
            print('无变更，跳过提交')
            return
        require(set(changed.rstrip('\0').split('\0')) <= set(paths), '存在额外变更')
        tree = git('write-tree', env=env)
        folder = Path(tmp)/'checkout'
        folder.mkdir()
        git('checkout-index', '--all', '--prefix=' + str(folder) + '/', env=env)
        for item in git('ls-files', '-z', env=env).rstrip('\0').split('\0'):
            file = folder/item
            require(not file.is_symlink() and file.is_file(), '不支持链接或子模块')
            inspect_file(item, file.read_text(encoding='utf-8'))
        git('diff', '--cached', '--check', env=env)
        validate(folder)

    preflight(name)
    require(branch() == name and git('rev-parse', 'HEAD') == head, '验证期间分支或 HEAD 已改变')
    git('add', '--', *paths)
    require(git('write-tree') == tree, '验证期间文件已改变，请检查暂存区')
    print(git('status'))
    print(git('diff', '--cached', '--name-status'))
    git('diff', '--cached', '--check')
    git('diff', '--cached')
    require(git('write-tree') == tree and branch() == name and git('rev-parse', 'HEAD') == head,
            '提交前状态改变，已停止')
    print(git('commit', '-m', message))
    require(git('rev-parse', 'HEAD^{tree}') == tree, '提交树与验证结果不同，请检查钩子')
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

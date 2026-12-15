"""Full audit CLI."""
import json
from pathlib import Path
import sys

from . import CURRENT, LOG, PLAN, REGISTRY, ROOT, STATE, V2, V3, WORK, courses, decode, scan
from .contracts import require
from engine.state_engine.replay import events


def validate(root, manifest=None):
    docs, hashes = scan(root)
    if manifest is not None:
        for entry in manifest['files']:
            key = entry['target']
            require(hashes.get(key) == entry['sha256'], key, 'copy digest mismatch')
        require(set(hashes) == {f['target'] for f in manifest['files']} | set(manifest['existing']),
                'data', 'inventory changed')
        for key, digest in manifest['existing'].items():
            require(hashes[key] == digest, key, 'pre-existing file changed')
    if manifest is not None:
        require(not manifest['missing'], 'migration', f"missing sources: {manifest['missing']}")
    for prefix in (V2, V3, 'labs/', 'projects/historical/', 'projects/portfolio/',
                   'projects/evidence-assets/', STATE, 'user_records/evidence/', 'user_records/evidence-v3/'):
        require(any(k.startswith(prefix) for k in hashes), prefix, 'missing data')
    for key in (PLAN, WORK, REGISTRY, CURRENT, LOG):
        require(key in docs, key, 'missing file')
    return dict(files=len(hashes), json_files=len(docs), **courses(docs, hashes), **events(docs, hashes))


if __name__ == '__main__':
    try:
        manifest = decode(Path(sys.argv[1]).read_bytes(), sys.argv[1]) if len(sys.argv)>1 else None
        result = validate(ROOT/'data', manifest)
        print(json.dumps(result, indent=2))
        print('\033[32mPASS\033[0m schema_validator')
    except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
        sys.exit(f'FAIL {exc}')

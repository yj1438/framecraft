"""Compare the shared framework against a Git commit; never overwrite local files."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# This is the shared baseline contract. Publication wrappers and personal productions
# are deliberately outside it; new framework files under these directories are covered.
SHARED_PATHS = ('src/framecraft', 'scripts', 'tests', 'templates', '.agents/skills/framecraft-video',
                'toolkits', '.gitmodules', '.python-version', 'package.json', 'package-lock.json',
                'pyproject.toml', 'uv.lock', 'docs/ARCHITECTURE.md', 'docs/ASSETS.md',
                'docs/ENVIRONMENT.md', 'docs/PROJECTS.md', 'docs/QUALITY.md',
                'docs/TOOLKITS.md', 'docs/WORKFLOW.md', 'docs/PUBLISHING.md')


def git(*args, cwd=None):
    return subprocess.check_output(['git', *args], cwd=cwd or ROOT).decode('utf-8').strip()


def compare(reference):
    commit = git('rev-parse', '--verify', '--end-of-options', reference+'^{commit}')
    expected = {}
    for row in git('ls-tree', '-r', '-z', commit, '--', *SHARED_PATHS).split('\0'):
        if row:
            meta, name = row.split('\t', 1)
            mode, kind, oid = meta.split()
            expected[name] = (mode, oid)
    if not expected:
        raise ValueError('Reference contains no shared framework files')
    actual = {}
    for row in git('ls-files', '--stage', '-z', '--', *SHARED_PATHS).split('\0'):
        if row:
            meta, name = row.split('\t', 1)
            mode, oid, stage = meta.split()
            if stage != '0':
                raise ValueError('Resolve unmerged framework file: '+name)
            actual[name] = (mode, oid)
    for name in git('ls-files', '--others', '--exclude-standard', '-z', '--', *SHARED_PATHS).split('\0'):
        if name:
            actual[name] = ('100644', '')
    differences = []
    for name in sorted(expected.keys() | actual.keys()):
        if name not in expected:
            differences.append({'path':name, 'status':'extra local framework file'})
            continue
        if name not in actual:
            differences.append({'path':name, 'status':'missing local framework file'})
            continue
        mode, oid = actual[name]
        path = ROOT/name
        if mode == '160000':
            if (path/'.git').exists():
                oid = git('rev-parse', 'HEAD', cwd=path)
                if git('status', '--porcelain', '--untracked-files=no', cwd=path):
                    differences.append({'path':name, 'status':'modified upstream checkout'})
        elif path.is_file():
            oid = git('hash-object', '--path='+name, '--', name)
        else:
            differences.append({'path':name, 'status':'missing working file'})
            continue
        if (mode, oid) != expected[name]:
            differences.append({'path':name, 'status':'different framework version/content'})
    return {'ok':not differences, 'reference':commit, 'checked_files':len(expected),
            'differences':differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--against', default='main', help='Commit/ref of the agreed framework baseline')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        report = compare(args.against)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif report['ok']:
        print(f"Framework aligned: {report['checked_files']} shared entries against {report['reference'][:12]}")
    else:
        for item in report['differences']:
            print(item['status']+': '+item['path'])
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

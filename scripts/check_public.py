"""Read-only preflight for the public index and the history reachable from main."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = {'.gitattributes', '.gitignore', '.gitmodules', '.ignore', '.python-version',
              'AGENTS.md', 'CLAUDE.md', 'README.md', 'LICENSE', 'THIRD_PARTY_NOTICES.md',
              'framecraft.json', 'package.json', 'package-lock.json', 'pyproject.toml', 'uv.lock'}
DIRECTORIES = {'.agents', '.github', 'docs', 'scripts', 'src', 'templates', 'tests', 'toolkits'}
TEXT = {'.py', '.js', '.md', '.txt', '.json', '.toml', '.lock', '.yml', '.yaml', '.html', '.sh'}
TOKEN = re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{35,}|sk-(?:proj-)?[A-Za-z0-9_-]{30,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)')
MAX_BLOB_BYTES = 10*1024*1024


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def main():
    errors = set()
    blobs = {}
    modules = set(re.findall(r'^\s*path\s*=\s*(.+)$',
                            (ROOT/'.gitmodules').read_text(encoding='utf-8'), re.M))

    def inspect(path, mode, oid, size):
        parts = Path(path).parts
        if not parts:
            return
        if (len(parts) == 1 and path not in ROOT_FILES) or (len(parts) > 1 and parts[0] not in DIRECTORIES):
            errors.add('Outside public scope: '+path)
        if any(p in {'videos', 'archive', '.cache', 'node_modules', '.venv', '.hyperframes',
                     '.thumbnails', '.waveform-cache', '__pycache__'} for p in parts):
            errors.add('Personal/generated content: '+path)
        name = parts[-1].lower()
        if (name.startswith('.env') and name != '.env.example') or name in {'credentials', 'cookies.txt', 'id_rsa', 'id_ed25519'}:
            errors.add('Credential filename: '+path)
        if path.startswith('toolkits/') and path != 'toolkits/registry.json':
            if path not in modules or mode != '160000':
                errors.add('Toolkits must remain submodule pointers: '+path)
        if size > MAX_BLOB_BYTES:
            errors.add('Large public Git blob (>10 MiB): '+path)
        if mode != '160000' and Path(path).suffix.lower() in TEXT and size <= MAX_BLOB_BYTES:
            blobs[oid] = path

    rows = git('ls-files', '--stage', '-z').decode('utf-8').split('\0')
    staged = 0
    for row in rows:
        if not row:
            continue
        meta, path = row.split('\t', 1)
        mode, oid, stage = meta.split()
        if stage != '0':
            errors.add('Unmerged index entry: '+path)
        size = 0 if mode == '160000' else int(git('cat-file', '-s', oid))
        inspect(path, mode, oid, size)
        staged += 1
    if not staged:
        errors.add('No staged/tracked public files to inspect')

    exists = subprocess.run(['git', 'rev-parse', '--verify', 'refs/heads/main'], cwd=ROOT,
                            capture_output=True).returncode == 0
    if exists:
        objects = git('rev-list', '--objects', 'main')
        metadata = subprocess.check_output(
            ['git', 'cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize) %(rest)'],
            cwd=ROOT, input=objects).decode('utf-8')
        for row in metadata.splitlines():
            oid, kind, size, *rest = row.split(' ', 3)
            if kind == 'blob' and rest:
                # Non-pointer objects are files; mode is only relevant to submodule checks.
                inspect(rest[0], '100644', oid, int(size))
    for oid, path in blobs.items():
        if TOKEN.search(git('cat-file', 'blob', oid)):
            errors.add('Possible token/private key (value suppressed): '+path)
    if errors:
        print('\n'.join(sorted(errors)), file=sys.stderr)
        return 1
    print(f'Public scope checks passed: {staged} index entries; main history checked={exists}.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

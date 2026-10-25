"""Read-only toolkit status and per-production provenance."""
import os
import subprocess
from .environment import ROOT
from .project import load


def git(*args, cwd=ROOT):
    env = {**os.environ, 'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1'}
    return subprocess.check_output(['git', *args], cwd=cwd, text=True, encoding='utf-8', env=env).strip()


def status(names=None):
    registry = load(ROOT / 'toolkits/registry.json')
    result = {}
    for name in names or registry:
        if name not in registry:
            raise ValueError('Unknown toolkit: ' + name)
        record = dict(registry[name])
        path = ROOT / 'toolkits' / name
        record['initialized'] = (path / '.git').exists()
        if record['initialized']:
            record['head'] = git('rev-parse', 'HEAD', cwd=path)
            record['modified'] = bool(git('status', '--porcelain', '--untracked-files=no', cwd=path))
        result[name] = record
    return result


def prepare_local_compatibility():
    """Known pinned-upstream LFS fixture issue; only submodule-local metadata."""
    path=ROOT/'toolkits/hyperframes'
    if not (path/'.git').exists():return
    head=git('rev-parse','HEAD',cwd=path)
    filename=path/git('rev-parse','--git-path','info/attributes',cwd=path)
    filename=filename.resolve()
    marker='# FrameCraft pinned HyperFrames LFS fixture compatibility\n'
    rule='packages/producer/tests/**/output/compiled.html -filter\n'
    text=filename.read_text(encoding='utf-8') if filename.exists() else ''
    # Preserve unrelated user rules and remove our rule if this commit is updated.
    text=text.replace(marker+rule,'')
    if head=='834e90a779ee3b558cbcfef277e0ddb0fca02338' and rule.strip() not in text:
        text+='\n'+marker+rule
    filename.parent.mkdir(parents=True,exist_ok=True)
    filename.write_text(text,encoding='utf-8')

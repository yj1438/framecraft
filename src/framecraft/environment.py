"""Local paths and environment; no global configuration is changed."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HF = ROOT / 'node_modules/hyperframes/bin/hyperframes.mjs'
ENGINE = ROOT / 'toolkits/huashu-art-motion/scripts/engine'


def configure():
    os.environ['PLAYWRIGHT_BROWSERS_PATH'] = str(ROOT / '.cache/ms-playwright')
    os.environ['HYPERFRAMES_NO_TELEMETRY'] = '1'
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['PYTHONPATH'] = str(ROOT / 'src') + os.pathsep + os.environ.get('PYTHONPATH', '')


def browser_path():
    configure()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = Path(playwright.chromium.executable_path)
    if not browser.is_file():
        raise RuntimeError('Project Chromium missing. Run npm run setup.')
    revision = next(part.removeprefix('chromium-') for part in browser.parts if part.startswith('chromium-'))
    name = 'chrome-headless-shell.exe' if os.name == 'nt' else 'chrome-headless-shell'
    directory = ROOT / '.cache/ms-playwright' / f'chromium_headless_shell-{revision}'
    shell = next((path for path in directory.rglob(name) if path.is_file()), None)
    if shell is None:
        raise RuntimeError('Project headless shell missing. Run npm run setup.')
    return shell


def configure_browser():
    configure()
    os.environ['HYPERFRAMES_BROWSER_PATH'] = str(browser_path())


def doctor(toolkits=()):
    configure()
    paths = {}
    for binary in ('node', 'uv', 'ffmpeg', 'ffprobe'):
        paths[binary] = shutil.which(binary)
        if not paths[binary]:
            raise RuntimeError(f'{binary} missing from PATH')
    node = subprocess.check_output(['node', '--version'], text=True).strip()
    if int(node.lstrip('v').split('.')[0]) < 22:
        raise RuntimeError('Node.js 22+ required')
    if not HF.is_file() or json.loads((HF.parents[1] / 'package.json').read_text(encoding='utf-8'))['version'] != '0.8.170':
        raise RuntimeError('Pinned HyperFrames missing. Run npm ci.')
    configure_browser()
    for name in toolkits:
        if name == 'hyperframes':
            continue  # Runtime is the pinned npm package; upstream skill checkout is optional.
        if not (ROOT / 'toolkits' / name / '.git').exists():
            raise RuntimeError(f'Submodule {name} missing. Run git submodule update --init toolkits/{name}')
    if 'huashu-art-motion' in toolkits:
        for name in ('render.py', 'clip.html', 'clips/y3_whiteboard.js', 'lib/fonts/OFL.txt'):
            if not (ENGINE / name).is_file():
                raise RuntimeError(f'Engine resource missing: {name}')
    report = {'node': node, 'python': sys.version.split()[0], 'hyperframes': '0.8.170', 'browser': str(browser_path()), 'system_tools': paths, 'toolkits_checked': list(toolkits)}
    print('Environment OK: Node', node, '/ Python', report['python'], '/ HyperFrames 0.8.170', flush=True)
    return report

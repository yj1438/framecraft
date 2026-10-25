"""Validate local links and project-root file references in maintained docs."""
import re
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


class DocsTest(unittest.TestCase):
    def test_local_documentation_links_resolve(self):
        modules = re.findall(r'^\s*path\s*=\s*(.+)$', (ROOT/'.gitmodules').read_text(encoding='utf-8'), re.M)
        def uninitialized_source(target):
            return any(target.startswith(module+'/') and not (ROOT/module/'.git').exists()
                       for module in modules)
        files = [ROOT/'README.md', ROOT/'AGENTS.md', ROOT/'CLAUDE.md']
        for pattern in ('docs/**/*.md', '.agents/skills/**/*.md', 'videos/*/README.md', 'videos/*/docs/*.md'):
            files.extend(ROOT.glob(pattern))
        errors = []
        for path in files:
            content = path.read_text(encoding='utf-8')
            for match in re.finditer(r'!?\[[^\]]*\]\(([^)\n]+)\)', content):
                target = match.group(1).strip().strip('<>')
                if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', target) or target.startswith('#'):
                    continue
                target = unquote(target.split('#')[0])
                if '..' in Path(target).parts:
                    errors.append(f'{path.relative_to(ROOT)}: use a project-root reference instead of {target}')
                if target and not (path.parent/target).exists():
                    line = content[:match.start()].count('\n') + 1
                    errors.append(f'{path.relative_to(ROOT)}:{line}: {target}')
            dated_record = re.search(r'docs[\\/]requirements[\\/]\d{4}-', path.relative_to(ROOT).as_posix())
            for match in re.finditer(r'`((?:docs|videos|\.agents|toolkits)/[^`\n]*)`', content):
                if dated_record:
                    continue  # Dated iteration records describe the tree at their own date.
                target = match.group(1)
                if any(marker in target for marker in ('<', '>', '*', '...')):
                    continue  # Parameterized examples are not concrete file references.
                target = unquote(target.split('#')[0])
                if not (ROOT/target).exists() and not uninitialized_source(target):
                    line = content[:match.start()].count('\n') + 1
                    errors.append(f'{path.relative_to(ROOT)}:{line}: missing root reference {target}')
        self.assertEqual(errors, [], '\n'.join(errors))

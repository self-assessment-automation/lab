# SPDX-License-Identifier: Apache-2.0
"""Fail if a relative Markdown link points to a file that does not exist."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r'\]\(([^)\s]+)\)')
missing = []
for md in sorted(ROOT.rglob('*.md')):
    if '.git' in md.parts:
        continue
    for target in LINK.findall(md.read_text()):
        if re.match(r'^[a-z]+:', target) or target.startswith('#'):
            continue
        path = (md.parent / target.split('#')[0]).resolve()
        if not path.exists():
            missing.append(f'{md.relative_to(ROOT)}: {target}')
print('\n'.join(missing) or 'All relative links resolve')
sys.exit(1 if missing else 0)

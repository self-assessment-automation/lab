# SPDX-License-Identifier: Apache-2.0
"""Summarize the latest signed evaluation stored on a sample's evidence branch.

  python3 scripts/show_summary.py [--ref origin/evidence]

Run in a clone of the sample project, such as selfcert-example. Reads
readiness.json of the newest record under records/supply/ on the evidence
branch, the record whose signatures and digests verify_evidence.py checks,
and prints its results by standard, the items still to be reviewed and the
declaration status. Nothing is computed anew.
"""
import argparse
import json
import subprocess
import sys

STANDARDS = {'5230': 'ISO/IEC 5230', '18974': 'ISO/IEC 18974'}


def git(*args):
    return subprocess.run(['git', *args], check=True, capture_output=True, text=True).stdout


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--ref', default='origin/evidence')
    args = parser.parse_args(argv)
    records = sorted(git('ls-tree', '-d', '--name-only', f'{args.ref}:records/supply').split())
    if not records:
        print(f'No records under records/supply on {args.ref}')
        return 1
    latest = records[-1]
    readiness = json.loads(git('show', f'{args.ref}:records/supply/{latest}/readiness.json'))
    commit = latest.rsplit('-', 1)[-1][:7]
    print(f"Latest signed evaluation of main at {commit} ({readiness.get('asOf', '')})")
    for key, name in STANDARDS.items():
        counts = readiness.get('coverage', {}).get(key, {})
        shown = '  '.join(f'{counts[r]} {r}' for r in ('Passed', 'Needs Review', 'Unknown', 'Failed') if counts.get(r))
        print(f'  {name:<15}{shown}')
    pending = [x for x in readiness.get('checklist', []) if x.get('result', x.get('status')) != 'Passed']
    if pending:
        names = ', '.join(f"{x['id']} {x.get('summary', '')}".strip() for x in pending[:4])
        print(f'  Needs review: {names}')
    print(f"  Declaration: {readiness.get('status', 'unknown')}")
    return 0


if __name__ == '__main__':
    sys.exit(main())

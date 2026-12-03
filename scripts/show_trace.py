# SPDX-License-Identifier: Apache-2.0
"""Show how one checklist item is traced through the Gemara documents.

  python3 scripts/show_trace.py OC-5230-01 [evaluation-log]

Run in a project's directory after the kit's evaluation and its Policy and
review exports. Prints, for the item, the assessment plan of the Policy
(L3), the maintainer's entry in the review log (L5), and the entry of the
checklist Evaluation Log (L5) that refers to both. The evaluation log is
output/gemara-checklist-evaluation.json unless another is given, such as
the Privateer plugin's.
"""
import json
import sys
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


def entry(log, item):
    return next((e for e in log.get('evaluations', []) if e['control']['entry-id'] == item), None)


def main(argv):
    if not argv or argv[0].startswith('-'):
        print(__doc__)
        return 2
    item = argv[0]
    log_path = Path(argv[1] if len(argv) > 1 else 'output/gemara-checklist-evaluation.json')
    out = Path('output')
    log = read(log_path)
    e = entry(log, item)
    if e is None:
        print(f'{item} is not in {log_path}')
        return 1
    a = e['assessment-logs'][0]
    print(f'{log_path.name}: {item} {e["result"]}')
    print(f'  rules run: {", ".join(a.get("steps", []))}')
    plan = a.get('plan')
    if plan:
        policy = read(out / 'gemara-policy.json')
        p = next(p for p in policy['adherence']['assessment-plans'] if p['id'] == plan['entry-id'])
        age = {x['id']: x['accepted-values'] for x in p.get('parameters', [])}
        print(f'  plan {plan["reference-id"]} / {plan["entry-id"]} (L3 Policy):')
        print(f'    method {p["evaluation-methods"][0]["id"]}, parameters {json.dumps(age)}')
        print(f'    {p["evidence-requirements"]}')
    for ev in a.get('evidence', []):
        src = ev.get('source', {})
        ref = src.get('reference-id', '')
        print(f'  evidence {ev["id"]} ({ev["type"]}) -> {ref} / {src.get("entry-id") or src.get("coordinate")}')
        reviews = sorted(out.glob('gemara-reviews-*.json'))
        review = next((r for r in map(read, reviews) if r['metadata']['id'] == ref), None)
        if review:
            r = entry(review, src['entry-id'])
            print(f'    review log (L5): {r["result"]}, "{r["message"]}"')
            for f in r['assessment-logs'][0].get('evidence', []):
                print(f'      reviewed {f["source"]["coordinate"]} {f["source"]["digest"]}')
    if not plan and not a.get('evidence'):
        print('  no plan or evidence recorded for this entry')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

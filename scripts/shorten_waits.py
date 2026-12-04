# SPDX-License-Identifier: Apache-2.0
"""Shorten long waits in an asciinema recording, and keep the planned pauses.

  python3 scripts/shorten_waits.py demo.cast demo-short.cast [--over 10] [--to 2]

A gap of more than --over seconds between two outputs, such as waiting for
the signature check or for `go install`, becomes --to seconds. Shorter
gaps, among them the pauses that the typed pace leaves to read a step, stay
as recorded. The output is unchanged otherwise. The header loses any
idle_time_limit, so that players do not shorten the planned pauses again.
Reads asciicast v2 (absolute times) and v3 (intervals).
"""
import argparse
import json
import sys
from pathlib import Path


def shorten(lines, over, to):
    header = json.loads(lines[0])
    header.pop('idle_time_limit', None)
    events = [json.loads(line) for line in lines[1:] if line.strip()]
    v3 = header.get('version') == 3
    out, shortened, previous, shift = [], [], 0.0, 0.0
    for e in events:
        gap = e[0] if v3 else e[0] - previous
        if not v3:
            previous = e[0]
        if gap > over:
            shortened.append(round(gap, 1))
            if v3:
                e[0] = to
            else:
                shift += gap - to
        if not v3:
            e[0] = round(e[0] - shift, 6)
        out.append(e)
    return header, out, shortened


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--over', type=float, default=10.0, help='shorten gaps longer than this (seconds)')
    parser.add_argument('--to', type=float, default=2.0, help='length of a shortened gap (seconds)')
    args = parser.parse_args(argv)
    header, events, shortened = shorten(args.source.read_text().splitlines(), args.over, args.to)
    with args.target.open('w') as f:
        f.write(json.dumps(header) + '\n')
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + '\n')
    total = sum(e[0] for e in events) if header.get('version') == 3 else (events[-1][0] if events else 0)
    print(f'shortened {len(shortened)} waits {shortened} to {args.to} s; length {total:.0f} s')
    return 0


if __name__ == '__main__':
    sys.exit(main())

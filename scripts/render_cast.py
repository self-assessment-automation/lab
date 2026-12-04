# SPDX-License-Identifier: Apache-2.0
"""Render an asciinema recording of the demonstration to an MP4 video.

  python3 scripts/render_cast.py demo-short.cast demo.mp4 [--size 1920x1080] [--font-size 30]
      [--cols 100 --rows 28] [--from-first-clear]

Needs Pillow, ffmpeg and a monospace font (DejaVu Sans Mono by default).
The terminal emulation covers what scripts/demo.sh and the commands it runs
print: text, carriage returns and line feeds, automatic wrapping and
scrolling, clearing the screen or a line, and the colours and weights of
SGR codes. Other escape sequences are ignored. Each change of the screen
becomes a frame shown until the next change, at the recorded times.

--cols and --rows render on a screen of that size instead of the recorded
one. The demonstration's output does not depend on the terminal width, so a
recording made in a wider terminal wraps as it would have at 100x28.
--from-first-clear starts the video at the first clearing of the screen,
leaving out what was printed before the opening card, such as the note on
the terminal size.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# A dark theme with high contrast for projectors.
BG = (24, 24, 27)
FG = (236, 236, 236)
DIM = (150, 150, 158)
PALETTE = {30: (60, 60, 60), 31: (240, 98, 98), 32: (130, 220, 110), 33: (230, 200, 90),
           34: (110, 160, 250), 35: (210, 130, 230), 36: (110, 210, 230), 37: (236, 236, 236)}
CSI = re.compile(r'\x1b\[([?0-9;]*)([A-Za-z@])')
FONTS = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono{}.ttf'


class Screen:
    def __init__(self, cols, rows):
        self.cols, self.rows = cols, rows
        self.clear()
        self.attr = (FG, False, False)   # colour, bold, dim
        self.pending_wrap = False

    def clear(self):
        self.cells = [[(' ', (FG, False, False)) for _ in range(self.cols)] for _ in range(self.rows)]
        self.x = self.y = 0

    def newline(self):
        self.y += 1
        if self.y == self.rows:
            self.cells.pop(0)
            self.cells.append([(' ', (FG, False, False)) for _ in range(self.cols)])
            self.y = self.rows - 1

    def put(self, ch):
        if self.pending_wrap:
            self.x = 0
            self.newline()
            self.pending_wrap = False
        self.cells[self.y][self.x] = (ch, self.attr)
        if self.x == self.cols - 1:
            self.pending_wrap = True
        else:
            self.x += 1

    def sgr(self, params):
        colour, bold, dim = self.attr
        for p in [int(v) for v in params.split(';') if v] or [0]:
            if p == 0:
                colour, bold, dim = FG, False, False
            elif p == 1:
                bold = True
            elif p == 2:
                dim = True
            elif p == 22:
                bold = dim = False
            elif p == 39:
                colour = FG
            elif p in PALETTE:
                colour = PALETTE[p]
            elif 90 <= p <= 97:
                colour = PALETTE.get(p - 60, FG)
        self.attr = (colour, bold, dim)

    def feed(self, text):
        i = 0
        while i < len(text):
            ch = text[i]
            if ch == '\x1b':
                m = CSI.match(text, i)
                if m:
                    params, cmd = m.groups()
                    if cmd == 'm':
                        self.sgr(params)
                    elif cmd == 'J' and params in ('2', '3'):
                        self.clear()
                    elif cmd == 'H':
                        self.x = self.y = 0
                        self.pending_wrap = False
                    elif cmd == 'K':
                        for c in range(self.x, self.cols):
                            self.cells[self.y][c] = (' ', (FG, False, False))
                    i = m.end()
                else:
                    i += 2   # ESC = or ESC > and other two-byte sequences
                continue
            if ch == '\r':
                self.x = 0
                self.pending_wrap = False
            elif ch == '\n':
                self.newline()
                self.pending_wrap = False
            elif ch == '\b':
                self.x = max(0, self.x - 1)
            elif ch >= ' ':
                self.put(ch)
            i += 1


def events(path):
    lines = path.read_text().splitlines()
    header = json.loads(lines[0])
    v3 = header.get('version') == 3
    t, out = 0.0, []
    for line in lines[1:]:
        if not line.strip():
            continue
        e = json.loads(line)
        t = t + e[0] if v3 else e[0]
        if e[1] == 'o':
            out.append((t, e[2]))
    cols = header.get('term', {}).get('cols') or header.get('width', 100)
    rows = header.get('term', {}).get('rows') or header.get('height', 28)
    return cols, rows, out, t


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--size', default='1920x1080')
    parser.add_argument('--font-size', type=int, default=30)
    parser.add_argument('--fps', type=int, default=30)
    parser.add_argument('--cols', type=int, help='render at this width instead of the recorded one')
    parser.add_argument('--rows', type=int, help='render at this height instead of the recorded one')
    parser.add_argument('--from-first-clear', action='store_true',
                        help='start at the first clearing of the screen')
    args = parser.parse_args(argv)
    if not shutil.which('ffmpeg'):
        sys.exit('ffmpeg is required')
    width, height = (int(v) for v in args.size.split('x'))
    cols, rows, evs, end = events(args.source)
    cols, rows = args.cols or cols, args.rows or rows
    if args.from_first_clear:
        first = next((i for i, (_, text) in enumerate(evs) if '\x1b[2J' in text), 0)
        start = evs[first][0]
        evs = [(t - start, text) for t, text in evs[first:]]
        end -= start
    font = {False: ImageFont.truetype(FONTS.format(''), args.font_size),
            True: ImageFont.truetype(FONTS.format('-Bold'), args.font_size)}
    cw = font[False].getlength('M')
    ch = round(args.font_size * 1.2)
    left = round((width - cw * cols) / 2)
    top = round((height - ch * rows) / 2)
    if left < 0 or top < 0:
        sys.exit(f'{cols}x{rows} at font size {args.font_size} does not fit {args.size}')
    screen = Screen(cols, rows)
    with tempfile.TemporaryDirectory() as tmp:
        frames, times = [], []
        for n, (t, text) in enumerate(evs):
            screen.feed(text)
            if n + 1 < len(evs) and evs[n + 1][0] - t < 1 / args.fps:
                continue   # several outputs within one frame
            img = Image.new('RGB', (width, height), BG)
            draw = ImageDraw.Draw(img)
            for y, row in enumerate(screen.cells):
                for x, (c, (colour, bold, dim)) in enumerate(row):
                    if c != ' ':
                        fill = DIM if dim else colour
                        draw.text((left + x * cw, top + y * ch), c, font=font[bold], fill=fill)
            draw.rectangle([left + screen.x * cw, top + screen.y * ch + 2,
                            left + (screen.x + 1) * cw - 1, top + (screen.y + 1) * ch - 2], fill=(120, 120, 128))
            name = Path(tmp) / f'{len(frames):05d}.png'
            img.save(name, optimize=False, compress_level=1)
            frames.append(name)
            times.append(t)
        times.append(end)
        concat = Path(tmp) / 'frames.txt'
        with concat.open('w') as f:
            for i, frame in enumerate(frames):
                f.write(f"file '{frame}'\nduration {max(times[i + 1] - times[i], 1 / args.fps):.4f}\n")
            f.write(f"file '{frames[-1]}'\n")
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(concat),
                        '-vf', f'fps={args.fps},format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast',
                        '-crf', '18', '-movflags', '+faststart', str(args.target)], check=True)
    print(f'wrote {args.target}: {len(frames)} frames, {end:.0f} s, {cols}x{rows} at {args.size}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

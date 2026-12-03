#!/usr/bin/env python3
"""Align markdown table columns (pad cells) without touching fenced code blocks."""
import re
import sys

SEP = re.compile(r'^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$')


import unicodedata

_WIDE_EXTRA = {0x2795, 0x2796, 0x2797, 0x26D4, 0x2705, 0x274C, 0x2B55}


def _cw(ch):
    cp = ord(ch)
    if cp == 0xFE0F:          # variation selector-16: no advance of its own
        return 0
    if unicodedata.combining(ch):
        return 0
    if 0x1F000 <= cp <= 0x1FAFF or cp in _WIDE_EXTRA:
        return 2
    if unicodedata.east_asian_width(ch) in ('W', 'F'):
        return 2
    return 1


def width(s):
    """Terminal display width (emoji and CJK count as 2 columns)."""
    return sum(_cw(c) for c in s)


def pad(s, w, align):
    total = w - width(s)
    if total <= 0:
        return s
    if align == 'r':
        return ' ' * total + s
    if align == 'c':
        left = total // 2
        return ' ' * left + s + ' ' * (total - left)
    return s + ' ' * total


def split_row(line):
    """Split on unescaped pipes only; `\\|` stays inside the cell."""
    s = line.strip()
    if s.startswith('|'):
        s = s[1:]
    if s.endswith('|') and not s.endswith('\\|'):
        s = s[:-1]
    cells, buf, k = [], [], 0
    while k < len(s):
        ch = s[k]
        if ch == '\\' and k + 1 < len(s) and s[k + 1] == '|':
            buf.append('\\|')
            k += 2
            continue
        if ch == '|':
            cells.append(''.join(buf).strip())
            buf = []
            k += 1
            continue
        buf.append(ch)
        k += 1
    cells.append(''.join(buf).strip())
    return cells


def align_of(cell):
    c = cell.strip()
    left = c.startswith(':')
    right = c.endswith(':')
    if left and right:
        return 'c'
    if right:
        return 'r'
    return 'l'


def render(rows, aligns, widths):
    out = []
    for ri, row in enumerate(rows):
        cells = [pad(c, widths[i], aligns[i]) for i, c in enumerate(row)]
        out.append('| ' + ' | '.join(cells) + ' |')
        if ri == 0:
            seps = []
            for i, a in enumerate(aligns):
                w = widths[i]
                if a == 'r':
                    seps.append('-' * (w + 1) + ':')
                elif a == 'c':
                    seps.append(':' + '-' * w + ':')
                else:
                    seps.append('-' * (w + 2))
            out.append('|' + '|'.join(seps) + '|')
    return out


def process(text):
    lines = text.split('\n')
    out = []
    i = 0
    in_fence = False
    changed = 0
    while i < len(lines):
        ln = lines[i]
        if ln.lstrip().startswith('```'):
            in_fence = not in_fence
            out.append(ln)
            i += 1
            continue
        if in_fence or '|' not in ln:
            out.append(ln)
            i += 1
            continue
        # candidate table: header + separator
        if i + 1 < len(lines) and SEP.match(lines[i + 1]) and '|' in lines[i + 1]:
            header = split_row(ln)
            sep = split_row(lines[i + 1])
            if len(sep) != len(header):
                out.append(ln)
                i += 1
                continue
            aligns = [align_of(c) for c in sep]
            body = []
            j = i + 2
            while j < len(lines) and '|' in lines[j] and lines[j].strip() and not lines[j].lstrip().startswith('```'):
                body.append(split_row(lines[j]))
                j += 1
            ncol = len(header)
            # Never silently drop cells: if any body row has more columns than the
            # header, the table is malformed (or our split is wrong) -> leave as-is.
            if any(len(r) > ncol for r in body):
                out.append(ln)
                i += 1
                continue
            body = [r + [''] * (ncol - len(r)) for r in body]
            rows = [header] + body
            widths = [max(width(r[c]) for r in rows) for c in range(ncol)]
            widths = [max(w, 3) for w in widths]
            out.extend(render(rows, aligns, widths))
            changed += 1
            i = j
            continue
        out.append(ln)
        i += 1
    return '\n'.join(out), changed


if __name__ == '__main__':
    total = 0
    for path in sys.argv[1:]:
        with open(path, encoding='utf-8') as f:
            src = f.read()
        new, n = process(src)
        if new != src:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(new)
        print(f'{path}: {n} tablo hizalandi')
        total += n
    print(f'toplam {total}')

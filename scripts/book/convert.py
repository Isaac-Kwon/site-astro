#!/usr/bin/env python3
"""Convert chapters of a LaTeX book to the site's online-book Markdown.

    python3 scripts/book/convert.py SRC OUT CHAPTER [CHAPTER ...]

SRC is the LaTeX project (main.tex, main.toc, chapters/*.tex + *.aux, figures/,
data/, preamble.tex), CHAPTER a file name in SRC/chapters without ".tex".
OUT is one book's directory, src/content/books/<slug>/. Each section becomes a
page; numbers come from the .toc/.aux files of the last LaTeX run.
Needs pandoc, latex (kotex, tikz-cd, pgfplots) and dvisvgm. Anything the
converter does not know stops it instead of being dropped.
"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).parent
SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SLUG = OUT.name
WANT = sys.argv[3:]
FONT_SCALE = 1.5  # CSS px per TeX pt: 10 pt figure text is shown at 15 px


def die(msg):
    sys.exit(f'convert.py: {msg}')


def braced(s, i):
    """Return (content, end) of the {...} group starting at s[i]."""
    if s[i] != '{':
        die(f'expected {{ at: {s[i:i+60]!r}')
    depth = 0
    for j in range(i, len(s)):
        if s[j] == '\\':
            continue
        if s[j] in '{}' and s[j - 1] != '\\':
            depth += 1 if s[j] == '{' else -1
            if depth == 0:
                return s[i + 1:j], j + 1
    die('unbalanced braces')


def replace_cmd(s, name, nargs, fn):
    pat = re.compile(r'\\' + name + r'(?![A-Za-z@])\s*(?=\{)')
    while m := pat.search(s):
        args, i = [], m.end()
        for _ in range(nargs):
            a, i = braced(s, i)
            args.append(a)
        s = s[:m.start()] + fn(*args) + s[i:]
    return s


# ---- book structure (main.toc) and label numbers (*.aux) ----
def read_toc():
    parts, chapter = [], None
    for line in (SRC / 'main.toc').read_text().splitlines():
        m = re.match(r'\\contentsline \{(\w+)\}', line)
        if not m or m[1] not in ('part', 'chapter', 'section'):
            continue
        text, _ = braced(line, m.end())
        num = re.match(r'\\numberline \{([^}]*)\}', text)
        if m[1] == 'part':
            parts.append({'title': re.sub(r'^\w+\\hspace \{1em\}', '', text), 'chapters': []})
        elif not num:
            chapter = None  # unnumbered front matter
        else:
            title = text[num.end():].replace('--', '–')
            if m[1] == 'chapter':
                if num[1] == 'A':
                    parts.append({'title': '부록', 'chapters': []})
                chapter = {'number': num[1], 'title': title, 'sections': []}
                parts[-1]['chapters'].append(chapter)
            elif chapter:
                chapter['sections'].append({'number': num[1], 'title': title})
    return parts


PARTS = read_toc()
CHAPTERS = {c['number']: c for p in PARTS for c in p['chapters']}
LABELS = {}  # label -> (type, number, page or None)
STEMS = {}
for i, stem in enumerate(re.findall(r'^\\include\{chapters/((?!00_)[^}]+)\}', (SRC / 'main.tex').read_text(), re.M)):
    number = list(CHAPTERS)[i]
    STEMS[stem] = number
    aux = SRC / 'chapters' / f'{stem}.aux'
    if aux.exists():
        for label, kind, num in re.findall(r'\\newlabel\{([^}]+)@cref\}\{\{\[(\w+)\]\[\d+\]\[[^\]]*\]([^}]+)\}', aux.read_text()):
            LABELS[label] = (kind, num, None)
# Chapter labels are needed even when only the text is at hand.
CH_LABELS = SRC / 'chapter-labels.json'
if CH_LABELS.exists():
    for label, num in json.loads(CH_LABELS.read_text()).items():
        LABELS.setdefault(label, ('chapter', num, None))

WORDS = {'part': '제%s부', 'chapter': '제%s장', 'appendix': '부록 %s', 'section': '%s절', 'subsection': '%s절',
         'figure': '그림 %s', 'table': '표 %s', 'equation': '식 (%s)', 'listing': '코드 %s', 'problem': '문제 %s'}


def anchor(label):
    return re.sub(r'[^\w-]+', '-', label)


def page_url(number):
    return f'/books/{SLUG}/{number.replace(".", "-")}/'


def cref(labels):
    out = []
    for label in (x.strip() for x in labels.split(',')):
        if label not in LABELS:
            die(f'unknown label {label}')
        kind, num, page = LABELS[label]
        text = WORDS[kind] % num
        if page:
            hash_ = '' if kind in ('chapter', 'section') else '#' + anchor(label)
            out.append(r'\href{%s}{%s}' % (page_url(page).replace('#', r'\#') + hash_.replace('#', r'\#'), text))
        else:
            out.append(text)  # not on the site yet
    return ', '.join(out)


# ---- figures and tables ----
def tikz_setup():
    pre = (SRC / 'preamble.tex').read_text()
    m = re.search(r'\\usetikzlibrary.*?\n\}\n', pre, re.S)
    return m[0] if m else ''


def render_svg(name, body, dest):
    tex = r'''\documentclass[11pt,dvisvgm]{article}
\usepackage[active,tightpage]{preview}
\setlength{\PreviewBorder}{2pt}
\usepackage[hangul]{kotex}
\usepackage{amsmath,amssymb,siunitx,tikz,tikz-cd,pgfplots}
\pgfplotsset{compat=1.18}
''' + tikz_setup() + r'''\newcommand{\data}[1]{''' + str(SRC.resolve()) + r'''/data/#1.dat}
\renewcommand{\familydefault}{\sfdefault}
\begin{document}\begin{preview}%
''' + body.rstrip() + '\n\\end{preview}\\end{document}\n'
    with tempfile.TemporaryDirectory() as d:
        Path(d, 'f.tex').write_text(tex)
        for cmd in (['latex', '-no-shell-escape', '-interaction=nonstopmode', '-halt-on-error', 'f.tex'],
                    ['dvisvgm', '--no-fonts', '--bbox=preview', '--precision=3', '-o', 'f.svg', 'f.dvi']):
            r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, errors='replace')
            if r.returncode:
                die(f'{cmd[0]} failed for {name}:\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
        svg = Path(d, 'f.svg').read_text()
    svg = re.sub(r"\b(width|height)='([\d.]+)pt'", lambda m: f"{m[1]}='{float(m[2]) * FONT_SCALE:.0f}'", svg, count=2)
    dest.write_text(re.sub(r'<!--.*?-->\n?', '', svg))


def table_markdown(body):
    """A \\pgfplotstabletypeset table read from a data file."""
    m = re.search(r'\\pgfplotstabletypeset\s*\[(.*)\]\s*\{\\data\{([^}]+)\}\}', body, re.S)
    if not m:
        die('table form not supported yet')
    opts, name = m.groups()
    rows = [l.split() for l in (SRC / 'data' / f'{name}.dat').read_text().splitlines() if l.strip()]
    cols = rows[0]
    heads, fmt = {}, {}
    for col, style in re.findall(r'columns/(\w+)/\.style=\{(.*?)\},\s*\n', opts):
        t = re.search(r'column name=(\$[^$]*\$|[^,]*)', style)
        heads[col] = re.sub(r'^\$|\$$', '$$', t[1]) if t else col
        if 'sci' in style:
            p = re.search(r'precision=(\d+)', style)
            fmt[col] = int(p[1]) if p else 2

    def cell(col, v):
        if col not in fmt:
            return v
        man, exp = f'{float(v):.{fmt[col]}e}'.split('e')
        return f'$${man}\\times10^{{{int(exp)}}}$$'

    lines = ['| ' + ' | '.join(heads.get(c, c) for c in cols) + ' |', '|' + ' ---: |' * len(cols)]
    lines += ['| ' + ' | '.join(cell(c, v) for c, v in zip(cols, r)) + ' |' for r in rows[1:]]
    return '\n'.join(lines)


# ---- LaTeX text -> Markdown ----
BLOCKS = []  # finished Markdown that must pass pandoc untouched


def hold(md):
    BLOCKS.append(md)
    return f'\n\nHOLDBLOCK{len(BLOCKS) - 1}X\n\n'


def pandoc(tex):
    r = subprocess.run(['pandoc', '-f', 'latex', '-t', 'commonmark+footnotes', '--wrap=none',
                        '-L', str(HERE / 'filter.lua')], input=tex, capture_output=True, text=True)
    if r.returncode or r.stderr:
        die(f'pandoc: {r.stderr}')
    return r.stdout.strip()


def inline(tex):
    tex = replace_cmd(tex, '[cC]ref', 1, cref)
    tex = replace_cmd(tex, 'qty', 2, lambda v, u: f'{v}~{u}' if re.fullmatch(r'[A-Za-z/%]+', u) else die(f'unit {u}'))
    return tex


def to_markdown(tex, stem):
    def floating(m):
        kind, body = m[1], m[2]
        cap = re.search(r'\\caption(?=\{)', body)
        caption = braced(body, cap.end())[0]
        label = re.search(r'\\label\{([^}]+)\}', body)[1]
        text = pandoc(inline(caption))
        num = WORDS[kind] % LABELS[label][1]
        if kind == 'figure':
            inputs = re.findall(r'\\input\{([^}]+)\}', body)
            if not inputs:
                die(f'figure {label} has no \\input')
            imgs = []
            for path in inputs:
                name = f'{stem}-{Path(path).name}'
                render_svg(name, (SRC / f'{path}.tex').read_text(), OUT / f'{name}.svg')
                alt = re.sub(r'[\[\]\n]', ' ', text.replace('$$', '').replace('\\sqrt{2}', '√2'))
                imgs.append(f'![{alt}](./{name}.svg)')
            content = '\n'.join(imgs)
        else:
            content = table_markdown(body)
        fig = f'<figure id="{anchor(label)}" class="book-{kind}">\n\n{content}\n\n<figcaption>\n\n**{num}** {text}\n\n</figcaption>\n</figure>'
        if kind == 'table':  # caption above, as usual for tables
            fig = f'<figure id="{anchor(label)}" class="book-table">\n<figcaption>\n\n**{num}** {text}\n\n</figcaption>\n\n{content}\n\n</figure>'
        return hold(fig)

    def equation(m):
        label = re.search(r'\\label\{([^}]+)\}', m[1])
        if not label:
            die('unlabelled numbered equation')  # its number is not in the .aux
        body = m[1].replace(label[0], '').strip()
        return hold(f'<span id="{anchor(label[1])}" class="anchor"></span>\n\n$$\n{body}\n\\tag{{{LABELS[label[1]][1]}}}\n$$')

    tex = re.sub(r'(?<!\\)%.*', '', tex)
    tex = re.sub(r'\\lecture(on|off)\b', '', tex)
    tex = re.sub(r'\\begin\{(figure|table)\}(?:\[[^\]]*\])?(.*?)\\end\{\1\}', floating, tex, flags=re.S)
    tex = re.sub(r'\\begin\{equation\}(.*?)\\end\{equation\}', equation, tex, flags=re.S)
    unknown = set(re.findall(r'\\begin\{(\w+\*?)\}', tex)) - {'itemize', 'enumerate', 'description'}
    if unknown:
        die(f'environments not supported yet: {sorted(unknown)}')
    tex = re.sub(r'\\label\{[^}]*\}', '', tex)
    md = pandoc(inline(tex))
    return re.sub(r'^HOLDBLOCK(\d+)X$', lambda m: BLOCKS[int(m[1])], md, flags=re.M)


def write_page(number, title, body):
    front = f'---\ntitle: {json.dumps(title, ensure_ascii=False)}\nnumber: "{number}"\n---\n\n'
    (OUT / f'{number.replace(".", "-")}.md').write_text(front + body + '\n')


OUT.mkdir(parents=True, exist_ok=True)
jobs = []
for stem in WANT:
    tex = (SRC / 'chapters' / f'{stem}.tex').read_text()
    pieces = re.split(r'(?=\\section\{)', tex)
    number = STEMS[stem]
    if len(pieces) - 1 != len(CHAPTERS[number]['sections']):
        die(f'{stem}: section count differs from main.toc')
    # First decide where every label lives, then convert.
    for k, piece in enumerate(pieces):
        page = number if k == 0 else CHAPTERS[number]['sections'][k - 1]['number']
        for label in re.findall(r'\\label\{([^}]+)\}', piece):
            if label not in LABELS:
                die(f'{label} is not in {stem}.aux; run LaTeX again')
            LABELS[label] = (*LABELS[label][:2], page)
        jobs.append((stem, k, page, piece))

for stem, k, page, piece in jobs:
    cmd = r'\chapter' if k == 0 else r'\section'
    title, end = braced(piece, piece.index(cmd) + len(cmd))
    body = piece[end:]
    n = 0

    def sub(t):
        global n
        n += 1
        return f'\n\n\\section{{{page}.{n} {t}}}\n\n'
    body = replace_cmd(body, 'subsection', 1, sub)
    md = to_markdown(body, stem)
    md = re.sub(r'^# ', '## ', md, flags=re.M)  # the page title is the h1
    write_page(page, title, md)

(OUT / 'book.json').write_text(json.dumps({'title': '실전 전산물리학', 'subtitle': 'Computational Physics in a Nutshell', 'parts': PARTS}, ensure_ascii=False, indent=1))
print(f'{len(jobs)} pages, {len(list(OUT.glob("*.svg")))} figures -> {OUT}')

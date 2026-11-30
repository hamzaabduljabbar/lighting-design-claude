"""Render pages for Claude to read: full page PNG, 2x2 zoom tiles, text-layer words, OCR fallback, scale check."""
import os, re, shutil, statistics as st, subprocess
import pymupdf
from common import wr


def tesseract():
    for c in (os.environ.get('TESSERACT'), shutil.which('tesseract'), r'C:\Program Files\Tesseract-OCR\tesseract.exe'):
        if c and os.path.exists(c):
            return c
    return None


def scale_check(page):
    """pt per ft from dimension strings (e.g. 114'-8") measured against the nearest parallel line through them."""
    M = page.rotation_matrix
    segs = [(it[1] * M, it[2] * M) for d in page.get_drawings() for it in d['items'] if it[0] == 'l']
    out = []
    for b in page.get_text('dict')['blocks']:
        for ln in b.get('lines', []):
            t = ''.join(sp['text'] for sp in ln['spans']).strip()
            m = re.fullmatch(r"(\d+)'\s*-\s*(\d+)(?:\s+(\d)/(\d))?\"", t)
            if not m:
                continue
            ft = int(m[1]) + (int(m[2]) + (int(m[3]) / int(m[4]) if m[3] else 0)) / 12
            if ft < 8:
                continue
            r = pymupdf.Rect(ln['bbox']) * M
            c = (r.tl + r.br) / 2
            hor = r.width > r.height
            best = []
            for a, bb in segs:
                if hor and abs(a.y - bb.y) < .5 and abs((a.y + bb.y) / 2 - c.y) < 14 and min(a.x, bb.x) < c.x < max(a.x, bb.x):
                    best.append(abs(a.x - bb.x) / ft)
                elif (not hor) and abs(a.x - bb.x) < .5 and abs((a.x + bb.x) / 2 - c.x) < 14 and min(a.y, bb.y) < c.y < max(a.y, bb.y):
                    best.append(abs(a.y - bb.y) / ft)
            for q in best:
                for std in (3, 4.5, 6, 9, 12, 18, 24, 36):  # 1/24 .. 1/2 in per ft
                    if abs(q - std) / std < 0.03:
                        out.append(std)
    return st.mode(out) if out else None, len(out)


def render(pdf, pages, out, zoom=2.0, ocr='auto'):
    d = pymupdf.open(pdf)
    os.makedirs(out, exist_ok=True)
    tess = tesseract()
    report = []
    for pn in pages:
        p = d[pn - 1]
        base = os.path.join(out, f'p{pn}')
        p.get_pixmap(matrix=pymupdf.Matrix(1, 1)).save(base + '.png')
        R = p.rect
        for i in range(2):
            for j in range(2):
                clip = pymupdf.Rect(R.x0 + R.width * i / 2, R.y0 + R.height * j / 2,
                                    R.x0 + R.width * (i + 1) / 2, R.y0 + R.height * (j + 1) / 2)
                p.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip).save(f'{base}-tile{j}{i}.png')
        M = p.rotation_matrix
        words = [dict(x=round(((pymupdf.Rect(w[:4]) * M).x0 + (pymupdf.Rect(w[:4]) * M).x1) / 2, 1),
                      y=round(((pymupdf.Rect(w[:4]) * M).y0 + (pymupdf.Rect(w[:4]) * M).y1) / 2, 1), text=w[4])
                 for w in p.get_text('words')]
        src = 'text layer'
        why = ocr_needed(words, ocr)
        if why and tess:
            ow = ocr_words(tess, p, base)
            wr(base + '-ocr-words.csv', ow, ['x', 'y', 'text', 'conf'])
            for w in words:
                w['source'] = 'text'
            for w in ow:
                w['source'] = 'ocr'
            words = words + ow
            src = f'text layer + OCR ({len(ow)} words; {why})'
        elif why:
            src = f'text layer only - OCR NEEDED ({why}) but Tesseract not found: read tags/schedule visually'
        wr(base + '-words.csv', words, ['x', 'y', 'text', 'source'])
        s, n = scale_check(p)
        report.append(dict(page=pn, words=len(words), word_source=src, pt_per_ft=s or '', scale_samples=n,
                           size=f'{R.width:.0f}x{R.height:.0f} pt', rotation=p.rotation))
    wr(os.path.join(out, 'pages-report.csv'), report)
    return report


def num_ok(conf):
    try:
        return float(conf) > 40
    except ValueError:
        return False


TAG = re.compile(r'^[A-Z]{1,4}\d{0,3}[A-Z]?\d?$')
NOT_TAG = {'A', 'AN', 'AND', 'OF', 'THE', 'TO', 'FOR', 'ON', 'IN', 'AT', 'BY', 'NO', 'AL', 'S', 'N', 'E', 'W', 'FT', 'PC', 'DATE'}


def ocr_needed(words, mode='auto'):
    """Why OCR must run, or ''. auto: few words, or a lighting/schedule sheet whose text layer has no fixture tags
    and no lumen/watt values (tags and schedule cells drawn as outlines)."""
    if mode == 'never':
        return ''
    if mode == 'always':
        return 'forced'
    if len(words) < 50:
        return f'only {len(words)} words in text layer'
    txt = [w['text'].strip('",.:;()') for w in words]
    up = ' '.join(txt).upper()
    lighting = any(k in up for k in ('LUMINAIRE', 'LIGHTING', 'FIXTURE SCHEDULE', 'LIGHT FIXTURE'))
    if not lighting:
        return ''
    tags = [t for t in txt if TAG.match(t) and t not in NOT_TAG and any(c.isdigit() for c in t)]
    values = any(k in up for k in ('LUMEN', 'WATT', ' VA ', 'VOLT', 'CCT', 'KELVIN'))
    if len(tags) < 5 and not values:
        return f'lighting sheet with {len(tags)} fixture tags and no lumen/watt text in the text layer'
    return ''


def ocr_words(tess, p, base, zoom=3):
    """Tesseract on the displayed (rotation-applied) page; coordinates returned in page points like the text layer."""
    png = base + '-ocr.png'
    p.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).save(png)
    out = []
    for psm in ('11', '6'):  # sparse text (tags on plans), then block text (schedule tables)
        tsv = subprocess.run([tess, png, 'stdout', '--psm', psm, 'tsv'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout or ''
        for ln in tsv.splitlines()[1:]:
            c = ln.split(chr(9))
            if len(c) == 12 and c[11].strip() and num_ok(c[10]):
                out.append(dict(x=round((int(c[6]) + int(c[8]) / 2) / zoom, 1), y=round((int(c[7]) + int(c[9]) / 2) / zoom, 1),
                                text=c[11].strip(), conf=round(float(c[10]))))
    seen, uniq = set(), []
    for w in out:  # drop duplicates found by both passes
        k = (w['text'], round(w['x'] / 4), round(w['y'] / 4))
        if k not in seen:
            seen.add(k)
            uniq.append(w)
    return uniq


def crop(pdf, page, out, box=None, cell=None, grid='4x4', dpi=200):
    """Zoomed PNG of part of a page. box = x0,y0,x1,y1 in PLAN coordinates (page points of the displayed page,
    the same frame as p<N>.png at 1 px = 1 pt, words.csv and rooms.csv). cell = 'r<row>c<col>' (1-based) of a
    rows x cols grid over the displayed page. Rotation is handled: the box is mapped back to the unrotated page
    for clipping, so the PNG is upright as displayed. Returns path and the px -> pt mapping."""
    d = pymupdf.open(pdf)
    p = d[page - 1]
    W, H = p.rect.width, p.rect.height  # displayed size (rotation applied)
    if cell:
        m = re.fullmatch(r'r(\d+)c(\d+)', cell.lower())
        gr, gc = (int(v) for v in grid.lower().split('x'))
        if not m:
            raise SystemExit("--cell must look like r2c3 (row 2, column 3, 1-based)")
        r, c = int(m[1]), int(m[2])
        if not (1 <= r <= gr and 1 <= c <= gc):
            raise SystemExit(f'cell {cell} outside the {grid} grid')
        box = (W * (c - 1) / gc, H * (r - 1) / gr, W * c / gc, H * r / gr)
    if not box:
        raise SystemExit('give --box x0,y0,x1,y1 (plan points) or --cell r1c1')
    x0, y0, x1, y1 = box
    x0, x1 = sorted((max(0, x0), min(W, x1)))
    y0, y1 = sorted((max(0, y0), min(H, y1)))
    disp = pymupdf.Rect(x0, y0, x1, y1)
    clip = disp  # get_pixmap clips in displayed (rotation-applied) coordinates - same frame as p<N>.png
    zoom = dpi / 72
    os.makedirs(out, exist_ok=True)
    tag = cell or f'{x0:.0f}-{y0:.0f}-{x1:.0f}-{y1:.0f}'
    path = os.path.join(out, f'p{page}-crop-{tag}.png')
    pix = p.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip)
    pix.save(path)
    return dict(png=path, box_pt=f'{x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f}', px=f'{pix.width}x{pix.height}', rotation=p.rotation,
                to_plan_pt=f'x_pt = {x0:.1f} + px_x / {zoom:.4f} ; y_pt = {y0:.1f} + px_y / {zoom:.4f}')

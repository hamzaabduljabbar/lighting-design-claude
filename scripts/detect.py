"""Find fixture-symbol candidates on a DESIGNED lighting sheet from its vectors.
Groups closed rectangles by size into classes (e.g. 2x4 panel, 4 ft strip), marks ones with a filled
interior (often the emergency shading), and (optionally) counts them per room rectangle.
Claude then maps classes to schedule types by looking at the overlay - the script never guesses a type."""
import collections, os
import pymupdf
from common import rd, wr, num


def shapes(page):
    M = page.rotation_matrix
    rects, fills = [], []
    for dr in page.get_drawings():
        for it in dr['items']:
            if it[0] == 're':
                r = it[1] * M
            elif it[0] == 'qu':
                r = it[1].rect * M
            else:
                continue
            r.normalize()
            rects.append(r)
            if dr.get('fill') is not None and dr['type'] in ('f', 'fs'):
                fills.append(r)
        if dr['type'] in ('f', 'fs') and dr.get('fill') is not None:
            r = dr['rect'] * M
            r.normalize()
            fills.append(r)
        # closed polyline drawn with 'l' items: use the path bbox when it closes on itself
        # whole small paths (symbols drawn as a few lines/curves): use the path bbox
        if len(dr['items']) <= 40:  # whole symbol paths (box, box with X, outlined strip)
            r = dr['rect'] * M
            r.normalize()
            rects.append(r)
    return rects, fills


def detect(pdf, page_no, out, pt_per_ft=None, rooms=None, min_count=3):
    d = pymupdf.open(pdf)
    p = d[page_no - 1]
    rects, fills = shapes(p)
    # symbols >= ~1 ft x 1 ft as drawn, <= 8.5 ft long (ignores hatching, ticks, small text boxes)
    lo, hi = ((0.9 * pt_per_ft, 8.5 * pt_per_ft) if pt_per_ft else (8, 80))
    cand, seen = [], set()
    grid = collections.defaultdict(list)  # spatial hash of filled shapes, 50 pt cells
    for f in fills:
        if f.width < 100 and f.height < 100:
            grid[(int(f.x0 // 50), int(f.y0 // 50))].append(f)
    for r in rects:
        L, W = max(r.width, r.height), min(r.width, r.height)
        if not (lo <= L <= hi and W >= lo):  # ignore hatching, ticks and text boxes thinner than ~0.4 ft
            continue
        k = (round(r.x0), round(r.y0), round(r.x1), round(r.y1))
        if k in seen:
            continue
        seen.add(k)
        near = [f for i in range(int(r.x0 // 50) - 1, int(r.x1 // 50) + 1) for j in range(int(r.y0 // 50) - 1, int(r.y1 // 50) + 1) for f in grid.get((i, j), [])]
        filled = any(r.contains(f) and f.width * f.height > 0.15 * r.width * r.height and f != r for f in near)
        cand.append(dict(r=r, key=(2 * round(L / 2), 2 * round(W / 2)), filled=filled))
    cnt = collections.Counter(c['key'] for c in cand)
    keep = {k for k, n in cnt.items() if n >= min_count}
    classes = {k: f'C{i + 1}' for i, k in enumerate(sorted(keep, key=lambda k: -cnt[k]))}
    rows = []
    for c in cand:
        if c['key'] not in keep:
            continue
        r = c['r']
        rows.append(dict(cand_id=len(rows) + 1, size_class=classes[c['key']], x_pt=round((r.x0 + r.x1) / 2, 1),
                         y_pt=round((r.y0 + r.y1) / 2, 1), long_pt=c['key'][0], short_pt=c['key'][1],
                         long_ft=round(c['key'][0] / pt_per_ft, 2) if pt_per_ft else '',
                         short_ft=round(c['key'][1] / pt_per_ft, 2) if pt_per_ft else '',
                         rotated='Y' if r.height > r.width else 'N', filled='Y' if c['filled'] else 'N', room_id=''))
    if rooms:
        for rm in rd(rooms):
            R = pymupdf.Rect(num(rm['x0']), num(rm['y0']), num(rm['x1']), num(rm['y1']))
            for x in rows:
                if not x['room_id'] and R.contains(pymupdf.Point(x['x_pt'], x['y_pt'])):
                    x['room_id'] = rm['room_id']
    os.makedirs(out, exist_ok=True)
    wr(os.path.join(out, f'p{page_no}-candidates.csv'), rows,
       ['cand_id', 'size_class', 'x_pt', 'y_pt', 'long_pt', 'short_pt', 'long_ft', 'short_ft', 'rotated', 'filled', 'room_id'])
    summ = [dict(size_class=classes[k], long_pt=k[0], short_pt=k[1], count=cnt[k],
                 filled=sum(1 for x in rows if x['size_class'] == classes[k] and x['filled'] == 'Y')) for k in classes]
    wr(os.path.join(out, f'p{page_no}-classes.csv'), summ)
    if rooms:
        per = collections.defaultdict(collections.Counter)
        for x in rows:
            per[x['room_id'] or '(none)'][x['size_class']] += 1
        wr(os.path.join(out, f'p{page_no}-room-counts.csv'),
           [dict(room_id=k, counts=' '.join(f'{c}x{n}' for c, n in sorted(v.items()))) for k, v in sorted(per.items())])
    # overlay for Claude to verify
    pal = [(0, 0, 1), (0, .55, 0), (.6, 0, .6), (1, .5, 0), (0, .6, .6), (.5, .3, 0), (.3, .3, .3)]
    doc = pymupdf.open()
    pix = p.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5))
    pg = doc.new_page(width=pix.width, height=pix.height)
    pg.insert_image(pg.rect, pixmap=pix)
    for x in rows:
        i = int(x['size_class'][1:]) - 1
        c = pymupdf.Point(x['x_pt'] * 1.5, x['y_pt'] * 1.5)
        pg.draw_circle(c, 7, color=pal[i % len(pal)], fill=(1, 0, 0) if x['filled'] == 'Y' else None, fill_opacity=.5, width=1.5)
        pg.insert_text((c.x + 8, c.y - 4), f"{x['size_class']}#{x['cand_id']}", fontsize=7, color=pal[i % len(pal)])
    pg.get_pixmap().save(os.path.join(out, f'p{page_no}-candidates.png'))
    return summ, rows

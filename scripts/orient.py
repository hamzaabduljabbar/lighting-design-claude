"""Row DIRECTION of the lighting in each room.

An engineer does not only pick a count. Rows of linear pendants run one way, and 2x4 troffers are laid with their
long side one way. This module:
  - measures, from the vectors of a DESIGNED lighting sheet, which way the fixtures in each room box run
    (row_dir = H or V on the page as displayed), how many rows there are and how long they are;
  - turns a page direction into the two relations the rulebook stores:
      rows_vs_long   = parallel | perpendicular to the room's long axis (or 'square' when the room is near square)
      rows_vs_window = parallel | toward the window wall (rows that run toward the windows cross the daylight zones)
Claude checks the result on a crop; anything the vectors cannot settle is read from the crop (orient_src=crop)."""
import collections, os
import pymupdf
from common import rd, wr, num

SQUARE = 1.2  # long/short below this: the room has no clear long axis
ORIENT_FIELDS = ['room_id', 'row_dir', 'n_rows', 'row_len_ft', 'n_bodies', 'long_axis', 'window_side',
                 'rows_vs_long', 'rows_vs_window', 'orient_src', 'orient_note']


def long_axis(x0, y0, x1, y1):
    w, h = abs(x1 - x0), abs(y1 - y0)
    if max(w, h) < SQUARE * max(min(w, h), 1e-6):
        return 'square'
    return 'H' if w > h else 'V'


def window_axis(side):
    """Direction the window wall runs on the page: N/S walls run H, E/W walls run V. '' if no window."""
    s = (side or '').strip().upper()[:1]
    return {'N': 'H', 'S': 'H', 'T': 'H', 'B': 'H', 'E': 'V', 'W': 'V', 'L': 'V', 'R': 'V'}.get(s, '')


def relations(row_dir, box, window_side):
    """row_dir H/V + room box + window side -> (long_axis, rows_vs_long, rows_vs_window)."""
    if row_dir not in ('H', 'V'):
        return '', '', ''
    la = long_axis(*box) if box else ''
    vl = '' if not la else ('square' if la == 'square' else ('parallel' if la == row_dir else 'perpendicular'))
    wa = window_axis(window_side)
    vw = '' if not wa else ('parallel' if wa == row_dir else 'toward')
    return la, vl, vw


def page_dir(rows_vs_long, rows_vs_window, box, window_side):
    """Inverse of relations(): which page direction (H/V) gives the wanted relation in a target room.
    Window relation first (needs the target room's window side), then the long-axis relation. None if neither applies."""
    wa = window_axis(window_side)
    if rows_vs_window in ('parallel', 'toward') and wa:
        return wa if rows_vs_window == 'parallel' else ('V' if wa == 'H' else 'H'), 'window'
    la = long_axis(*box) if box else 'square'
    if rows_vs_long in ('parallel', 'perpendicular') and la != 'square':
        return la if rows_vs_long == 'parallel' else ('V' if la == 'H' else 'H'), 'long axis'
    return None, ''


def sides_of(window_sides):
    return [c for c in (window_sides or '').upper().replace(',', ' ').split() if c in ('N', 'S', 'E', 'W')]


def is_corner(window_sides):
    """Windows on two walls at right angles (a corner room): the plain window relation is ambiguous there."""
    s = sides_of(window_sides)
    return any(a in s for a in 'NS') and any(a in s for a in 'EW')


def building_axis(boxes):
    """Long axis of the building footprint (extent of all room boxes on that floor): H or V."""
    if not boxes:
        return ''
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    return 'H' if (x1 - x0) >= (y1 - y0) else 'V'


def corner_relation(row_dir, window_sides, bld_axis):
    """Corner room: which of its two window walls the rows run TOWARD, as 'main facade' (a wall along the building's
    long side) or 'end facade' (a wall on the building's short end). '' when not a corner room."""
    if row_dir not in ('H', 'V') or not is_corner(window_sides) or bld_axis not in ('H', 'V'):
        return ''
    wall_axis = 'V' if row_dir == 'H' else 'H'  # rows toward a wall cross it: that wall runs across the rows
    return 'main facade' if wall_axis == bld_axis else 'end facade'


def corner_dir(rel, bld_axis):
    """Inverse of corner_relation: page direction of rows that run toward the main / end facade wall."""
    if rel not in ('main facade', 'end facade') or bld_axis not in ('H', 'V'):
        return None
    wall_axis = bld_axis if rel == 'main facade' else ('V' if bld_axis == 'H' else 'H')
    return 'V' if wall_axis == 'H' else 'H'


def bodies(page, ppf, min_long_ft=1.5, max_long_ft=30, max_short_ft=2.6, min_aspect=1.6):
    """Elongated closed shapes of fixture size (2x4 troffers, 4 ft strips, linear pendant segments), page frame."""
    M = page.rotation_matrix
    out, seen = [], set()
    for dr in page.get_drawings():
        rs = []
        for it in dr['items']:
            if it[0] == 're':
                rs.append(it[1] * M)
            elif it[0] == 'qu':
                rs.append(it[1].rect * M)
        if len(dr['items']) <= 40:
            rs.append(dr['rect'] * M)
        for r in rs:
            r.normalize()
            L, W = max(r.width, r.height) / ppf, min(r.width, r.height) / ppf
            if not (min_long_ft <= L <= max_long_ft and 0.3 <= W <= max_short_ft and L >= min_aspect * W):
                continue
            k = (round(r.x0), round(r.y0), round(r.x1), round(r.y1))
            if k in seen:
                continue
            seen.add(k)
            out.append(r)
    return out


def rows_of(rs, d, ppf, tol_ft=1.5):
    """Group bodies running in direction d into rows (same cross coordinate). Returns [(cross, start, end)]."""
    key = (lambda r: (r.y0 + r.y1) / 2) if d == 'H' else (lambda r: (r.x0 + r.x1) / 2)
    a0 = (lambda r: r.x0) if d == 'H' else (lambda r: r.y0)
    a1 = (lambda r: r.x1) if d == 'H' else (lambda r: r.y1)
    rows = []
    for r in sorted(rs, key=key):
        if rows and abs(key(r) - rows[-1][0]) <= tol_ft * ppf:
            c, s, e, n = rows[-1]
            rows[-1] = ((c * n + key(r)) / (n + 1), min(s, a0(r)), max(e, a1(r)), n + 1)
        else:
            rows.append((key(r), a0(r), a1(r), 1))
    return rows


def measure(pdf, page_no, rooms_path, ppf, out):
    """For every room with a box (x0,y0,x1,y1 page points), the direction its fixture bodies run, from the vectors."""
    page = pymupdf.open(pdf)[page_no - 1]
    allb = bodies(page, ppf)
    res = []
    for rm in rd(rooms_path):
        if not all(rm.get(k) for k in ('x0', 'y0', 'x1', 'y1')):
            res.append(dict(room_id=rm['room_id'], orient_src='', orient_note='no room box: read the crop'))
            continue
        x0, x1 = sorted((num(rm['x0']), num(rm['x1'])))
        y0, y1 = sorted((num(rm['y0']), num(rm['y1'])))
        R = pymupdf.Rect(x0 + 0.5 * ppf, y0 + 0.5 * ppf, x1 - 0.5 * ppf, y1 - 0.5 * ppf)
        mine = [b for b in allb if R.contains(b)]
        # drop bodies nested in another body (lens lines, inner outlines)
        mine = [b for b in mine if not any(o != b and o.contains(b) and o.get_area() > b.get_area() for o in mine)]
        # fixtures repeat: keep the most common body size in the room (drops casework, doors, single arch shapes)
        size = lambda b: (2 * round(max(b.width, b.height) / 2), 2 * round(min(b.width, b.height) / 2))
        cls = collections.Counter(size(b) for b in mine)
        if cls and cls.most_common(1)[0][1] >= 2:
            top = max(cls, key=lambda k: (cls[k], k[0]))
            mine = [b for b in mine if size(b) == top]
        box = (x0, y0, x1, y1)
        note = ''
        if not mine:
            res.append(dict(room_id=rm['room_id'], n_bodies=0, long_axis=long_axis(*box), window_side=rm.get('window_side', ''),
                            orient_src='', orient_note='no elongated fixture body found (downlights / square fixtures / not drawn as shapes)'))
            continue
        lenH = sum(b.width for b in mine if b.width >= b.height)
        lenV = sum(b.height for b in mine if b.height > b.width)
        d = 'H' if lenH >= lenV else 'V'
        share = max(lenH, lenV) / (lenH + lenV)
        if share < 0.7:
            note = f'mixed directions ({share:.0%} run {d}) - check the crop'
        along = [b for b in mine if (b.width >= b.height) == (d == 'H')]
        rw = rows_of(along, d, ppf)
        la, vl, vw = relations(d, box, rm.get('window_side', ''))
        res.append(dict(room_id=rm['room_id'], row_dir=d, n_rows=len(rw),
                        row_len_ft=round(sorted((e - s) / ppf for _, s, e, _ in rw)[len(rw) // 2], 1),
                        n_bodies=len(mine), long_axis=la, window_side=rm.get('window_side', ''), rows_vs_long=vl,
                        rows_vs_window=vw, orient_src='vector', orient_note=note))
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, f'p{page_no}-orient.csv')
    wr(p, res, ORIENT_FIELDS)
    return p, res


def merge(obs, orient_rows):
    """Fill orientation columns of observations from an orient.csv (observation values that are already set win)."""
    by = {r['room_id']: r for r in orient_rows}
    for o in obs:
        r = by.get(o['room_id'])
        if not r:
            continue
        for k in ('row_dir', 'n_rows', 'row_len_ft', 'long_axis', 'rows_vs_long', 'rows_vs_window', 'orient_src'):
            if not o.get(k) and r.get(k) not in (None, ''):
                o[k] = r[k]
    return obs

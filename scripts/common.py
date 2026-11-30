"""Shared helpers. Lighting only: no power, circuits, panels or conduit in this free version."""
import csv, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
LIB = os.path.join(SKILL, 'library')
PRE = 'PRELIMINARY - NOT FOR CONSTRUCTION'
CTA = ('Want this trained on all your past projects, with power, circuits, panel schedules and Revit placement? '
       'Contact: hamzajabbar.online')


def rd(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return [{k.strip(): (v or '').strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def wr(path, rows, fields=None):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    fields = fields or (list(rows[0].keys()) if rows else ['empty'])
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def num(v, d=0.0):
    try:
        return float(str(v).replace(',', ''))
    except (TypeError, ValueError):
        return d


def room_types():
    return rd(os.path.join(LIB, 'room-types.csv'))


def category(room_type, name=''):
    """Map a free-text room type (or room name) to a library category (ASHRAE LPD, IES fc, textbook fixture)."""
    lib = room_types()
    for txt in (room_type, name):
        t = (txt or '').lower()
        if not t:
            continue
        for r in lib:
            if t == r['category']:
                return r
        for r in lib:
            if any(re.search(r'\b' + re.escape(a) + r'\b', t) for a in r['aliases'].split('|')):
                return r
    return dict(category='other', aliases='', ashrae_901_2013_lpd='0.90', ies_fc='20', textbook_fixture='T24',
                egress='N', em_rule_textbook='0')


def lpd_allow(cat, area):
    """ASHRAE 90.1-2013 Table 9.6.1 space-by-space allowance (W/sf). Storage under 50 sf is 1.24."""
    if cat['category'] == 'storage' and area < 50:
        return 1.24
    return num(cat['ashrae_901_2013_lpd'], 0.9)


def cu_llf(area, width_ft, ceiling_ft=9.0, workplane_ft=2.5, llf=0.8):
    """Lumen method: coefficient of utilisation from room cavity ratio (reflectances ~80/50/20), times LLF."""
    width_ft = max(width_ft, 3.0)
    length = max(area / width_ft, width_ft)
    h = max(ceiling_ft - workplane_ft, 1.0)
    rcr = 5 * h * (length + width_ft) / (length * width_ft)
    cu = max(0.35, min(0.85, 0.85 - 0.06 * rcr))
    return round(cu, 2), llf, round(rcr, 2)


def parse_mix(s):
    """'LG72x7 LG48x1' -> {'LG72': 7, 'LG48': 1}"""
    out = {}
    for tok in (s or '').replace(',', ' ').replace('+', ' ').split():
        m = re.fullmatch(r'(.+?)[xX*](\d+)', tok)
        if m:
            out[m[1]] = out.get(m[1], 0) + int(m[2])
    return out


def mix_str(mix):
    return ' '.join(f'{k}x{v}' for k, v in mix.items() if v)

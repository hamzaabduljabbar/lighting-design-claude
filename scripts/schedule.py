"""Read lumens and watts per fixture type from the fixture SCHEDULE page(s), from the words `render` wrote
(text layer, or OCR words when the schedule is drawn as outlines). Never assume a value the sheet prints.

Rows: a fixture tag in the TYPE column starts a row; the row runs to the next tag. Lumens come from the description
cell ("NOMINAL 800 INITIAL DELIVERED LUMENS PER LINEAR FOOT"), watts from the WATTAGE column ("6W / FT.", "20",
"LINEARS: 60 W  DOWNLIGHTS: 45 W"). "SAME AS TYPE X" rows inherit what they do not print.
`merge` writes the values into schedule.csv (per-ft values x length_ft for linear units) and marks the source."""
import collections, os, re
from common import rd, wr, num

TAG = re.compile(r'^[A-Z]{1,3}\d{1,3}[A-Z]{0,3}$')
LM = re.compile(r'([\d,]{2,7})\s*(?:INITIAL\s+)?(?:DELIVERED\s+)?LUMENS?(\s+PER\s+(?:LINEAR\s+)?(?:FOOT|FT))?', re.I)
WFT = re.compile(r'(\d+(?:\.\d+)?)\s*W\s*/\s*(?:LF|FT|FOOT)', re.I)
WEA = re.compile(r'(\d+(?:\.\d+)?)\s*W\b', re.I)


def _hdr(words, key):
    h = [w for w in words if w['text'].strip(':').upper() == key]
    return min(h, key=lambda w: w['y']) if h else None


def read_page(words, page, carry=None):
    """carry: header x positions from the previous schedule page (a continued table often has no header row)."""
    for w in words:
        w['x'], w['y'] = num(w['x']), num(w['y'])
    tags = [w for w in words if TAG.match(w['text'].strip('.,:')) and any(c.isdigit() for c in w['text'])]
    if not tags:
        return []
    cols = collections.Counter(round(w['x'] / 20) for w in tags)
    tx = 20 * max(cols, key=lambda c: (cols[c], -c))  # the x of the column with most tags (leftmost on a tie)
    tags = sorted((w for w in tags if abs(w['x'] - tx) <= 25), key=lambda w: w['y'])
    man, wat = _hdr(words, 'MANUFACTURER'), _hdr(words, 'WATTAGE')
    carry = carry if carry is not None else {}
    if man and man['y'] < min(t['y'] for t in tags):
        carry['man'] = man['x']
    if wat and wat['y'] < min(t['y'] for t in tags):
        carry['wat'] = wat['x']
    mx, wx = carry.get('man'), carry.get('wat')
    desc_r = (mx - 80) if mx and mx > tx else tx + 430
    out = []
    for i, t in enumerate(tags):
        y0 = t['y'] - 6
        y1 = tags[i + 1]['y'] - 6 if i + 1 < len(tags) else y0 + 260
        band = sorted((w for w in words if y0 <= w['y'] < y1), key=lambda w: (round(w['y'] / 4), w['x']))
        desc = ' '.join(w['text'] for w in band if tx - 30 <= w['x'] <= desc_r)
        wcol = ' '.join(w['text'] for w in band if wx and abs(w['x'] - wx) <= 50) if wx else ''
        whole = ' '.join(w['text'] for w in band)
        lm = lm_ft = ''
        m = LM.search(desc) or LM.search(whole)
        if m:
            v = num(m[1])
            lm_ft, lm = (v, '') if m[2] else ('', v)
        else:
            m = re.search(r'(?<![\w-])(\d{3,5})\s*LM', whole, re.I)  # catalog style "SBL4 4800LM"
            lm = num(m[1]) if m else ''
        wt = w_ft = ''
        src = 'wattage column'
        mf = WFT.search(wcol) or WFT.search(whole)
        if mf:
            w_ft = num(mf[1]); src = 'W/ft'
        else:
            ws = [num(x) for x in WEA.findall(wcol)]
            if ws:
                wt = sum(ws)
            else:
                nums = [num(x) for x in re.findall(r'(?<![\d.])(\d+(?:\.\d+)?)(?![\d.])', wcol)]
                nums = [x for x in nums if 0 < x < 500 and x not in (120, 208, 240, 277, 347, 480)]
                wt = nums[0] if nums else ''
        same = re.search(r'SAME AS (?:TYPE\s+)?([A-Z]{1,3}\d{1,3}[A-Z]{0,3})', desc, re.I)
        srcw = {w.get('source') or 'text' for w in band}
        out.append(dict(type=t['text'].strip('.,:'), lumens=lm, lumens_per_ft=lm_ft, watts=wt, w_per_ft=w_ft,
                        same_as=same[1] if same else '', page=page, word_source=','.join(sorted(srcw)),
                        description=re.sub(r'^\S+\s+', '', desc)[:90]))
    return out


def read(word_csvs):
    rows, carry = [], {}
    for p in word_csvs:
        pg = re.search(r'p(\d+)-words', os.path.basename(p))
        rows += read_page(rd(p), pg[1] if pg else '', carry)
    by = {}
    for r in rows:  # a type printed twice (continued sheet): keep the row with more values
        k = sum(1 for c in ('lumens', 'lumens_per_ft', 'watts', 'w_per_ft') if r[c] != '')
        if r['type'] not in by or k > by[r['type']][0]:
            by[r['type']] = (k, r)
    res = [r for _, r in by.values()]
    idx = {r['type']: r for r in res}
    for r in res:  # SAME AS TYPE X: inherit what this row does not print
        b = idx.get(r['same_as'])
        if b:
            if r['lumens'] == '' and r['lumens_per_ft'] == '':
                r['lumens'], r['lumens_per_ft'] = b['lumens'], b['lumens_per_ft']
            if r['watts'] == '' and r['w_per_ft'] == '':
                r['watts'], r['w_per_ft'] = b['watts'], b['w_per_ft']
    for r in res:
        miss = [c for c, a, b_ in (('lumens', 'lumens', 'lumens_per_ft'), ('watts', 'watts', 'w_per_ft')) if r[a] == '' and r[b_] == '']
        r['status'] = 'READ' if not miss else 'MISSING ' + '+'.join(miss) + ' - read the crop'
    return sorted(res, key=lambda r: r['type'])


def merge(sched_path, read_rows, label):
    """Write the read values into schedule.csv. Per-ft values x length_ft (the unit length used for the type)."""
    sch = rd(sched_path)
    idx = {r['type']: r for r in read_rows}
    changes = []
    for s in sch:
        r = idx.get(s['type'])
        if not r:
            if 'ASSUMED' in s.get('source', '').upper():
                changes.append(f"{s['type']}: not found on the schedule page - still ASSUMED")
            continue
        L = num(s.get('length_ft'), 1) or 1
        lm = r['lumens'] if r['lumens'] != '' else (num(r['lumens_per_ft']) * L if r['lumens_per_ft'] != '' else '')
        wt = r['watts'] if r['watts'] != '' else (num(r['w_per_ft']) * L if r['w_per_ft'] != '' else '')
        old = (s.get('lumens'), s.get('watts'))
        if lm != '':
            s['lumens'] = f'{num(lm):g}'
        if wt != '':
            s['watts'] = f'{num(wt):g}'
        per = ' per ft x %g ft' % L if (r['lumens_per_ft'] != '' or r['w_per_ft'] != '') else ''
        s['source'] = f"{label} p{r['page']} read{per}" + ('' if r['status'] == 'READ' else f" ({r['status']})")
        if old != (s['lumens'], s['watts']):
            changes.append(f"{s['type']}: lumens {old[0]} -> {s['lumens']}, watts {old[1]} -> {s['watts']}")
    wr(sched_path, sch, list(sch[0].keys()))
    return changes

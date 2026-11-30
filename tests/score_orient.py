"""Score a design against the real engineer's floor, INCLUDING row direction. Run only after the design is done.

A room passes LAYOUT only if its quantity is within +/-20% of the real one AND its row direction matches.
  real CSV  : room,real_qty,real_dir[,real_note]   real_dir = H | V (page as displayed) | n/a (no directional fixture)
              read from the real lighting sheet: `run.py orient` on the real page, or a crop when the vectors cannot say.
  AI table  : room-table.xlsx (skill) or a CSV with room_id + the quantity column
  AI fixtures: fixtures.csv with room_id,type_tag,rotation_deg (0 = runs H, 90 = runs V)
Direction of an AI room = majority rotation of its directional fixtures. Real directional + AI non-directional = FAIL.
Usage: python tests/score_orient.py --real real.csv --ai-table out/room-table.xlsx --ai-fixtures out/fixtures.csv
       --qty-col n_fixtures --dir-types "LG|L4|BL1|AL7|SL1B" [--merge 2C2=2C2-COR+2C2-LNG] --out score.csv"""
import argparse, collections, csv, re


def load_table(p):
    if p.endswith('.xlsx'):
        import openpyxl
        rows = list(openpyxl.load_workbook(p).active.iter_rows(values_only=True))
        h = list(rows[3])
        return [dict(zip(h, v)) for v in rows[4:] if v[0]]
    return list(csv.DictReader(open(p, encoding='utf-8')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--real', required=True); ap.add_argument('--ai-table', required=True); ap.add_argument('--ai-fixtures', required=True)
    ap.add_argument('--qty-col', default='n_fixtures'); ap.add_argument('--dir-types', required=True)
    ap.add_argument('--merge', action='append', default=[]); ap.add_argument('--out', required=True); ap.add_argument('--label', default='')
    A = ap.parse_args()
    merge = {}
    for m in A.merge:
        k, v = m.split('=')
        for x in v.split('+'):
            merge[x] = k
    key = lambda r: merge.get(str(r), str(r))
    qty = collections.Counter()
    for r in load_table(A.ai_table):
        qty[key(r['room_id'])] += float(r[A.qty_col] or 0)
    rot = collections.defaultdict(collections.Counter)
    dre = re.compile(A.dir_types)
    for f in csv.DictReader(open(A.ai_fixtures, encoding='utf-8')):
        if dre.fullmatch(f["type_tag"]):
            d = 'V' if round(float(f['rotation_deg'] or 0)) % 180 == 90 else 'H'
            rot[key(f['room_id'])][d] += 1
    out, n = [], collections.Counter()
    for r in csv.DictReader(open(A.real, encoding='utf-8')):
        room, rq, rd = r['room'], float(r['real_qty']), r['real_dir'].strip()
        aq = qty.get(room, 0)
        qok = (aq == 0) if rq == 0 else abs(aq - rq) <= 0.2 * rq
        ad = rot[room].most_common(1)[0][0] if rot.get(room) else 'n/a'
        scored = rd in ('H', 'V')
        ook = (ad == rd) if scored else None
        lay = qok and (ook is not False)
        n['rooms'] += 1; n['qty'] += qok; n['scored'] += scored; n['orient'] += bool(ook); n['layout'] += lay
        out.append(dict(room=room, real_qty=rq, ai_qty=round(aq, 1), qty=('PASS' if qok else 'FAIL'), real_dir=rd, ai_dir=ad,
                        orientation=('PASS' if ook else 'FAIL') if scored else 'n/a', layout=('PASS' if lay else 'FAIL'),
                        real_note=r.get('real_note', '')))
    with open(A.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
    print(f"{A.label} rooms {n['rooms']}: qty +/-20% {n['qty']}/{n['rooms']}, orientation {n['orient']}/{n['scored']}, "
          f"layout incl. orientation {n['layout']}/{n['rooms']}")
    for o in out:
        if o['layout'] == 'FAIL':
            print('  FAIL', o['room'], f"qty {o['ai_qty']} vs {o['real_qty']}", f"dir {o['ai_dir']} vs {o['real_dir']}")


if __name__ == '__main__':
    main()

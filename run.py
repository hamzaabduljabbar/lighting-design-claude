"""autoConst-lighting-draft: draft a floor's LIGHTING layout in your engineer's style.
Steps:  render -> detect -> (Claude writes observations.csv) -> learn -> (engineer edits) approve -> design
Lighting only. PRELIMINARY - NOT FOR CONSTRUCTION."""
import argparse, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scripts'))
from common import rd, CTA  # noqa: E402


def pages_arg(s):
    return [int(x) for x in s.replace(' ', '').split(',') if x]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sp = ap.add_subparsers(dest='cmd', required=True)
    a = sp.add_parser('render', help='page PNGs, zoom tiles, words (text layer or OCR), scale check')
    a.add_argument('--pdf', required=True); a.add_argument('--pages', required=True, type=pages_arg); a.add_argument('--out', required=True)
    a.add_argument('--ocr', choices=['auto', 'always', 'never'], default='auto',
                   help='auto: OCR when the text layer has no fixture tags / schedule values (outlined text)')
    a = sp.add_parser('crop', help='zoomed PNG of a box (plan points) or grid cell of a page; rotation-safe')
    a.add_argument('--pdf', required=True); a.add_argument('--page', required=True, type=int); a.add_argument('--out', required=True)
    a.add_argument('--box', help='x0,y0,x1,y1 in plan points (same frame as p<N>.png, words.csv, rooms.csv)')
    a.add_argument('--cell', help="grid cell like r2c3 (1-based) of --grid"); a.add_argument('--grid', default='4x4')
    a.add_argument('--dpi', type=int, default=200)
    a = sp.add_parser('detect', help='fixture-symbol candidates on the designed lighting sheet')
    a.add_argument('--pdf', required=True); a.add_argument('--page', required=True, type=int); a.add_argument('--out', required=True)
    a.add_argument('--pt-per-ft', type=float); a.add_argument('--rooms', help='optional room rectangles CSV to count per room')
    a = sp.add_parser('learn', help='observations.csv + schedule.csv -> DRAFT rulebook')
    a.add_argument('--observations', required=True); a.add_argument('--schedule', required=True); a.add_argument('--out', required=True)
    a = sp.add_parser('approve', help='engineer approves rulebook.csv (gate before design)')
    a.add_argument('--out', required=True); a.add_argument('--by', required=True)
    a = sp.add_parser('design', help='design the target floor')
    a.add_argument('--pdf', required=True, help='architectural PDF'); a.add_argument('--page', required=True, type=int)
    a.add_argument('--rooms', required=True, help='target rooms CSV (Claude, from the arch plan)')
    a.add_argument('--out', required=True); a.add_argument('--title', default='Target floor')
    a.add_argument('--pt-per-ft', type=float, required=True)
    a.add_argument('--rulebook', help='approved rulebook.csv (omit with --mode textbook-only)')
    a.add_argument('--schedule', help='fixture schedule CSV of the designed set')
    a.add_argument('--owner-rules', help='owner-rules.csv (Claude converts the owner standard with prompts/owner-rules.md)')
    a.add_argument('--owner-fixtures', help='extra fixture types the owner standard names')
    a.add_argument('--owner-source', default='', help='the original owner standard file (for the log)')
    a.add_argument('--exits', help='exits.csv (sign locations from the egress plan)')
    a.add_argument('--em-lumens', type=float, default=1400, help='lumens per fixture in emergency mode (battery pack)')
    a.add_argument('--mode', choices=['learned', 'textbook-only'], default='learned')
    A = ap.parse_args()

    if A.cmd == 'render':
        from pages import render
        for r in render(A.pdf, A.pages, A.out, ocr=A.ocr):
            print(r)
            if not r['pt_per_ft']:
                print(f"  p{r['page']}: no scale found - normal on schedule/lighting sheets without a dimension string; "
                      'read the scale from the title block or use the arch page value (1/8 in = 1 ft -> 9)')
    elif A.cmd == 'crop':
        from pages import crop
        box = [float(v) for v in A.box.split(',')] if A.box else None
        print(crop(A.pdf, A.page, A.out, box, A.cell, A.grid, A.dpi))
    elif A.cmd == 'detect':
        from detect import detect
        summ, rows = detect(A.pdf, A.page, A.out, A.pt_per_ft, A.rooms)
        print(f'{len(rows)} candidates in {len(summ)} size classes -> {A.out}/p{A.page}-candidates.png (verify visually)')
        for s in summ:
            print(' ', s)
    elif A.cmd == 'learn':
        from learn import learn
        rb = learn(A.observations, A.schedule, A.out)
        print(f'DRAFT rulebook: {len(rb)} room types -> {A.out}/rulebook.md. Show it to the engineer, edit, then run approve.')
    elif A.cmd == 'approve':
        from learn import approve
        print('approved, sha256', approve(A.out, A.by)[:12])
    elif A.cmd == 'design':
        from learn import check_approved
        from design import design
        from outputs import write_all
        rb = None
        if A.mode == 'learned':
            if not (A.rulebook and A.schedule):
                sys.exit('learned mode needs --rulebook and --schedule (or use --mode textbook-only)')
            ok = check_approved(A.rulebook)
            if not ok:
                sys.exit('rulebook.csv is not approved (or changed since approval). Show rulebook.md to the engineer, then run approve.')
            rb = rd(A.rulebook)
        sched = {r['type']: r for r in rd(A.schedule)} if A.schedule else {}
        if A.owner_fixtures:
            for r in rd(A.owner_fixtures):
                r.setdefault('source', 'owner standard')
                sched[r['type']] = r
        owner = rd(A.owner_rules) if A.owner_rules else None
        t, fx, ex, cf, notes, allfx = design(A.rooms, sched, A.mode, rb, owner, A.exits, A.pt_per_ft, A.em_lumens)
        inputs = {'architectural plan': f'{os.path.basename(A.pdf)} p{A.page}', 'rooms': os.path.basename(A.rooms),
                  'rulebook': (A.rulebook + f" (approved by {ok['approved_by']})") if rb else 'none (textbook-only)',
                  'schedule': A.schedule or 'library/textbook-fixtures.csv',
                  'owner standard': (A.owner_source or A.owner_rules or 'none'), 'exits': A.exits or 'estimated'}
        tot = write_all(A.out, A.mode, A.title, t, fx, ex, cf, notes, allfx, A.pdf, A.page, A.pt_per_ft, inputs)
        json.dump(tot, open(os.path.join(A.out, 'totals.json'), 'w'), indent=1)
        print(json.dumps(tot))
        for n in notes:
            print('FLAG', n)
    print(CTA)


if __name__ == '__main__':
    main()

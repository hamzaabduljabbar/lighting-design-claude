"""autoConst-lighting-draft: draft a floor's LIGHTING layout in your engineer's style.
Steps:  render -> schedule -> detect -> (Claude writes observations.csv) -> learn -> (engineer edits) approve -> design
        -> correct (the user's fixes become rulebook edits, logged, then redesign)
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
    a = sp.add_parser('schedule', help='lumens / watts per fixture type from the schedule page words (text or OCR)')
    a.add_argument('--words', required=True, nargs='+', help='p<N>-words.csv from render (schedule pages)')
    a.add_argument('--out', required=True); a.add_argument('--merge', help='schedule.csv to fill with the read values')
    a.add_argument('--label', default='schedule sheet', help='sheet name for the source column, e.g. EL601')
    a = sp.add_parser('detect', help='fixture-symbol candidates on the designed lighting sheet')
    a.add_argument('--pdf', required=True); a.add_argument('--page', required=True, type=int); a.add_argument('--out', required=True)
    a.add_argument('--pt-per-ft', type=float); a.add_argument('--rooms', help='optional room rectangles CSV to count per room')
    a = sp.add_parser('orient', help='row direction / rows / row length per room box, from the designed sheet vectors')
    a.add_argument('--pdf', required=True); a.add_argument('--page', required=True, type=int); a.add_argument('--out', required=True)
    a.add_argument('--rooms', required=True, help='CSV with room_id,x0,y0,x1,y1[,window_side] in plan points (designed floor)')
    a.add_argument('--pt-per-ft', type=float, required=True)
    a = sp.add_parser('learn', help='observations.csv + schedule.csv -> DRAFT rulebook')
    a.add_argument('--observations', required=True); a.add_argument('--schedule', required=True); a.add_argument('--out', required=True)
    a.add_argument('--orient', action='append', default=[], help='p<N>-orient.csv from `orient` (fills blank orientation columns)')
    a.add_argument('--allow-assumed', action='store_true', help='only when the schedule sheet truly does not print lumens/W')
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
    a = sp.add_parser('correct', help="turn the user's fix (a sentence or an edited DXF) into rulebook edits, log, redesign")
    a.add_argument('--rulebook', required=True, help='learned/rulebook.csv (per-firm, local)')
    a.add_argument('--say', help='the correction in plain language (logged as the reason)')
    a.add_argument('--set', action='append', default=[], help='room_type.field=value (Claude writes these from --say)')
    a.add_argument('--dxf', help="the user's edited copy of out/lighting-prelim.dxf")
    a.add_argument('--out', help='design output folder (has design-args.json and the tool DXF); needed for --dxf and redesign')
    a.add_argument('--apply', action='store_true', help='apply the pending correction (after the user approved the diff)')
    a.add_argument('--by', help='who approved the correction')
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
    elif A.cmd == 'schedule':
        from schedule import read, merge
        from common import wr
        rows = read(A.words)
        wr(os.path.join(A.out, 'schedule-read.csv'), rows)
        for r in rows:
            print(f"  {r['type']:6} lumens {r['lumens'] or '-'} lm/ft {r['lumens_per_ft'] or '-'} W {r['watts'] or '-'} W/ft {r['w_per_ft'] or '-'}  {r['status']}")
        print(f"-> {A.out}/schedule-read.csv. Check MISSING rows on a crop; never leave a value ASSUMED that the sheet prints.")
        if A.merge:
            for c in merge(A.merge, rows, A.label):
                print('  updated', c)
    elif A.cmd == 'correct':
        import correct as C
        if A.apply:
            if not A.by:
                sys.exit('--apply needs --by "<name>" (the person who approved the diff)')
            print(C.apply(A.rulebook, A.by, A.out))
        elif A.dxf:
            if not A.out:
                sys.exit('--dxf needs --out (the design folder with lighting-prelim.dxf and design-args.json)')
            print(C.propose(A.rulebook, C.from_dxf(A.rulebook, A.out, A.dxf)))
        elif A.say:
            if not A.set:
                sys.exit('--say needs at least one --set room_type.field=value (Claude writes them from the sentence; see SKILL.md)')
            print(C.propose(A.rulebook, C.from_text(A.rulebook, A.say, A.set)))
        else:
            sys.exit('correct needs --say + --set, or --dxf, or --apply')
    elif A.cmd == 'detect':
        from detect import detect
        summ, rows = detect(A.pdf, A.page, A.out, A.pt_per_ft, A.rooms)
        print(f'{len(rows)} candidates in {len(summ)} size classes -> {A.out}/p{A.page}-candidates.png (verify visually)')
        for s in summ:
            print(' ', s)
    elif A.cmd == 'orient':
        from orient import measure
        p, res = measure(A.pdf, A.page, A.rooms, A.pt_per_ft, A.out)
        for r in res:
            print(' ', {k: v for k, v in r.items() if v not in ('', None)})
        print(f'-> {p}. Check each room on a crop (`run.py crop`); fix wrong rows in observations.csv (orient_src=crop).')
    elif A.cmd == 'learn':
        from learn import learn
        rb = learn(A.observations, A.schedule, A.out, A.orient, A.allow_assumed)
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
        import pymupdf
        json.dump(dict(argv=sys.argv[1:], cwd=os.getcwd(), rooms=A.rooms, schedule=A.schedule, pt_per_ft=A.pt_per_ft,
                       page_height_pt=pymupdf.open(A.pdf)[A.page - 1].rect.height), open(os.path.join(A.out, 'design-args.json'), 'w'), indent=1)
        print(json.dumps(tot))
        for n in notes:
            print('FLAG', n)
    print(CTA)


if __name__ == '__main__':
    main()

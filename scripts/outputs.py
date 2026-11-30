"""Write the deliverables: room-table.xlsx, fixture-schedule.xlsx, conflicts.csv, design-log.md,
preview PNG/PDF (fixtures marked on the architectural plan), editable DXF (feet). All PRELIMINARY."""
import collections, math, os
import pymupdf, ezdxf
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from common import wr, num, PRE
from design import TEXTBOOK_LABEL

COLORS = [(0, 0, 1), (0, .55, 0), (.6, 0, .6), (1, .5, 0), (0, .6, .6), (.5, .3, 0), (.3, .3, .3)]


def xlsx(path, title, rows, sub=''):
    wb = Workbook()
    ws = wb.active
    ws.title = 'data'
    ws.append([PRE])
    ws['A1'].font = Font(bold=True, color='C00000', size=14)
    ws.append([title + (f'  |  {sub}' if sub else '')])
    ws['A2'].font = Font(bold=True)
    ws.append([])
    if rows:
        hdr = list(rows[0].keys())
        ws.append(hdr)
        for c in ws[4]:
            c.font = Font(bold=True, color='FFFFFF')
            c.fill = PatternFill('solid', fgColor='305496')
            c.alignment = Alignment(wrap_text=True, vertical='top')
        for r in rows:
            ws.append([r[h] for h in hdr])
        for i, h in enumerate(hdr, 1):
            L = max([len(str(h))] + [len(str(r[h])) for r in rows])
            ws.column_dimensions[ws.cell(4, i).column_letter].width = min(max(8, L + 2), 60)
        ws.freeze_panes = 'A5'
    wb.save(path)


def schedule_rows(fixtures, ex, allfx):
    out = []
    by = collections.Counter(f['type_tag'] for f in fixtures)
    em = collections.Counter(f['type_tag'] for f in fixtures if f['emergency'] == 'Y')
    for t, n in sorted(by.items()):
        fx = allfx[t]
        lin = fx.get('mounting', '').lower().startswith(('surface', 'pendant')) and num(fx.get('length_ft')) >= 2 and num(fx.get('width_ft')) <= 1
        out.append(dict(type=t, description=fx['description'], mounting=fx.get('mounting', ''), lumens=fx['lumens'], watts=fx['watts'],
                        qty=n, qty_emergency=em[t], linear_ft=round(n * num(fx.get('length_ft')), 1) if lin else '',
                        total_w=round(n * num(fx['watts']), 1), source=fx.get('source', 'schedule'), status=PRE))
    for t, n in sorted(collections.Counter(e['type'] for e in ex).items()):
        fx = allfx.get(t, dict(description='Exit sign', mounting='', lumens='', watts=3))
        out.append(dict(type=t, description=fx['description'], mounting=fx.get('mounting', ''), lumens='', watts=fx['watts'],
                        qty=n, qty_emergency=n, linear_ft='', total_w=round(n * num(fx['watts']), 1), source=fx.get('source', 'schedule'), status=PRE))
    return out


def preview(pdf, page_no, fixtures, ex, out, title, ppf, allfx):
    d = pymupdf.open(pdf)
    p = d[page_no - 1]
    xs = [f['x_pt'] for f in fixtures] + [e['x_pt'] for e in ex]
    ys = [f['y_pt'] for f in fixtures] + [e['y_pt'] for e in ex]
    pad = 15 * ppf / 9
    clip = pymupdf.Rect(min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad) & p.rect
    z = min(1.6, 2400 / max(clip.width, 1))
    pix = p.get_pixmap(matrix=pymupdf.Matrix(z, z), clip=clip)
    doc = pymupdf.open()
    pg = doc.new_page(width=pix.width, height=pix.height + 90)
    pg.insert_image(pymupdf.Rect(0, 0, pix.width, pix.height), pixmap=pix)
    types = sorted({f['type_tag'] for f in fixtures})
    col = {t: COLORS[i % len(COLORS)] for i, t in enumerate(types)}

    def P(x, y):
        return pymupdf.Point((x - clip.x0) * z, (y - clip.y0) * z)
    for f in fixtures:
        c = P(f['x_pt'], f['y_pt'])
        fx = allfx[f['type_tag']]
        L, W = max(num(fx.get('length_ft'), 2), 1) * ppf * z / 2, max(num(fx.get('width_ft'), 1), .5) * ppf * z / 2
        if f['rotation_deg'] == 90:
            L, W = W, L
        r = pymupdf.Rect(c.x - L, c.y - W, c.x + L, c.y + W)
        pg.draw_rect(r, color=col[f['type_tag']], fill=(1, 0, 0) if f['emergency'] == 'Y' else None, fill_opacity=.45, width=2)
        pg.insert_text((r.x0, r.y0 - 2), f['type_tag'], fontsize=9, color=col[f['type_tag']])
    for e in ex:
        c = P(e['x_pt'], e['y_pt'])
        pg.draw_circle(c, 8, color=(1, 0, 0), width=2.5)
        pg.insert_text((c.x + 10, c.y + 4), e['type'], fontsize=10, color=(1, 0, 0))
    leg = ', '.join(f'{t}' for t in types)
    pg.insert_text((15, pix.height + 25), f'{PRE}   {title}', fontsize=14, color=(.75, 0, 0))
    pg.insert_text((15, pix.height + 50), f'{len(fixtures)} fixtures ({leg}) + {len(ex)} exit signs. Red fill = emergency, red circle = exit sign. '
                   f'Background = architectural plan p{page_no}.', fontsize=12)
    pg.insert_text((15, pix.height + 72), 'Lighting only. Engineer of record to review and design power, circuiting and controls.', fontsize=12)
    doc.save(out + '.pdf')
    pg.get_pixmap().save(out + '.png')


SYMS = {}


def dxf(pdf, page_no, fixtures, ex, sched, allfx, out, title, ppf):
    src = pymupdf.open(pdf)
    page = src[page_no - 1]
    M = page.rotation_matrix
    H = page.rect.height

    def F(x, y):
        return (x / ppf, (H - y) / ppf)
    doc = ezdxf.new('R2018', setup=True)
    doc.header['$INSUNITS'] = 2  # feet
    doc.header['$MEASUREMENT'] = 0
    for n, c in [('A-ANNO-XREF-BKGD', 8), ('E-LITE-FIXT', 5), ('E-LITE-EMER', 1), ('E-LITE-EXIT', 1),
                 ('E-LITE-TAGS', 3), ('E-ANNO-SCHED', 7), ('E-ANNO-TITL', 7)]:
        doc.layers.add(n, color=c)
    msp = doc.modelspace()
    bg = dict(layer='A-ANNO-XREF-BKGD')
    for d in page.get_drawings():
        for it in d['items']:
            k = it[0]
            if k == 'l':
                pts = [it[1], it[2]]
            elif k == 're':
                r = it[1]; pts = [r.tl, r.tr, r.br, r.bl, r.tl]
            elif k == 'qu':
                q = it[1]; pts = [q.ul, q.ur, q.lr, q.ll, q.ul]
            elif k == 'c':
                p0, p1, p2, p3 = it[1:5]
                pts = [p0 * (1 - t) ** 3 + p1 * 3 * t * (1 - t) ** 2 + p2 * 3 * t * t * (1 - t) + p3 * t ** 3 for t in (0, .25, .5, .75, 1)]
            else:
                continue
            msp.add_lwpolyline([F(*(p * M)) for p in pts], dxfattribs=bg)
    for b in page.get_text('dict')['blocks']:
        for ln in b.get('lines', []):
            t = ' '.join(sp['text'] for sp in ln['spans']).strip()
            if not t:
                continue
            sp = ln['spans'][0]
            o = pymupdf.Point(sp['origin']) * M
            v = pymupdf.Point(*ln['dir']) * M - pymupdf.Point(0, 0) * M
            msp.add_text(t, height=max(sp['size'] * 0.72 / ppf, 0.1), rotation=math.degrees(math.atan2(-v.y, v.x)),
                         dxfattribs=dict(bg, insert=F(o.x, o.y)))
    attrs = ['TYPE', 'ROOM', 'WATTS', 'EMERGENCY', 'ID']
    for t in sorted({f['type_tag'] for f in fixtures}):
        fx = allfx[t]
        L, W = max(num(fx.get('length_ft'), 2), .5), max(num(fx.get('width_ft'), 1), .3)
        blk = doc.blocks.new(name=f'LITE-{t}')
        blk.add_lwpolyline([(-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2)], close=True)
        if W >= 1:
            blk.add_line((-L / 2, -W / 2), (L / 2, W / 2)); blk.add_line((-L / 2, W / 2), (L / 2, -W / 2))
        for i, a in enumerate(attrs):
            blk.add_attdef(a, (0, -0.6 - 0.4 * i), dxfattribs=dict(height=0.3, flags=1))
    for t in sorted({e['type'] for e in ex}):
        blk = doc.blocks.new(name=f'EXIT-{t}')
        blk.add_lwpolyline([(-0.75, -0.3), (0.75, -0.3), (0.75, 0.3), (-0.75, 0.3)], close=True)
        blk.add_text('EXIT', height=0.35, dxfattribs=dict(insert=(-0.6, -0.17)))
        for i, a in enumerate(attrs + ['FACES']):
            blk.add_attdef(a, (0, -0.8 - 0.4 * i), dxfattribs=dict(height=0.3, flags=1))
    tag = dict(layer='E-LITE-TAGS')
    for f in fixtures:
        em = f['emergency'] == 'Y'
        lay = 'E-LITE-EMER' if em else 'E-LITE-FIXT'
        ins = F(f['x_pt'], f['y_pt'])
        ref = msp.add_blockref(f"LITE-{f['type_tag']}", ins, dxfattribs=dict(layer=lay, rotation=f['rotation_deg']))
        ref.add_auto_attribs(dict(TYPE=f['type_tag'], ROOM=f['room_id'], WATTS=f'{num(f["watts"]):g}', EMERGENCY='Y' if em else 'N', ID=f['fixture_id']))
        for a in ref.attribs:
            a.dxf.layer = lay
        msp.add_text(f['type_tag'] + (' EM' if em else ''), height=0.4, dxfattribs=dict(tag, insert=(ins[0] + 2.3, ins[1] + 0.1)))
    for e in ex:
        ins = F(e['x_pt'], e['y_pt'])
        ref = msp.add_blockref(f"EXIT-{e['type']}", ins, dxfattribs=dict(layer='E-LITE-EXIT'))
        ref.add_auto_attribs(dict(TYPE=e['type'], ROOM=e['room_id'], WATTS=f"{num(e['watts']):g}", EMERGENCY='Y', ID=e['sign_id'], FACES=str(e['faces'])))
        for a in ref.attribs:
            a.dxf.layer = 'E-LITE-EXIT'
    PW, PH = page.rect.width / ppf, page.rect.height / ppf
    tx, ty = PW + 15, PH
    ti = dict(layer='E-ANNO-TITL')
    msp.add_text(PRE, height=2.5, dxfattribs=dict(ti, insert=(tx, ty)))
    msp.add_text(title, height=1.4, dxfattribs=dict(ti, insert=(tx, ty - 4)))
    msp.add_text(f'Background: {os.path.basename(pdf)} page {page_no}. Units: feet ({ppf:g} pt/ft). Lighting only - no circuits/power. Engineer of record to verify.',
                 height=1.0, dxfattribs=dict(ti, insert=(tx, ty - 6.5)))
    sd = dict(layer='E-ANNO-SCHED')
    y = ty - 11
    msp.add_text('FIXTURE SCHEDULE', height=1.4, dxfattribs=dict(sd, insert=(tx, y)))
    y -= 3
    cols = [('type', 0), ('description', 7), ('qty', 90), ('qty_emergency', 96), ('total_w', 104)]
    for c, dx in cols:
        msp.add_text(c.upper(), height=0.9, dxfattribs=dict(sd, insert=(tx + dx, y)))
    for r in sched:
        y -= 1.8
        for c, dx in cols:
            msp.add_text(str(r[c])[:80], height=0.8, dxfattribs=dict(sd, insert=(tx + dx, y)))
    doc.saveas(out)
    # verify by reading back
    chk = ezdxf.readfile(out)
    cnt, w = collections.Counter(), 0.0
    for ins in chk.modelspace().query('INSERT'):
        a = {x.dxf.tag: x.dxf.text for x in ins.attribs}
        if 'TYPE' in a:
            cnt[a['TYPE']] += 1
            w += num(a['WATTS'])
    want = {r['type']: r['qty'] for r in sched}
    ok = all(cnt[t] == q for t, q in want.items()) and abs(w - sum(num(r['total_w']) for r in sched)) < 0.5
    return ok, dict(cnt), w


def write_all(o, mode, title, table, fixtures, ex, conflicts, notes, allfx, pdf, page_no, ppf, inputs):
    os.makedirs(o, exist_ok=True)
    label = TEXTBOOK_LABEL if mode == 'textbook-only' else 'Learned from your engineer\'s designed floor (approved rulebook)'
    sched = schedule_rows(fixtures, ex, allfx)
    xlsx(os.path.join(o, 'room-table.xlsx'), f'{title} - room table', table, label)
    xlsx(os.path.join(o, 'fixture-schedule.xlsx'), f'{title} - fixture schedule', sched, label)
    wr(os.path.join(o, 'conflicts.csv'), conflicts, ['room_id', 'topic', 'owner_rule', 'learned_rule', 'textbook_procedure', 'chosen', 'why'])
    wr(os.path.join(o, 'fixtures.csv'), fixtures)
    wr(os.path.join(o, 'exit-signs.csv'), ex, ['sign_id', 'type', 'x_pt', 'y_pt', 'room_id', 'faces', 'watts', 'reason', 'status'])
    preview(pdf, page_no, fixtures, ex, os.path.join(o, 'preview'), f'{title} - {label}', ppf, allfx)
    ok, cnt, w = dxf(pdf, page_no, fixtures, ex, sched, allfx, os.path.join(o, 'lighting-prelim.dxf'), f'{title} - preliminary lighting ({label})', ppf)
    A = sum(r['area_sf'] for r in table)
    W = sum(r['installed_w'] for r in table) + sum(num(e['watts']) for e in ex)
    allow = sum(r['ashrae_901_2013_allow'] * r['area_sf'] for r in table)
    nfix = sum(r['n_fixtures'] for r in table)
    nem = sum(r['emergency'] for r in table)
    by = collections.Counter()
    for r in table:
        by[r['fixture_type']] += r['n_fixtures']
    tot = dict(rooms=len(table), area_sf=round(A), fixtures=nfix, by_type=dict(by), exit_signs=len(ex), emergency=nem,
               watts=round(W), w_per_sf=round(W / A, 3) if A else 0, ashrae_allow_w=round(allow), dxf_ok=ok)
    with open(os.path.join(o, 'design-log.md'), 'w', encoding='utf-8') as f:
        f.write(f'# {title} - preliminary lighting design log\n\n**{PRE}**\n\n**Mode:** {mode}. {label}.\n\n')
        f.write('**Precedence:** owner rules > learned rulebook > textbook procedure (lumen method, CU from room cavity ratio, LLF 0.8). '
                'Checks: ASHRAE 90.1-2013 space-by-space LPD, NFPA 101 7.9 (1 fc avg egress in EM mode), 7.10 exit signs.\n\n')
        f.write('**Inputs:**\n' + ''.join(f'- {k}: {v}\n' for k, v in inputs.items()) + '\n')
        f.write(f"## Totals\n- {nfix} fixtures {dict(by)} + {len(ex)} exit signs; {nem} emergency fixtures.\n"
                f"- {W:,.0f} W over {A:,.0f} sf = {W / A:.2f} W/sf. ASHRAE 90.1-2013 space-by-space allowance {allow:,.0f} W "
                f"-> {'PASS' if W <= allow else 'FAIL'} (trade-off across spaces).\n"
                f"- Conflicts logged: {len(conflicts)} (`conflicts.csv`). DXF read-back check: {'OK' if ok else 'MISMATCH'} {cnt}.\n\n")
        f.write('## Rooms\n| Room | Name | sf | Fixtures | W/sf vs allow | calc fc / target | EM | Egress EM | Source | Conf | Deviations |\n|---|---|---|---|---|---|---|---|---|---|---|\n')
        for r in table:
            f.write(f"| {r['room_id']} | {r['name']} | {r['area_sf']:g} | {r['n_fixtures']} {r['fixture_type']} | {r['w_per_sf']:.2f} / {r['ashrae_901_2013_allow']} {r['lpd']} | "
                    f"{r['calc_fc']} / {r['target_fc']:g} | {r['emergency']} ({r.get('em_reason', '')}) | {r['nfpa_egress']} | {r['rule_source']} | {r['confidence']} | {r['deviations']} |\n")
        f.write('\n## Exit signs\n' + ''.join(f"- {e['sign_id']} {e['type']} ({e['faces']} face) in {e['room_id']}: {e['reason']}\n" for e in ex))
        f.write('\n## Flags for the engineer\n' + (''.join(f'- {n}\n' for n in notes) or '- none\n'))
        f.write('\n## Not in this design\nPower, circuiting, panel schedules, conduit and controls wiring are not included (lighting only). '
                'Controls intent from an owner standard is not designed here.\n')
    return tot

"""Design one floor's lighting, room by room.
Precedence: owner rules > learned rulebook (approved) > textbook procedure (lumen method).
Checks every room: lumen method (calc fc), ASHRAE 90.1-2013 space-by-space LPD, NFPA 101 7.9 emergency
(1 fc avg on egress in EM mode), exit signs per NFPA 101 7.10 (locations from exits.csv).
Lighting only - no power, circuits, panels or conduit."""
import math, re
from common import rd, num, category, lpd_allow, cu_llf, PRE
import os
from common import LIB
from orient import page_dir, relations, long_axis, window_axis, is_corner, corner_dir, building_axis

TEXTBOOK_LABEL = "TEXTBOOK-ONLY: reasonable design + load estimate, not your engineer's style"


def ies_target(cat):
    return num(cat['ies_fc'], 20)


def textbook_count(cat, area, w_ft, ceil, fx):
    fc = ies_target(cat)
    cu, llf, rcr = cu_llf(area, w_ft, ceil, 0 if cat['egress'] == 'Y' else 2.5)
    n = max(1, math.ceil(fc * area / (num(fx['lumens']) * cu * llf)))
    return n, fc, cu, rcr


def textbook_em(cat, n, area):
    r = cat['em_rule_textbook']
    if r == 'all':
        return n
    if r == 'half of fixtures':
        return math.ceil(n / 2)
    if r.endswith('%'):
        return max(1, math.ceil(n * num(r[:-1]) / 100))
    if r.startswith('1 if <500'):
        return 1 if area < 500 else 2
    if r.startswith('1 if >100'):
        return 1 if area > 100 else 0
    return int(num(r))


def textbook_fixture(cat, area, fx):
    t = cat['textbook_fixture']
    if t == 'S4' and area < 60:  # procedure step 7: 4 ft strip breaks LPD in tiny rooms
        t = 'S2'
    return t if t in fx else next(iter(fx))


def design(rooms_path, sched, mode, rulebook=None, owner=None, exits=None, ppf=9.0, em_lm=1400):
    """sched: {type: row}. rulebook: list of rows or None (textbook-only). owner: list of rows or None."""
    tb_fx = {r['type']: r for r in rd(os.path.join(LIB, 'textbook-fixtures.csv'))}
    allfx = dict(tb_fx)
    allfx.update(sched)
    rooms = rd(rooms_path)
    rb_by_type = {r['room_type']: r for r in (rulebook or [])}
    own = {r['room_type'].lower(): r for r in (owner or [])}
    table, fixtures, conflicts, notes = [], [], [], []
    bax = building_axis([(min(num(r['x0']), num(r['x1'])), min(num(r['y0']), num(r['y1'])),
                          max(num(r['x0']), num(r['x1'])), max(num(r['y0']), num(r['y1'])))
                         for r in rooms if all(r.get(k) for k in ('x0', 'y0', 'x1', 'y1'))])

    def C(room, topic, owner_v, rule_v, proc_v, chosen, why):
        conflicts.append(dict(room_id=room, topic=topic, owner_rule=owner_v, learned_rule=rule_v,
                              textbook_procedure=proc_v, chosen=chosen, why=why))

    for rm in rooms:
        rid, name, rtype = rm['room_id'], rm.get('name', ''), rm['room_type']
        A = num(rm['area_sf'])
        cat = category(rtype, name)
        ceil = num(rm.get('ceiling_ft'), 9.0) or 9.0
        has_rect = all(rm.get(k) for k in ('x0', 'y0', 'x1', 'y1'))
        if has_rect:
            wpt, hpt = abs(num(rm['x1']) - num(rm['x0'])), abs(num(rm['y1']) - num(rm['y0']))
            w_ft, len_ft = min(wpt, hpt) / ppf, max(wpt, hpt) / ppf
        else:
            w_ft = len_ft = math.sqrt(A)
        if num(rm.get('width_ft')):
            w_ft = num(rm['width_ft'])
        if num(rm.get('length_ft')):
            len_ft = num(rm['length_ft'])
        conf = 'MED'
        dev = []
        # ---- textbook procedure (always computed: fallback + comparison)
        tb_type = textbook_fixture(cat, A, tb_fx)
        tb_n, tb_fc, _, _ = textbook_count(cat, A, w_ft, ceil, tb_fx[tb_type])
        proc_txt = f'{tb_n} {tb_type} for {tb_fc:g} fc (IES, lumen method)'
        # ---- learned rule
        rule = rb_by_type.get(rtype)
        if rule is None and rulebook:
            same = [r for r in rulebook if r['category'] == cat['category']]
            if same:
                rule = max(same, key=lambda r: int(num(r['n_rooms'])))
                dev.append(f"no '{rtype}' rule learned; used '{rule['room_type']}' rule (same category {cat['category']})")
                C(rid, 'rule gap', '', f"used {rule['room_type']}", proc_txt, f"{rule['room_type']} rule", 'nearest learned room type')
                conf = 'LOW'
        orule = rule  # row direction is learned even when the count rule stays on the procedure
        lowfb = None
        if rule and rule.get('use_rule', 'learned') == 'procedure':
            lowfb = rule
            rule = None
        if rule:
            ftype = rule['fixture_type']
            if rule['count_rule'] == 'fixed':
                n = int(num(rule['fixed_count'], 1))
                lo_hi = [num(x) for x in rule['area_range_sf'].split('-')]
                if A > 2 * lo_hi[1]:
                    n = max(n, round(A / num(rule['sf_per_fixture'])))
                    dev.append(f"area {A:.0f} sf > 2x learned max {lo_hi[1]:.0f}: switched to 1 per {rule['sf_per_fixture']} sf")
            elif rule['count_rule'] == 'per_ft':
                n = max(1, round(len_ft / num(rule['ft_per_fixture'], 8)))
            else:
                n = max(1, round(A / num(rule['sf_per_fixture'], 80)))
                lo_hi = [num(x) for x in rule['area_range_sf'].split('-')]
                if not (0.8 * lo_hi[0] <= A <= 1.2 * lo_hi[1]):
                    dev.append(f"area {A:.0f} sf outside learned {rule['area_range_sf']} sf; density rule extrapolated")
            if str(rm.get('shelter', '')).upper() in ('Y', 'YES') and rule.get('shelter_em_share', '') != '':
                em = min(n, math.ceil(n * num(rule['shelter_em_share'])))
            elif rule['em_override'] != '':
                em = min(n, int(num(rule['em_override'])))
            else:
                em = min(n, round(n * num(rule['em_share'])))
                k, tot = rule['rooms_with_em'].split('/')
                if em == 0 and int(k) * 2 >= int(tot):
                    em = 1
            src = f"learned rule '{rule['room_type']}' ({rule['count_rule']}, n={rule['n_rooms']}, {rule['confidence']})"
            conf = 'HIGH' if rule['confidence'] == 'HIGH' and not dev else ('LOW' if 'LOW' in rule['confidence'] else conf)
        elif lowfb:
            ftype = lowfb['fixture_type'] if lowfb['fixture_type'] in allfx else tb_type
            n, _, _, _ = textbook_count(cat, A, w_ft, ceil, allfx[ftype])
            em = 0
            src = f"textbook procedure with engineer fixture {ftype} (learned rule '{lowfb['room_type']}' n={lowfb['n_rooms']} {lowfb['confidence']} is on use_rule=procedure)"
            C(rid, 'LOW rule', '', f"{lowfb['room_type']} rule (n={lowfb['n_rooms']})", proc_txt, f'{n} {ftype} by lumen method',
              'rule not confirmed (LOW or flagged): procedure used; set use_rule=learned in rulebook.csv to use it')
            conf = 'LOW'
        else:
            ftype, n = tb_type, tb_n
            em = 0
            src = 'textbook procedure' if mode == 'textbook-only' else 'textbook procedure (no learned rule for this room type)'
            if mode != 'textbook-only':
                C(rid, 'rule gap', '', 'none', proc_txt, proc_txt, f"room type '{rtype}' not on the designed floor")
                conf = 'LOW'
        # ---- owner rules
        o = own.get(rtype.lower()) or own.get(cat['category'])
        target = ies_target(cat)
        cap = None
        if o:
            src += ' + owner'
            if o.get('fixture_type') and o['fixture_type'] != ftype:
                if o['fixture_type'] not in allfx:
                    raise SystemExit(f"owner fixture {o['fixture_type']} missing: add it to owner-fixtures.csv")
                n0 = n
                n = max(1, round(n * num(allfx[ftype]['lumens']) / max(num(allfx[o['fixture_type']]['lumens']), 1)))
                C(rid, 'fixture type', o['fixture_type'], f'{n0} {ftype}', proc_txt, f"{n} {o['fixture_type']}", 'owner standard wins; count rescaled to keep lumens')
                ftype = o['fixture_type']
            if o.get('target_fc'):
                target = num(o['target_fc'])
            cap = num(o.get('max_w_sf')) or None
        fx = allfx[ftype]
        W1, lm1 = num(fx['watts']), num(fx['lumens'])
        cu, llf, rcr = cu_llf(A, w_ft, ceil, 0 if cat['egress'] == 'Y' else 2.5)
        k = cu * llf / A

        def fc(nn):
            return nn * lm1 * k
        if o:
            n0 = n
            if o.get('target_fc'):
                while fc(n) < 0.8 * target and (cap is None or (n + 1) * W1 / A <= cap + 1e-9):
                    n += 1
                while n > 1 and fc(n - 1) >= target and fc(n) > 1.3 * target:
                    n -= 1
            if cap:
                while n > 1 and n * W1 / A > cap + 1e-9:
                    n -= 1
            if n != n0:
                C(rid, 'count', f"{target:g} fc, <= {cap or '-'} W/sf", f'{n0} {ftype}', proc_txt, f'{n} {ftype}', 'owner fc target / W/sf cap')
            if o.get('em_min') and int(num(o['em_min'])) > em:
                C(rid, 'emergency', f"min {o['em_min']} EM", f'{em} EM', '', f"{min(n, int(num(o['em_min'])))} EM", 'owner minimum')
                em = int(num(o['em_min']))
            if cap and n * W1 / A > cap + 1e-9:
                notes.append(f'{rid} {name}: {n * W1 / A:.2f} W/sf > owner cap {cap} with the smallest count (1) - needs owner variance')
            if o.get('target_fc') and fc(n) < 0.8 * target:
                notes.append(f'{rid} {name}: calc {fc(n):.1f} fc < 80% of owner {target:g} fc under the W/sf cap')
        em = min(em, n)
        # ---- emergency: the NFPA 101 procedure count is the MINIMUM; learned style may only add on top
        em_learned = em
        em_proc, em_why = procedure_em(cat, n, A, rm)
        if em_proc > em:
            if rule or lowfb:
                C(rid, 'emergency', '', f'{em} EM (learned share)', f'{em_proc} EM ({em_why})', f'{em_proc} EM', 'procedure minimum beats learned share')
            em = em_proc
        em_reason = (f'procedure min {em_proc} ({em_why})' + (f'; learned {em_learned}' if (rule or o) else '')
                     + ('; learned adds on top' if em_learned > em_proc else ''))
        # ---- NFPA 101 7.9: egress spaces >= 1 fc average in EM mode
        nfpa = ''
        if cat['egress'] == 'Y':
            eml = min(em_lm, lm1)
            need = math.ceil(1.0 / (eml * k)) if eml * k > 0 else n
            if em < need:
                C(rid, 'emergency', '', f'{em} EM', f'>= {need} EM for 1 fc avg (NFPA 101 7.9)', f'{min(n, need)} EM', 'life safety minimum beats learned share')
                dev.append(f'EM raised {em} -> {min(n, need)} for 1 fc egress')
                em = min(n, need)
                em_reason += f'; raised to {em} for 1 fc avg egress (NFPA 101 7.9)'
            nfpa = f'{em * eml * k:.1f} fc EM avg ({"OK" if em * eml * k >= 1 else "LOW"})'
        allow = lpd_allow(cat, A)
        W = n * W1
        cfc = round(fc(n), 1)
        lo = 0.8 * target
        chk = 'OK' if cfc >= lo else 'LOW'
        if rule and not o and (cfc < 0.6 * target or cfc > 1.8 * target):
            C(rid, 'illuminance', '', f'{n} {ftype} = {cfc} fc', proc_txt, f'{n} {ftype} (learned)', 'engineer style kept; differs from IES target - review')
        # ---- row direction (learned > textbook: rows parallel to the window wall)
        ori = dict(row_dir='', n_rows='', row_len_ft='', rows_vs_long='', rows_vs_window='', orient_source='n/a (non-directional fixture)', orient_conf='')
        if has_rect and directional(fx) and cat['category'] != 'stair':
            bx = tuple(num(rm[k_]) for k_ in ('x0', 'y0', 'x1', 'y1'))
            ori = orient_room(n, bx, rm.get('window_side', ''), orule, fx, ppf, cat['category'],
                              rm.get('window_sides', ''), bax)
            if ori['orient_conf'] == 'LOW' and n >= 2:
                dev.append('row direction: ' + ori['orient_source'])
                C(rid, 'row direction', '', (f"{orule['room_type']}: {orule.get('rows_vs_window') or orule.get('rows_vs_long') or 'not measured'}" if orule else 'none'),
                  'rows parallel to the window wall (daylight zones)', f"{ori['row_dir']} rows ({ori['rows_vs_window'] or ori['rows_vs_long']})",
                  'no learned row direction for this room type - textbook fallback, LOW')
        table.append(dict(room_id=rid, name=name, room_type=rtype, category=cat['category'], area_sf=A,
                          area_src=rm.get('area_src', ''), fixture_type=ftype, n_fixtures=n,
                          linear_ft=round(n * num(fx.get('length_ft')), 1) if fx.get('mounting', '').lower().startswith(('surface', 'pendant')) else 0,
                          installed_w=round(W, 1), w_per_sf=round(W / A, 3), ashrae_901_2013_allow=allow,
                          lpd=('PASS' if W / A <= allow + 1e-9 else 'OVER (trade-off)'), target_fc=target, calc_fc=cfc,
                          cu=cu, rcr=rcr, lumen_check=chk, emergency=em, em_reason=em_reason, nfpa_egress=nfpa,
                          **{k_: v_ for k_, v_ in ori.items() if not k_.startswith('_')}, rule_source=src,
                          deviations='; '.join(dev), confidence=conf, status=PRE))
        # ---- placement (page points)
        if has_rect:
            x0, y0, x1, y1 = (num(rm[k_]) for k_ in ('x0', 'y0', 'x1', 'y1'))
            x0, x1 = min(x0, x1), max(x0, x1)
            y0, y1 = min(y0, y1), max(y0, y1)
            if ori.get('_pts'):
                pts, rot = ori['_pts'], ori['_rot']
            else:
                pts, rot = layout(n, x0, y0, x1, y1, cat['category'])
            em_idx = spread(n, em)
            for i, (x, y) in enumerate(pts):
                fixtures.append(dict(fixture_id=f'{rid}-{i + 1}', room_id=rid, type_tag=ftype, x_pt=round(x, 1), y_pt=round(y, 1),
                                     rotation_deg=rot, emergency='Y' if i in em_idx else 'N', watts=W1, lumens=lm1, status=PRE))
        else:
            notes.append(f'{rid}: no room rectangle given - counted but not placed on the preview/DXF')
    # ---- exit signs
    ex = []
    xs = rd(exits) if exits and os.path.exists(exits) else []
    xa = next((t for t in ('XA', 'X1', 'EX', 'X') if t in allfx), 'XA')
    for e in xs:
        t = e.get('type') or xa
        ex.append(dict(sign_id=e['sign_id'], type=t, x_pt=num(e['x_pt']), y_pt=num(e['y_pt']), room_id=e.get('room_id', ''),
                       faces=2 if t in ('XB',) or e.get('faces') == '2' else 1, watts=num(allfx.get(t, {}).get('watts'), 3),
                       reason=e.get('reason', ''), status=PRE))
    # NFPA 101 7.10: a sign at every stair door (upper floors: exits are the stair doors). Add any the egress read missed.
    if xs:
        for rm in rooms:
            if category(rm['room_type'], rm.get('name', ''))['category'] != 'stair' or not rm.get('x0'):
                continue
            x0, x1 = sorted((num(rm['x0']), num(rm['x1'])))
            y0, y1 = sorted((num(rm['y0']), num(rm['y1'])))
            near = [e for e in ex if x0 - 40 <= e['x_pt'] <= x1 + 40 and y0 - 40 <= e['y_pt'] <= y1 + 40]
            if not near:
                ex.append(dict(sign_id=f"X-{rm['room_id']}", type=xa, x_pt=(x0 + x1) / 2, y_pt=y0 + 6, room_id=rm['room_id'], faces=1,
                               watts=num(allfx.get(xa, {}).get('watts'), 3),
                               reason='ADDED: stair door had no exit sign in exits.csv (NFPA 101 7.10) - check door location', status=PRE))
                notes.append(f"{rm['room_id']}: exit sign added at stair (none within 40 pt in exits.csv) - place at the stair door")
    if not xs:
        for rm in rooms:
            if category(rm['room_type'], rm.get('name', ''))['category'] == 'stair' and rm.get('x0'):
                ex.append(dict(sign_id=f"X-{rm['room_id']}", type=xa, x_pt=(num(rm['x0']) + num(rm['x1'])) / 2, y_pt=num(rm['y0']) + 6,
                               room_id=rm['room_id'], faces=1, watts=num(allfx.get(xa, {}).get('watts'), 3),
                               reason='ESTIMATED: one sign at each stair - place from the life-safety plan (NFPA 101 7.10)', status=PRE))
        notes.append('No exits.csv: exit signs estimated at stairs only. Add exits.csv from the life-safety/egress plan.')
    return table, fixtures, ex, conflicts, notes, allfx


def directional(fx):
    return num(fx.get('length_ft')) >= 1.5 * max(num(fx.get('width_ft'), 1), 0.1)


def _rel(rule, key):
    v = (rule or {}).get(key, '') or ''
    return v.split(' ')[0]


def _agree(rule, key):
    m = re.search(r'\((\d+)/(\d+)\)', (rule or {}).get(key, '') or '')
    return int(m[1]) if m else 0


def orient_room(n, box, window_side, rule, fx, ppf, catname, window_sides='', bax=''):
    """Pick the row direction, row count and row length for one room, and place the fixtures in rows.
    Learned rule (rows_vs_window when the room has a window side, else rows_vs_long) > textbook fallback."""
    x0, x1 = sorted((box[0], box[2]))
    y0, y1 = sorted((box[1], box[3]))
    d, basis, conf, src = None, '', '', ''
    cr = (rule or {}).get('corner_rows', '') or ''
    if is_corner(window_sides) and cr:
        rel = 'main facade' if 'main facade' in cr else 'end facade' if 'end facade' in cr else ''
        d = corner_dir(rel, bax)
        if d:
            m_ = re.search(r'\((\d+)/(\d+)', cr)
            conf = 'HIGH' if m_ and int(m_[1]) >= 2 and int(m_[1]) == int(m_[2]) else 'MED'
            src = f"learned corner rooms ('{rule['room_type']}'): rows {cr} (windows {window_sides})"
    if not d and rule and (rule.get('orient_conf') or 'none') != 'none':
        # use the relation backed by more agreeing designed rooms; a tie goes to the window relation
        kl, kw = _agree(rule, 'rows_vs_long'), _agree(rule, 'rows_vs_window')
        first = [('', _rel(rule, 'rows_vs_window')), (_rel(rule, 'rows_vs_long'), '')]
        if kl > kw:
            first.reverse()
        for vl_, vw_ in first:
            d, basis = page_dir(vl_, vw_, (x0, y0, x1, y1), window_side)
            if d:
                break
        if d:
            conf = rule['orient_conf']
            rel = _rel(rule, 'rows_vs_window') if basis == 'window' else _rel(rule, 'rows_vs_long')
            src = (f"learned '{rule['room_type']}': rows {rel} {'the window wall' if rel == 'toward' else 'to the window wall'}" if basis == 'window'
                   else f"learned '{rule['room_type']}': rows {rel} to the long axis") + f" ({rule['orient_conf']}, n={rule['orient_n']})"
    if not d:
        conf = 'LOW'
        wa = window_axis(window_side)
        la = long_axis(x0, y0, x1, y1)
        if wa:
            d, src = wa, 'textbook: rows parallel to the window wall (no learned row direction)'
        else:
            d = la if la != 'square' else ('H' if (x1 - x0) >= (y1 - y0) else 'V')
            src = 'textbook: rows parallel to the long axis (no learned row direction, no window side given)'
    along = ((x1 - x0) if d == 'H' else (y1 - y0)) / ppf
    across = ((y1 - y0) if d == 'H' else (x1 - x0)) / ppf
    sp = num((rule or {}).get('row_spacing_ft'))
    if catname == 'corridor' and d == ('H' if (x1 - x0) >= (y1 - y0) else 'V'):
        k = 1  # along a corridor: one line
    else:
        k = max(1, round(across / (sp or 9.0)))
    flen = num(fx.get('length_ft'), 4)
    lin = fx.get('mounting', '').lower().startswith(('pendant', 'surface')) and num(fx.get('width_ft'), 1) <= 1
    cover = num((rule or {}).get('row_cover'))
    if lin:  # joined segments: a row may not be longer than the room allows -> more rows
        fit = max(1, int(along * 0.95 // flen))
        k = max(k, math.ceil(n / fit))
    k = min(k, n)
    per = [n // k + (1 if i < n % k else 0) for i in range(k)]
    pts = []
    for j, m in enumerate(per):
        c = (j + 0.5) / k
        if lin:  # continuous row of joined segments, centred
            span = min(m * flen, along * 0.95)
            starts = [(along - span) / 2 + span * (i + 0.5) / m for i in range(m)]
        else:
            span = along * (cover if 0 < cover <= 1 else 1.0)
            span = max(span, min(along * 0.95, m * flen * 1.25))  # never overlap fixtures
            starts = [(along - span) / 2 + span * (i + 0.5) / m for i in range(m)]
        for a in starts:
            if d == 'H':
                pts.append((x0 + a * ppf, y0 + c * (y1 - y0)))
            else:
                pts.append((x0 + c * (x1 - x0), y0 + a * ppf))
    _, vl, vw = relations(d, (x0, y0, x1, y1), window_side)
    rowlen = min(max(per) * flen, along * 0.95) if lin else span
    return dict(row_dir=d, n_rows=k, row_len_ft=round(rowlen, 1), rows_vs_long=vl, rows_vs_window=vw,
                orient_source=src, orient_conf=conf, _pts=pts, _rot=0 if d == 'H' else 90)


def spread(n, k):
    if k <= 0:
        return set()
    if k >= n:
        return set(range(n))
    return {round(i * (n - 1) / max(k - 1, 1)) if k > 1 else n // 2 for i in range(k)}


def layout(n, x0, y0, x1, y1, cat):
    w, h = x1 - x0, y1 - y0
    horiz = w >= h
    if cat in ('corridor', 'stair') or max(w, h) / max(min(w, h), 1) >= 3:
        if horiz:
            return [(x0 + w * (i + .5) / n, (y0 + y1) / 2) for i in range(n)], 0
        return [((x0 + x1) / 2, y0 + h * (i + .5) / n) for i in range(n)], 90
    nx = max(1, min(n, round(math.sqrt(n * w / max(h, 1)))))
    ny = math.ceil(n / nx)
    pts = [(x0 + w * (i + .5) / nx, y0 + h * (j + .5) / ny) for j in range(ny) for i in range(nx)]
    return pts[:n], 0


def procedure_em(cat, n, area, rm):
    """Textbook NFPA 101 egress procedure (design-process step 8): minimum EM fixtures for this room and why."""
    c = cat['category']
    flag = lambda k: str(rm.get(k, '')).strip().upper() in ('Y', 'YES', '1', 'TRUE')
    if c == 'stair':
        return n, 'stair: all fixtures on EM'
    if cat['egress'] == 'Y':
        return math.ceil(n / 2), f'{c} on egress path: alternate normal/EM (half)'
    if flag('shelter'):
        return math.ceil(n / 2), 'storm-shelter area: half on EM (inverter/generator)'
    if flag('egress'):
        return math.ceil(n / 2), 'room on the egress path: half on EM'
    if area >= 1000:
        return max(textbook_em(cat, n, area), math.ceil(n / 4)), 'large room >= 1000 sf: 25% on EM'
    k = min(n, textbook_em(cat, n, area))
    return k, (f"{c}: textbook rule '{cat['em_rule_textbook']}'" if k else f'{c}: no EM required by procedure')

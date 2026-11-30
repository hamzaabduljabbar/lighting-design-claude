"""CORRECTION step: the rulebook learns from the user's fixes.

Two ways in, one way out:
  --say "<plain text>" + --set room_type.field=value ...   Claude turns the sentence into rulebook edits.
  --dxf <edited.dxf>                                        compare the user's edited DXF with the tool's own DXF.
Both write a PENDING correction (diff shown, nothing changed). `--apply --by <name>` then edits rulebook.csv,
logs every edit in corrections.csv (date, source, rule, field, old, new, reason), re-approves the rulebook as a
correction by that person and redesigns from the saved design arguments, reporting which rooms changed.
The rulebook is per-firm and local: corrections never leave this folder."""
import collections, datetime, json, math, os, shutil, statistics as st, subprocess, sys
from common import rd, wr, num
from orient import corner_relation, is_corner, building_axis, relations

LOG_FIELDS = ['date', 'source', 'room_type', 'field', 'old', 'new', 'reason', 'rooms', 'by']
EDITABLE = {'fixture_type', 'count_rule', 'fixed_count', 'sf_per_fixture', 'ft_per_fixture', 'em_share', 'em_override',
            'shelter_em_share', 'use_rule', 'rows_vs_long', 'rows_vs_window', 'row_len_ft', 'row_cover', 'row_spacing_ft',
            'orient_conf', 'corner_rows', 'engineer_note'}


def _pending(rb_path):
    return os.path.join(os.path.dirname(os.path.abspath(rb_path)), 'correction.pending.json')


def _rule_for(rb, rtype):
    from common import category
    if rtype in rb:
        return rb[rtype], False
    cat = category(rtype)['category']
    same = [r for r in rb.values() if r['category'] == cat]
    return (max(same, key=lambda r: int(num(r['n_rooms']))) if same else None), True


# ---------------------------------------------------------------- (a) plain-language correction
def from_text(rb_path, say, sets):
    rb = {r['room_type']: r for r in rd(rb_path)}
    edits = []
    for s in sets:
        k, v = s.split('=', 1)
        rtype, field = k.rsplit('.', 1)
        rtype, field = rtype.strip(), field.strip()
        if field not in EDITABLE:
            raise SystemExit(f'{field} is not an editable rulebook field: {sorted(EDITABLE)}')
        if rtype not in rb:
            raise SystemExit(f"no rule '{rtype}' in the rulebook (types: {sorted(rb)})")
        edits.append(dict(room_type=rtype, field=field, old=rb[rtype].get(field, ''), new=v.strip(), reason=say, rooms=''))
    return dict(source='message', say=say, edits=edits, changes=[])


# ---------------------------------------------------------------- (b) edited DXF
def _fixtures(path, H, ppf):
    import ezdxf
    out = []
    for e in ezdxf.readfile(path).modelspace().query('INSERT'):
        name = e.dxf.name
        if not name.startswith('LITE-'):
            continue
        a = {x.dxf.tag: x.dxf.text for x in e.attribs}
        x, y = e.dxf.insert[0], e.dxf.insert[1]
        out.append(dict(id=a.get('ID', ''), type=name[5:], type_attr=a.get('TYPE', ''), room=a.get('ROOM', ''),
                        em=a.get('EMERGENCY', 'N'), x_ft=x, y_ft=y, x_pt=x * ppf, y_pt=H - y * ppf,
                        rot=round(e.dxf.rotation or 0) % 180))
    return out


def _room_at(rooms, x, y):
    for r in rooms:
        x0, x1 = sorted((num(r['x0']), num(r['x1'])))
        y0, y1 = sorted((num(r['y0']), num(r['y1'])))
        if x0 <= x <= x1 and y0 <= y <= y1:
            return r['room_id']
    return ''


def _dir(fx, directional):
    c = collections.Counter('V' if f['rot'] == 90 else 'H' for f in fx if f['type'] in directional)
    return c.most_common(1)[0][0] if c else ''


def from_dxf(rb_path, out_dir, edited):
    args = json.load(open(os.path.join(out_dir, 'design-args.json')))
    H, ppf = args['page_height_pt'], args['pt_per_ft']
    rooms = rd(os.path.join(args['cwd'], args['rooms']))
    sched = {r['type']: r for r in rd(os.path.join(args['cwd'], args['schedule']))} if args.get('schedule') else {}
    directional = {t for t, r in sched.items() if num(r.get('length_ft')) >= 1.5 * max(num(r.get('width_ft'), 1), 0.1)}
    rb = {r['room_type']: r for r in rd(rb_path)}
    a = _fixtures(os.path.join(out_dir, 'lighting-prelim.dxf'), H, ppf)
    b = _fixtures(edited, H, ppf)
    A = {f['id']: f for f in a}
    seen, added, kept = set(), [], []
    for f in b:
        if f['id'] in A and f['id'] not in seen:
            seen.add(f['id'])
            kept.append((A[f['id']], f))
        else:
            added.append(f)
    removed = [f for f in a if f['id'] not in seen]
    for f in added:  # a new block: room from its position
        f['room'] = _room_at(rooms, f['x_pt'], f['y_pt']) or f['room']
    per = collections.defaultdict(lambda: dict(added=0, removed=0, moved=0, rotated=0, retyped=0, em=0, old=[], new=[]))
    for o, n in kept:
        rid = _room_at(rooms, n['x_pt'], n['y_pt']) or o['room']
        n['room'] = rid
        P = per[o['room']]
        P['old'].append(o)
        per[rid]['new'].append(n)
        if math.hypot(o['x_ft'] - n['x_ft'], o['y_ft'] - n['y_ft']) > 1.0:
            P['moved'] += 1
        if abs(o['rot'] - n['rot']) % 180 == 90:
            P['rotated'] += 1
        if n['type'] != o['type'] or (n['type_attr'] and n['type_attr'] != o['type_attr']):
            P['retyped'] += 1
            if n['type_attr'] != o['type_attr'] and n['type'] == o['type']:
                n['type'] = n['type_attr']
        if n['em'] != o['em']:
            P['em'] += 1
    for f in removed:
        per[f['room']]['removed'] += 1
        per[f['room']]['old'].append(f)
    for f in added:
        per[f['room']]['added'] += 1
        per[f['room']]['new'].append(f)
    rinfo = {r['room_id']: r for r in rooms}
    bax = building_axis([(min(num(r['x0']), num(r['x1'])), min(num(r['y0']), num(r['y1'])), max(num(r['x0']), num(r['x1'])),
                          max(num(r['y0']), num(r['y1']))) for r in rooms if r.get('x0')])
    changes, byt = [], collections.defaultdict(list)
    for rid, P in sorted(per.items()):
        if not any(P[k] for k in ('added', 'removed', 'moved', 'rotated', 'retyped', 'em')) or rid not in rinfo:
            continue
        rm = rinfo[rid]
        od, nd = _dir(P['old'], directional), _dir(P['new'], directional)
        c = dict(room_id=rid, room_type=rm['room_type'], n_old=len(P['old']), n_new=len(P['new']),
                 em_old=sum(f['em'] == 'Y' for f in P['old']), em_new=sum(f['em'] == 'Y' for f in P['new']),
                 type_old=collections.Counter(f['type'] for f in P['old']).most_common(1)[0][0] if P['old'] else '',
                 type_new=collections.Counter(f['type'] for f in P['new']).most_common(1)[0][0] if P['new'] else '',
                 dir_old=od, dir_new=nd, **{k: P[k] for k in ('added', 'removed', 'moved', 'rotated', 'retyped', 'em')})
        changes.append(c)
        byt[rm['room_type']].append((c, rm))
    edits = []
    for rtype, L in byt.items():
        rule, copied = _rule_for(rb, rtype)
        if rule is None:
            continue
        rooms_txt = ' '.join(c['room_id'] for c, _ in L)
        E = lambda f, new, why: edits.append(dict(room_type=rtype, field=f, old='' if copied else rule.get(f, ''), new=str(new),
                                                  reason=why, rooms=rooms_txt, copy_from=rule['room_type'] if copied else ''))
        # orientation
        rot = [(c, rm) for c, rm in L if c['dir_new'] and c['dir_new'] != c['dir_old'] and c['rotated'] >= max(1, c['n_new'] // 2)]
        if rot:
            c, rm = rot[0]
            box = tuple(num(rm[k]) for k in ('x0', 'y0', 'x1', 'y1'))
            if is_corner(rm.get('window_sides', '')):
                rel = corner_relation(c['dir_new'], rm['window_sides'], bax)
                E('corner_rows', f'toward {rel} (user correction {len(rot)}/{len(rot)})',
                  f"rows rotated to {c['dir_new']} in corner room(s) {' '.join(x['room_id'] for x, _ in rot)} (windows {rm['window_sides']})")
            if True:  # the plain relations too, so rooms of this type with one window wall follow the fix
                _, vl, vw = relations(c['dir_new'], (min(box[0], box[2]), min(box[1], box[3]), max(box[0], box[2]), max(box[1], box[3])),
                                      rm.get('window_side', ''))
                if vw:
                    E('rows_vs_window', f'{vw} (user)', f"rows rotated to {c['dir_new']} = {vw} the window wall ({rm['window_side']})")
                if vl in ('parallel', 'perpendicular'):
                    E('rows_vs_long', f'{vl} (user)', f"rows rotated to {c['dir_new']} = {vl} to the long axis")
            E('orient_conf', 'USER', 'row direction set by user correction')
        # count
        cnt = [(c, rm) for c, rm in L if c['n_new'] != c['n_old'] and (c['added'] or c['removed'])]
        if cnt:
            if rule['count_rule'] == 'fixed':
                E('fixed_count', round(st.median(c['n_new'] for c, _ in cnt)), 'fixtures added/removed')
            elif rule['count_rule'] == 'per_ft':
                E('ft_per_fixture', round(st.median(max(abs(num(rm['x1']) - num(rm['x0'])), abs(num(rm['y1']) - num(rm['y0']))) / ppf / max(c['n_new'], 1)
                                                    for c, rm in cnt), 1), 'fixtures added/removed')
            else:
                E('sf_per_fixture', round(st.median(num(rm['area_sf']) / max(c['n_new'], 1) for c, rm in cnt), 1),
                  f"count {', '.join(f'{c['n_old']}->{c['n_new']}' for c, _ in cnt)}")
            if rule.get('use_rule') == 'procedure':
                E('use_rule', 'learned', 'user set the count: use the rule, not the procedure')
        # type
        ty = [c for c, _ in L if c['retyped'] and c['type_new'] != c['type_old']]
        if ty:
            E('fixture_type', ty[0]['type_new'], f"fixtures changed {ty[0]['type_old']} -> {ty[0]['type_new']}")
        # emergency
        em = [c for c, _ in L if c['em_new'] != c['em_old']]
        if em:
            E('em_override', round(st.median(c['em_new'] for c in em)), f"EM {', '.join(f'{c['em_old']}->{c['em_new']}' for c in em)}")
    return dict(source=f'dxf {os.path.basename(edited)}', say='', edits=edits, changes=changes)


# ---------------------------------------------------------------- shared: show, apply, log, redesign
def show(p):
    lines = [f"PENDING correction from {p['source']}" + (f": \"{p['say']}\"" if p['say'] else '')]
    if p['changes']:
        lines.append('Changes found per room:')
        for c in p['changes']:
            lines.append(f"  {c['room_id']} ({c['room_type']}): {c['n_old']}->{c['n_new']} fixtures, +{c['added']} -{c['removed']}, "
                         f"moved {c['moved']}, rotated {c['rotated']}, retyped {c['retyped']}, EM {c['em_old']}->{c['em_new']}, "
                         f"rows {c['dir_old'] or '-'}->{c['dir_new'] or '-'}")
    lines.append('Proposed rulebook edits (room type | field | old -> new | why):')
    for e in p['edits']:
        lines.append(f"  {e['room_type']} | {e['field']} | {e['old'] or '(blank)'} -> {e['new']} | {e['reason']}"
                     + (f" [new rule copied from '{e['copy_from']}']" if e.get('copy_from') else ''))
    if not p['edits']:
        lines.append('  (none)')
    return '\n'.join(lines)


def propose(rb_path, p):
    json.dump(p, open(_pending(rb_path), 'w'), indent=1)
    return show(p) + f"\nNothing changed yet. Approve with: run.py correct --rulebook {rb_path} --apply --by \"<name>\" [--out <design out>]"


def apply(rb_path, by, out_dir=None):
    from learn import approve, RB_FIELDS
    pp = _pending(rb_path)
    if not os.path.exists(pp):
        raise SystemExit('no pending correction: run correct --say/--dxf first')
    p = json.load(open(pp))
    rows = rd(rb_path)
    fields = list(rows[0].keys())
    idx = {r['room_type']: r for r in rows}
    for e in p['edits']:
        if e['room_type'] not in idx:
            src = dict(idx[e['copy_from']])
            src.update(room_type=e['room_type'], n_rooms='0', rooms='', engineer_note=f"copied from {e['copy_from']} by correction")
            rows.append(src)
            idx[e['room_type']] = src
        idx[e['room_type']][e['field']] = e['new']
        note = idx[e['room_type']].get('engineer_note', '')
        tag = f"corrected {e['field']} ({datetime.date.today()})"
        if tag not in note:
            idx[e['room_type']]['engineer_note'] = (note + '; ' if note else '') + tag
    wr(rb_path, rows, [f for f in RB_FIELDS if f in fields] + [f for f in fields if f not in RB_FIELDS])
    log = os.path.join(os.path.dirname(os.path.abspath(rb_path)), 'corrections.csv')
    old = rd(log) if os.path.exists(log) else []
    today = datetime.date.today().isoformat()
    for e in p['edits']:
        old.append(dict(date=today, source=p['source'], room_type=e['room_type'], field=e['field'], old=e['old'], new=e['new'],
                        reason=e['reason'] if e['reason'] == p['say'] else (p['say'] + ' | ' if p['say'] else '') + e['reason'], rooms=e.get('rooms', ''), by=by))
    wr(log, old, LOG_FIELDS)
    approve(os.path.dirname(os.path.abspath(rb_path)), f'{by} (correction {today}, see corrections.csv)')
    os.replace(pp, pp.replace('.pending.', f'.applied-{datetime.datetime.now():%H%M%S}.'))
    msg = [f'applied {len(p["edits"])} edits -> {rb_path}; logged in {log}; rulebook re-approved']
    if out_dir:
        msg += redesign(out_dir, {e['room_type'] for e in p['edits']})
    return '\n'.join(msg)


def _room_state(out_dir):
    fx = rd(os.path.join(out_dir, 'fixtures.csv'))
    s = collections.defaultdict(list)
    for f in fx:
        s[f['room_id']].append((f['type_tag'], f['x_pt'], f['y_pt'], f['rotation_deg'], f['emergency']))
    return {k: sorted(v) for k, v in s.items()}


def redesign(out_dir, types):
    args = json.load(open(os.path.join(out_dir, 'design-args.json')))
    before = _room_state(out_dir)
    keep = os.path.join(out_dir, f'before-correction-{datetime.datetime.now():%Y%m%d-%H%M%S}')
    os.makedirs(keep)
    for f in ('fixtures.csv', 'room-table.xlsx', 'lighting-prelim.dxf', 'totals.json'):
        if os.path.exists(os.path.join(out_dir, f)):
            shutil.copy(os.path.join(out_dir, f), keep)
    run = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'run.py')
    r = subprocess.run([sys.executable, run] + args['argv'], cwd=args['cwd'], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('redesign failed:\n' + r.stderr[-2000:])
    after = _room_state(out_dir)
    rooms = {x['room_id']: x['room_type'] for x in rd(os.path.join(args['cwd'], args['rooms']))}
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    affected = sorted(k for k, t in rooms.items() if t in types)
    other = [k for k in changed if k not in affected]
    return [f'redesigned (previous outputs kept in {keep}). Rooms of the corrected types: {" ".join(affected) or "-"}',
            f'rooms whose fixtures changed: {" ".join(changed) or "none"}',
            ('every other room is unchanged (same fixtures, positions, rotation)' if not other else
             f'NOTE: rooms outside the corrected types also changed (they borrow a corrected rule): {" ".join(other)}')]

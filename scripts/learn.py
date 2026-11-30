"""Learn the engineer's per-room-type rulebook from observations of ONE designed floor.
Input: observations.csv (one row per room on the designed floor, filled by Claude from the sheet + detect counts)
       schedule.csv (fixture schedule of that set).
Output: rulebook.csv (DRAFT, editable by the engineer) + rulebook.md. The approval gate is `run.py approve`."""
import collections, hashlib, json, os, re, statistics as st
from common import rd, wr, num, parse_mix, mix_str, category, PRE
from orient import relations, merge, corner_relation, building_axis

RB_FIELDS = ['room_type', 'category', 'n_rooms', 'fixture_type', 'count_rule', 'fixed_count', 'sf_per_fixture',
             'ft_per_fixture', 'w_per_sf_median', 'w_per_sf_range', 'area_range_sf', 'em_share', 'rooms_with_em',
             'em_override', 'shelter_em_share', 'exit_signs_seen', 'confidence', 'use_rule', 'rows_vs_long', 'rows_vs_window', 'row_len_ft', 'row_cover',
             'row_spacing_ft', 'orient_n', 'orient_conf', 'corner_rows', 'consistent', 'risk', 'rooms', 'engineer_note']


def directional(fx):
    """A fixture whose direction matters: linear, strip, 2x4 (long side >= 1.5x short side)."""
    return num(fx.get('length_ft')) >= 1.5 * max(num(fx.get('width_ft'), 1), 0.1)


def room_orient(o):
    """Per designed room: rows_vs_long / rows_vs_window from the observation (or from row_dir + room box),
    plus the row cover (row length / room length along the rows) and the row spacing (room depth across rows / rows)."""
    box = tuple(num(o[k]) for k in ('x0', 'y0', 'x1', 'y1')) if all(o.get(k) for k in ('x0', 'y0', 'x1', 'y1')) else None
    vl, vw = o.get('rows_vs_long', ''), o.get('rows_vs_window', '')
    if o.get('row_dir') in ('H', 'V') and box:
        _, cl, cw = relations(o['row_dir'], box, o.get('window_side', ''))
        vl, vw = vl or cl, vw or cw
    along = across = 0
    if box and o.get('row_dir') in ('H', 'V'):
        w, h = abs(box[2] - box[0]), abs(box[3] - box[1])
        ppf = num(o.get('pt_per_ft'), 9) or 9
        along, across = (w / ppf, h / ppf) if o['row_dir'] == 'H' else (h / ppf, w / ppf)
    elif num(o.get('room_along_ft')) and num(o.get('room_across_ft')):
        along, across = num(o['room_along_ft']), num(o['room_across_ft'])
    rl, nr = num(o.get('row_len_ft')), int(num(o.get('n_rows')))
    return dict(vl=vl, vw=vw, rl=rl, cover=(rl / along if rl and along else 0), spacing=(across / nr if nr and across else 0))


def majority(vals):
    vals = [v for v in vals if v in ('parallel', 'perpendicular', 'toward')]
    if not vals:
        return '', 0, 0
    v, k = collections.Counter(vals).most_common(1)[0]
    return v, k, len(vals)


def learn(obs_path, sched_path, out, orient_paths=(), allow_assumed=False):
    obs, sch = rd(obs_path), {r['type']: r for r in rd(sched_path)}
    for op in orient_paths or ():
        merge(obs, rd(op))
    missing = sorted({t for o in obs for t in parse_mix(o['fixtures']) if t not in sch})
    if missing:
        raise SystemExit(f'fixture types not in schedule.csv: {missing}. Add them (lumens, watts) first.')
    used = {t for o in obs for t in parse_mix(o['fixtures'])}
    # lumens or watts ASSUMED (a size/length assumption is fine: it is not printed on most schedules)
    lm_w_assumed = lambda s: 'ASSUMED' in re.sub(r'\b(LENGTH|SIZE|WIDTH|DIMENSIONS?)\s+ASSUMED', '', s.upper())
    assumed = sorted(t for t in used if lm_w_assumed(sch[t].get('source', '')))
    if assumed and not allow_assumed:
        raise SystemExit(f'lumens/watts ASSUMED for {assumed}. Read them from the fixture schedule sheet: '
                         '`run.py schedule --words work/p<sched>-words.csv --merge work/schedule.csv` (OCR words included), '
                         'or read the crop. Only if the sheet truly does not print them, rerun learn with --allow-assumed.')
    # building long axis per floor (extent of the observed room boxes) for the corner-room relation
    fb = collections.defaultdict(list)
    for o in obs:
        if all(o.get(k) for k in ('x0', 'y0', 'x1', 'y1')):
            b = [num(o[k]) for k in ('x0', 'y0', 'x1', 'y1')]
            fb[o.get('floor', '')].append((min(b[0], b[2]), min(b[1], b[3]), max(b[0], b[2]), max(b[1], b[3])))
    bax = {f: building_axis(v) for f, v in fb.items()}
    for o in obs:
        o['_corner'] = corner_relation(o.get('row_dir', ''), o.get('window_sides', ''), bax.get(o.get('floor', ''), ''))
    allc = [o['_corner'] for o in obs if o['_corner']]
    pooled = collections.Counter(allc).most_common(1)[0] if allc else None
    g = collections.defaultdict(list)
    for o in obs:
        mix = parse_mix(o['fixtures'])
        a = num(o['area_sf'])
        if a <= 0 or not mix:
            continue
        n = sum(mix.values())
        w = sum(num(sch[t]['watts']) * q for t, q in mix.items())
        g[o['room_type']].append(dict(o, mix=mix, n=n, a=a, w=w, L=num(o.get('length_ft')),
                                      em=int(num(o.get('emergency'))), ex=int(num(o.get('exit_signs')))))
    rb = []
    for t, L in sorted(g.items()):
        cat = category(t, L[0].get('name', ''))
        tot = collections.Counter()
        for r in L:
            tot.update(r['mix'])
        ftype = tot.most_common(1)[0][0]
        counts = [r['n'] for r in L]
        amed = st.median(r['a'] for r in L)
        lens = [r for r in L if r['L'] > 0]
        if cat['egress'] == 'Y' and cat['category'] == 'corridor' and lens:
            rule = 'per_ft'
        elif amed < 150:  # small rooms: engineers place a fixed count, not a density
            rule = 'fixed'
        else:
            rule = 'per_sf'
        sh = lambda r: str(r.get('shelter', '')).upper() in ('Y', 'YES') or 'shelter' in r.get('notes', '').lower()
        Ln = [r for r in L if not sh(r)] or L  # shelter/inverter rooms do not set the normal EM style
        Ls = [r for r in L if sh(r)]
        ntot = sum(r['n'] for r in Ln)
        emtot = sum(r['em'] for r in Ln)
        sh_share = round(sum(r['em'] for r in Ls) / sum(r['n'] for r in Ls), 2) if Ls else ''
        nconf = 'HIGH' if len(L) >= 4 else ('MED' if len(L) >= 2 else 'LOW (n=1)')
        # few rooms but the SAME answer every time (W/sf within 35%) = a consistent rule: keep it.
        wsf = [r['w'] / r['a'] for r in L]
        floors = sorted({r.get('floor', '') for r in L if r.get('floor', '')})
        consistent = len(L) >= 2 and max(wsf) <= 1.35 * min(wsf)
        cons_txt = (f"consistent: {len(L)} rooms" + (f" on floors {','.join(floors)}" if len(floors) > 1 else '') +
                    f", W/sf {min(wsf):.2f}-{max(wsf):.2f}") if consistent else ''
        risk = []
        if len(L) == 1:
            risk.append('learned from 1 room: falls back to the procedure unless you set use_rule=learned')
        elif len(L) == 2:
            risk.append('only 2 rooms' + (f' ({cons_txt} - KEEP unless you know it is wrong)' if consistent else
                                          ' and they disagree - procedure used'))
        if rule == 'fixed' and len(L) <= 3:
            risk.append(f'fixed count from {len(L)} rooms')
        ar = [r['a'] for r in L]
        if len(L) > 1 and max(ar) > 2.5 * min(ar):
            risk.append(f'area spread {min(ar):.0f}-{max(ar):.0f} sf (mixed room sizes)')
        if any(k in ' '.join(r.get('notes', '') for r in L).lower() for k in ('partial', 'edge', 'clutter', 'unsure')):
            risk.append('a count was partial/unsure')
        if cat['egress'] == 'Y' or cat['category'] in ('classroom', 'toilet', 'stair'):
            if emtot == 0 or (ntot and emtot / ntot < 0.15):
                risk.append(f'EM share {emtot}/{ntot} looks low for a {cat["category"]} - procedure minimum will apply')
        # ---- row direction (only meaningful for directional fixtures)
        ors = [room_orient(r) for r in L]
        vl, kl, nl = majority(x['vl'] for x in ors)
        vw, kw, nw = majority(x['vw'] for x in ors)
        n_or = max(nl, nw)
        med = lambda xs: round(st.median(xs), 2) if xs else ''
        share = max(kl / nl if nl else 0, kw / nw if nw else 0)
        cr = [r['_corner'] for r in L if r['_corner']]
        if cr:
            cv, ck = collections.Counter(cr).most_common(1)[0]
            corner = f'toward {cv} ({ck}/{len(cr)})'
        elif pooled:
            corner = f'toward {pooled[0]} ({pooled[1]}/{len(allc)} all types)'
        else:
            corner = ''
        oconf = ('none' if n_or == 0 else 'HIGH' if n_or >= 3 and share >= 0.75 else
                 'MED' if n_or >= 2 and share >= 0.66 else 'LOW')
        if directional(sch.get(ftype, {})) and cat['category'] not in ('stair',):
            if n_or == 0:
                risk.append('row direction not measured: design falls back to rows parallel to the window wall (LOW)')
            elif share < 0.66:
                risk.append(f'row direction mixed ({vl or vw} in only {max(kl, kw)}/{max(nl, nw)} rooms)')
        rb.append(dict(room_type=t, category=cat['category'], n_rooms=len(L), fixture_type=ftype, count_rule=rule,
                       fixed_count=round(st.median(counts)) if rule == 'fixed' else '',
                       sf_per_fixture=round(st.median(r['a'] / r['n'] for r in L), 1),
                       ft_per_fixture=round(st.median(r['L'] / r['n'] for r in lens), 1) if lens else '',
                       w_per_sf_median=round(st.median(r['w'] / r['a'] for r in L), 2),
                       w_per_sf_range=f"{min(r['w'] / r['a'] for r in L):.2f}-{max(r['w'] / r['a'] for r in L):.2f}",
                       area_range_sf=f"{min(r['a'] for r in L):.0f}-{max(r['a'] for r in L):.0f}",
                       em_share=round(emtot / ntot, 2) if ntot else 0,
                       rooms_with_em=f"{sum(1 for r in Ln if r['em'])}/{len(Ln)}", em_override='', shelter_em_share=sh_share,
                       exit_signs_seen=sum(r['ex'] for r in L), confidence=nconf,
                       use_rule='learned' if (len(L) >= 4 or consistent) else 'procedure',
                       rows_vs_long=f'{vl} ({kl}/{nl})' if vl else '', rows_vs_window=f'{vw} ({kw}/{nw})' if vw else '',
                       row_len_ft=med([x['rl'] for x in ors if x['rl']]), row_cover=med([x['cover'] for x in ors if x['cover']]),
                       row_spacing_ft=med([x['spacing'] for x in ors if x['spacing']]), orient_n=n_or, orient_conf=oconf,
                       corner_rows=corner, consistent=cons_txt,
                       risk='; '.join(risk),
                       rooms=' '.join(r['room_id'] for r in L), engineer_note=''))
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, 'rulebook.csv')
    wr(p, rb, RB_FIELDS)
    with open(os.path.join(out, 'rulebook.md'), 'w', encoding='utf-8') as f:
        f.write(f'# Learned lighting rulebook (DRAFT - needs engineer approval)\n\n{PRE}\n\n')
        f.write(f'Learned from {len(obs)} rooms in `{os.path.basename(obs_path)}`. Fixture data from `{os.path.basename(sched_path)}`.\n\n')
        f.write('| Room type | Rooms | Fixture | Rule | Value | W/sf (range) | EM share | Exits | Conf |\n|---|---|---|---|---|---|---|---|---|\n')
        for r in rb:
            val = {'fixed': f"{r['fixed_count']} per room", 'per_sf': f"1 per {r['sf_per_fixture']} sf",
                   'per_ft': f"1 per {r['ft_per_fixture']} ft of run"}[r['count_rule']]
            f.write(f"| {r['room_type']} | {r['n_rooms']} | {r['fixture_type']} | {r['count_rule']} | {val} | "
                    f"{r['w_per_sf_median']} ({r['w_per_sf_range']}) | {r['em_share']} ({r['rooms_with_em']}) | "
                    f"{r['exit_signs_seen']} | {r['confidence']} |\n")
        f.write('\n## Row direction (which way rows / 2x4s run)\n'
                "`rows_vs_long`: rows parallel or perpendicular to the room's long axis. `rows_vs_window`: rows parallel to the "
                'window wall, or running toward it. (k/n) = rooms that agree / rooms measured. Design uses the window relation '
                'when the target room has a window side, else the long-axis relation; with neither it falls back to the textbook '
                '(rows parallel to the window wall, for daylight zones) and flags LOW.\n\n'
                '| Room type | Fixture | vs long axis | vs windows | Row length ft | Cover | Row spacing ft | Measured | Conf |\n'
                '|---|---|---|---|---|---|---|---|---|\n')
        for r in rb:
            f.write(f"| {r['room_type']} | {r['fixture_type']} | {r['rows_vs_long'] or '-'} | {r['rows_vs_window'] or '-'} | "
                    f"{r['row_len_ft'] or '-'} | {r['row_cover'] or '-'} | {r['row_spacing_ft'] or '-'} | {r['orient_n']} | {r['orient_conf']} |\n")
        top = sorted(rb, key=lambda r: (-risk_score(r), r['room_type']))[:3]
        f.write('\n## Check these 3 rules first (riskiest)\n')
        for i, r in enumerate(top, 1):
            f.write(f"{i}. **{r['room_type']}** (n={r['n_rooms']}, rooms {r['rooms']}): {r['risk'] or 'lowest-evidence rule'}\n")
        f.write('\n## Corner rooms (windows on two walls)\nWhich window wall the rows run TOWARD: the main facade (a wall on '
                "the building's long side) or the end facade. Learned per type, else from all corner rooms.\n\n")
        for r in rb:
            if r['corner_rows']:
                f.write(f"- {r['room_type']}: rows {r['corner_rows']}\n")
        f.write('\nLOW rules (n=1) have `use_rule=procedure`: the design uses the textbook procedure for that room type '
                "with the engineer's fixture. Set `use_rule=learned` only if you confirm the rule.\n"
                'A rule from 2 rooms that agree (`consistent` column) stays `learned`: few rooms, same answer. '
                'Only a rule from 1 room, or from rooms that disagree, uses the procedure.\n'
                'Emergency: the NFPA 101 procedure count is a floor in every room; the learned EM share can only add on top.\n')
        f.write('\n## Engineer review\nEdit `rulebook.csv` if a rule is wrong (e.g. `em_override` = EM fixtures per room, '
                'or a different `fixture_type`), write why in `engineer_note`, then run `run.py approve`.\n'
                'Rooms on the target floor whose type is not here fall back to the textbook procedure and are logged.\n')
    return rb


def approve(out, who):
    p = os.path.join(out, 'rulebook.csv')
    h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    json.dump(dict(sha256=h, approved_by=who), open(os.path.join(out, 'rulebook.approved.json'), 'w'), indent=1)
    return h


def check_approved(rb_path):
    a = os.path.join(os.path.dirname(rb_path), 'rulebook.approved.json')
    if not os.path.exists(a):
        return None
    j = json.load(open(a))
    return j if j['sha256'] == hashlib.sha256(open(rb_path, 'rb').read()).hexdigest() else None


def risk_score(r):
    k = r.get('risk', '')
    return (4 if 'from 1 room' in k else 0) + (2 if 'only 2' in k and 'consistent' not in k else 0) + (2 if 'EM share' in k else 0) +         (1 if 'fixed count' in k else 0) + (1 if 'spread' in k else 0) + (1 if 'partial' in k else 0) +         (2 if 'direction mixed' in k else 0) + (1 if 'direction not measured' in k else 0)

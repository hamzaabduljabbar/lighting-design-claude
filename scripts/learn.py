"""Learn the engineer's per-room-type rulebook from observations of ONE designed floor.
Input: observations.csv (one row per room on the designed floor, filled by Claude from the sheet + detect counts)
       schedule.csv (fixture schedule of that set).
Output: rulebook.csv (DRAFT, editable by the engineer) + rulebook.md. The approval gate is `run.py approve`."""
import collections, hashlib, json, os, statistics as st
from common import rd, wr, num, parse_mix, mix_str, category, PRE

RB_FIELDS = ['room_type', 'category', 'n_rooms', 'fixture_type', 'count_rule', 'fixed_count', 'sf_per_fixture',
             'ft_per_fixture', 'w_per_sf_median', 'w_per_sf_range', 'area_range_sf', 'em_share', 'rooms_with_em',
             'em_override', 'shelter_em_share', 'exit_signs_seen', 'confidence', 'use_rule', 'risk', 'rooms', 'engineer_note']


def learn(obs_path, sched_path, out):
    obs, sch = rd(obs_path), {r['type']: r for r in rd(sched_path)}
    missing = sorted({t for o in obs for t in parse_mix(o['fixtures']) if t not in sch})
    if missing:
        raise SystemExit(f'fixture types not in schedule.csv: {missing}. Add them (lumens, watts) first.')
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
        risk = []
        if len(L) == 1:
            risk.append('learned from 1 room: falls back to the procedure unless you set use_rule=learned')
        elif len(L) == 2:
            risk.append('only 2 rooms')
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
                       use_rule='procedure' if len(L) == 1 else 'learned', risk='; '.join(risk),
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
        top = sorted(rb, key=lambda r: (-risk_score(r), r['room_type']))[:3]
        f.write('\n## Check these 3 rules first (riskiest)\n')
        for i, r in enumerate(top, 1):
            f.write(f"{i}. **{r['room_type']}** (n={r['n_rooms']}, rooms {r['rooms']}): {r['risk'] or 'lowest-evidence rule'}\n")
        f.write('\nLOW rules (n=1) have `use_rule=procedure`: the design uses the textbook procedure for that room type '
                "with the engineer's fixture. Set `use_rule=learned` only if you confirm the rule.\n"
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
    return (4 if 'from 1 room' in k else 0) + (2 if 'only 2' in k else 0) + (2 if 'EM share' in k else 0) +         (1 if 'fixed count' in k else 0) + (1 if 'spread' in k else 0) + (1 if 'partial' in k else 0)

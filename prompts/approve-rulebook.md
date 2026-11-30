# Rulebook approval gate

Show `learned/rulebook.md`. It ends with **"Check these 3 rules first"** - the riskiest rules (learned from one room,
two rooms, a fixed count from few rooms, mixed room sizes, a partial count, or an EM share that looks low for an
egress room). Ask, for those three first and then any other:
- Is this the rule you use? (fixture type, count rule, EM per room)
- Is any room on the designed floor special (storm shelter, inverter EM, owner-driven) so it should not set the rule?
- Row direction (section "Row direction"): do the rows / 2x4s run the way you draw them, relative to the room's long
  axis and to the windows? (e.g. classroom pendants run toward the windows, across the room). Fix
  `rows_vs_long` / `rows_vs_window` (`parallel`, `perpendicular`, `toward`), `row_spacing_ft`, `row_cover`.
Apply the answers by editing `rulebook.csv` (`fixture_type`, `count_rule`, `fixed_count`, `sf_per_fixture`,
`ft_per_fixture`, `em_override`, `use_rule`) with the reason in `engineer_note`. Then:
`run.py approve --out learned --by "<name>"`. Any later edit voids the approval (hash check).

Rules learned from 1 room come out `use_rule=procedure` (LOW): design uses the textbook lumen method with the
engineer's fixture for that room type. Only set `use_rule=learned` if the reviewer confirms the rule.
**Few rooms is not the same as wrong.** A rule from 2-3 rooms whose W/sf agrees (column `consistent`, e.g.
"consistent: 2 rooms on floors 1,3, W/sf 0.53-0.55") comes out `use_rule=learned`: KEEP it, even when it is in the
top-3 flags. Only a single example, or rooms that disagree, fall back to the procedure.
Corner rooms (section "Corner rooms"): check which window wall the rows run toward (main facade or end facade).
Emergency: the NFPA 101 procedure count is always the minimum; EM edits can only add on top.

## Engineer reviewing
Never approve on the engineer's behalf. Use their name in `--by`.

## Solo user (no engineer)
The user may approve the rulebook themselves. Walk them through the 3 flagged rules: for each, say what the rule
does to the target floor and the procedure alternative. Default for anything they cannot judge: leave the
`use_rule` the script set (procedure for 1 room or disagreeing rooms, learned for consistent ones). Do NOT move a
consistent rule to the procedure just because it is flagged - that cost Bliss Hall 3 of 21 rooms in testing. Then `run.py approve --by "<name> (self-review, no engineer)"`. Every output stays
PRELIMINARY and the design log shows it was self-reviewed - say so in the report.

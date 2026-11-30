# Rulebook approval gate

Show `learned/rulebook.md`. It ends with **"Check these 3 rules first"** - the riskiest rules (learned from one room,
two rooms, a fixed count from few rooms, mixed room sizes, a partial count, or an EM share that looks low for an
egress room). Ask, for those three first and then any other:
- Is this the rule you use? (fixture type, count rule, EM per room)
- Is any room on the designed floor special (storm shelter, inverter EM, owner-driven) so it should not set the rule?
Apply the answers by editing `rulebook.csv` (`fixture_type`, `count_rule`, `fixed_count`, `sf_per_fixture`,
`ft_per_fixture`, `em_override`, `use_rule`) with the reason in `engineer_note`. Then:
`run.py approve --out learned --by "<name>"`. Any later edit voids the approval (hash check).

Rules learned from 1 room come out `use_rule=procedure` (LOW): design uses the textbook lumen method with the
engineer's fixture for that room type. Only set `use_rule=learned` if the reviewer confirms the rule.
Emergency: the NFPA 101 procedure count is always the minimum; EM edits can only add on top.

## Engineer reviewing
Never approve on the engineer's behalf. Use their name in `--by`.

## Solo user (no engineer)
The user may approve the rulebook themselves. Walk them through the 3 flagged rules: for each, say what the rule
does to the target floor and the procedure alternative. Default for anything they cannot judge: leave LOW rules on
`use_rule=procedure`. Then `run.py approve --by "<name> (self-review, no engineer)"`. Every output stays
PRELIMINARY and the design log shows it was self-reviewed - say so in the report.

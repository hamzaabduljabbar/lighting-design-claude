# Learned lighting rulebook (DRAFT - needs engineer approval)

PRELIMINARY - NOT FOR CONSTRUCTION

Learned from 41 rooms in `observations.csv`. Fixture data from `schedule.csv`.

| Room type | Rooms | Fixture | Rule | Value | W/sf (range) | EM share | Exits | Conf |
|---|---|---|---|---|---|---|---|---|
| classroom | 4 | LG72 | per_sf | 1 per 90.5 sf | 0.6 (0.59-0.64) | 0.0 (0/4) | 0 | HIGH |
| classroom-small | 2 | LG72 | per_sf | 1 per 94.6 sf | 0.57 (0.57-0.57) | 0.25 (2/2) | 0 | MED |
| closet | 1 | LG48 | fixed | 1 per room | 1.4 (1.40-1.40) | 0.0 (0/1) | 0 | LOW (n=1) |
| corridor | 5 | LG48 | per_ft | 1 per 8.5 ft of run | 0.54 (0.35-0.90) | 0.18 (3/5) | 8 | HIGH |
| data | 1 | L4 | fixed | 1 per room | 1.53 (1.53-1.53) | 0.0 (0/1) | 0 | LOW (n=1) |
| electrical | 2 | L4 | per_sf | 1 per 129.5 sf | 0.51 (0.23-0.79) | 0.33 (1/2) | 0 | MED |
| janitor | 2 | LG48 | fixed | 1 per room | 0.75 (0.61-0.89) | 0.0 (0/2) | 0 | MED |
| mechanical | 5 | L4 | fixed | 1 per room | 0.77 (0.77-1.15) | 0.0 (0/5) | 0 | HIGH |
| riser | 1 | L4 | fixed | 1 per room | 1.53 (1.53-1.53) | 0.0 (0/1) | 0 | LOW (n=1) |
| staff toilet | 1 | LG48 | fixed | 1 per room | 0.47 (0.47-0.47) | 0.0 (0/1) | 0 | LOW (n=1) |
| stair | 2 | SL1 | per_sf | 1 per 100.0 sf | 0.68 (0.68-0.68) | 0.5 (1/2) | 2 | MED |
| storage | 1 | LG48 | per_sf | 1 per 71.7 sf | 0.59 (0.59-0.59) | 0.17 (1/1) | 0 | LOW (n=1) |
| supplies | 6 | LG48 | fixed | 1 per room | 0.93 (0.93-0.93) | 0.0 (0/6) | 0 | HIGH |
| toilet | 4 | LG48 | per_sf | 1 per 57.7 sf | 0.75 (0.63-1.08) | 0.21 (2/4) | 0 | HIGH |
| vestibule | 2 | LG48 | fixed | 1 per room | 0.53 (0.53-0.53) | 1.0 (2/2) | 2 | MED |
| walkway | 1 | LG48 | per_ft | 1 per 10.0 ft of run | 0.47 (0.47-0.47) | 0.4 (1/1) | 1 | LOW (n=1) |
| workroom | 1 | LG72 | per_sf | 1 per 82.9 sf | 0.65 (0.65-0.65) | 0.29 (1/1) | 0 | LOW (n=1) |

## Engineer review
Edit `rulebook.csv` if a rule is wrong (e.g. `em_override` = EM fixtures per room, or a different `fixture_type`), write why in `engineer_note`, then run `run.py approve`.
Rooms on the target floor whose type is not here fall back to the textbook procedure and are logged.

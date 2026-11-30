# Union Hill 2nd floor (owner std) - preliminary lighting design log

**PRELIMINARY - NOT FOR CONSTRUCTION**

**Mode:** learned. Learned from your engineer's designed floor (approved rulebook).

**Precedence:** owner rules > learned rulebook > textbook procedure (lumen method, CU from room cavity ratio, LLF 0.8). Checks: ASHRAE 90.1-2013 space-by-space LPD, NFPA 101 7.9 (1 fc avg egress in EM mode), 7.10 exit signs.

**Inputs:**
- architectural plan: plans.pdf p37
- rooms: rooms-f2.csv
- rulebook: learned\rulebook.csv (approved by test reviewer (emulated engineer gate))
- schedule: inputs\schedule.csv
- owner standard: electrical-design/owner-std/k12-district-std.md (MOCK)
- exits: inputs\exits-f2.csv

## Totals
- 99 fixtures {'LG72': 54, 'LG48': 21, 'L4G': 9, 'L4VT': 9, 'W1': 6} + 4 exit signs; 33 emergency fixtures.
- 4,344 W over 8,354 sf = 0.52 W/sf. ASHRAE 90.1-2013 space-by-space allowance 8,771 W -> PASS (trade-off across spaces).
- Conflicts logged: 50 (`conflicts.csv`). DXF read-back check: OK {'LG72': 54, 'LG48': 21, 'L4G': 9, 'L4VT': 9, 'W1': 6, 'XA': 2, 'XB': 2}.

## Rooms
| Room | Name | sf | Fixtures | W/sf vs allow | calc fc / target | EM | Egress EM | Source | Conf | Deviations |
|---|---|---|---|---|---|---|---|---|---|---|
| 211 | CLASSROOM | 781 | 9 LG72 | 0.62 / 1.24 PASS | 47.1 / 50 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) + owner | HIGH |  |
| 213 | CLASSROOM | 737 | 8 LG72 | 0.59 / 1.24 PASS | 43.8 / 50 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) + owner | HIGH |  |
| 215 | CLASSROOM | 737 | 8 LG72 | 0.59 / 1.24 PASS | 43.8 / 50 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) + owner | HIGH |  |
| 210 | CLASSROOM | 711 | 8 LG72 | 0.61 / 1.24 PASS | 45.4 / 50 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) + owner | HIGH |  |
| 212 | CLASSROOM | 724 | 8 LG72 | 0.60 / 1.24 PASS | 44.6 / 50 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) + owner | HIGH |  |
| 214 | CLASSROOM | 750 | 8 LG72 | 0.58 / 1.24 PASS | 43.0 / 50 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) + owner | HIGH |  |
| 208 | CLASSROOM | 345 | 4 LG72 | 0.63 / 1.24 PASS | 42.1 / 50 | 1 |  | learned rule 'classroom-small' (per_sf, n=2, MED) + owner | MED |  |
| 202 | WORK ROOM | 122 | 1 LG72 | 0.44 / 1.11 PASS | 23.6 / 40 | 1 |  | learned rule 'workroom' (per_sf, n=1, LOW (n=1)) + owner | LOW | area 122 sf outside learned 580-580 sf; density rule extrapolated |
| 200 | CORRIDOR | 1330 | 13 LG48 | 0.41 / 0.66 PASS | 16.9 / 15 | 3 | 1.1 fc EM avg (OK) | learned rule 'corridor' (per_ft, n=5, HIGH) + owner | HIGH | EM raised 2 -> 3 for 1 fc egress |
| 207 | CORRIDOR | 300 | 3 LG48 | 0.42 / 0.66 PASS | 13.4 / 15 | 1 | 1.3 fc EM avg (OK) | learned rule 'corridor' (per_ft, n=5, HIGH) + owner | HIGH |  |
| 205 | BOYS | 200 | 2 LG48 | 0.42 / 0.98 PASS | 21.9 / 20 | 1 |  | learned rule 'toilet' (per_sf, n=4, HIGH) + owner | HIGH |  |
| 203 | GIRLS | 200 | 2 LG48 | 0.42 / 0.98 PASS | 21.9 / 20 | 1 |  | learned rule 'toilet' (per_sf, n=4, HIGH) + owner | HIGH |  |
| 201 | JANITOR | 47 | 1 L4G | 0.34 / 1.24 PASS | 11.9 / 15 | 0 |  | learned rule 'janitor' (fixed, n=2, MED) + owner | MED |  |
| 217 | STAFF | 60 | 1 LG48 | 0.70 / 1.11 PASS | 26.9 / 40 | 0 |  | learned rule 'staff toilet' (fixed, n=1, LOW (n=1)) + owner | LOW |  |
| 204 | SUPPLIES | 95 | 2 L4G | 0.34 / 0.63 PASS | 11.8 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) + owner | MED | area 95 sf > 2x learned max 45: switched to 1 per 45.0 sf |
| 210A | SUPPLIES | 60 | 1 L4G | 0.27 / 0.63 PASS | 11.2 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) + owner | HIGH |  |
| 211A | SUPPLIES | 55 | 1 L4G | 0.29 / 0.63 PASS | 10.2 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) + owner | HIGH |  |
| 212B | SUPPLIES | 45 | 1 L4G | 0.36 / 1.24 PASS | 12.4 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) + owner | HIGH |  |
| 213B | SUPPLIES | 45 | 1 L4G | 0.36 / 1.24 PASS | 12.4 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) + owner | HIGH |  |
| 214A | SUPPLIES | 45 | 1 L4G | 0.36 / 1.24 PASS | 14.9 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) + owner | HIGH |  |
| 215A | SUPPLIES | 45 | 1 L4G | 0.36 / 1.24 PASS | 12.4 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) + owner | HIGH |  |
| 204A | MECH. | 35 | 1 L4VT | 0.63 / 0.95 PASS | 24.0 / 30 | 1 |  | learned rule 'mechanical' (fixed, n=5, HIGH) + owner | HIGH |  |
| 209 | MECHANICAL | 60 | 1 L4VT | 0.37 / 0.95 PASS | 14.0 / 30 | 1 |  | learned rule 'mechanical' (fixed, n=5, HIGH) + owner | HIGH |  |
| 216 | MECH. | 25 | 1 L4VT | 0.88 / 0.95 PASS | 33.6 / 30 | 1 |  | learned rule 'mechanical' (fixed, n=5, HIGH) + owner | HIGH |  |
| 213A | MECHANICAL | 75 | 1 L4VT | 0.29 / 0.95 PASS | 12.8 / 30 | 1 |  | learned rule 'mechanical' (fixed, n=5, HIGH) + owner | HIGH |  |
| 212A | MECHANICAL | 75 | 1 L4VT | 0.29 / 0.95 PASS | 12.8 / 30 | 1 |  | learned rule 'mechanical' (fixed, n=5, HIGH) + owner | HIGH |  |
| 208C | MECHANICAL | 50 | 1 L4VT | 0.44 / 0.95 PASS | 16.8 / 30 | 1 |  | learned rule 'mechanical' (fixed, n=5, HIGH) + owner | HIGH |  |
| 206 | SPRKLR RISER | 36 | 1 L4VT | 0.61 / 0.95 PASS | 23.3 / 30 | 1 |  | learned rule 'riser' (fixed, n=1, LOW (n=1)) + owner | LOW |  |
| 208B | ELECTRICAL | 74 | 1 L4VT | 0.30 / 0.95 PASS | 12.6 / 30 | 1 |  | learned rule 'electrical' (per_sf, n=2, MED) + owner | MED | area 74 sf outside learned 116-201 sf; density rule extrapolated |
| 208A | DATA | 30 | 1 L4VT | 0.73 / 0.95 PASS | 28.0 / 30 | 1 |  | learned rule 'data' (fixed, n=1, LOW (n=1)) + owner | LOW |  |
| STA | STAIR A | 230 | 3 W1 | 0.42 / 0.69 PASS | 17.9 / 15 | 2 | 4.2 fc EM avg (OK) | learned rule 'stair' (per_sf, n=2, MED) + owner | MED |  |
| STB | STAIR B | 230 | 3 W1 | 0.42 / 0.69 PASS | 19.2 / 15 | 2 | 4.5 fc EM avg (OK) | learned rule 'stair' (per_sf, n=2, MED) + owner | MED |  |

## Exit signs
- X-01 XA (1 face) in 200: stair A door from corridor 200
- X-02 XA (1 face) in 200: stair B door from corridor 200
- X-03 XB (2 face) in 207: corridor 207/200 turn
- X-04 XB (2 face) in 200: corridor 200 mid-point, two directions

## Flags for the engineer
- 202 WORK ROOM: calc 23.6 fc < 80% of owner 40 fc under the W/sf cap
- 201 JANITOR: calc 11.9 fc < 80% of owner 15 fc under the W/sf cap
- 217 STAFF: calc 26.9 fc < 80% of owner 40 fc under the W/sf cap
- 204 SUPPLIES: calc 11.8 fc < 80% of owner 15 fc under the W/sf cap
- 210A SUPPLIES: calc 11.2 fc < 80% of owner 15 fc under the W/sf cap
- 211A SUPPLIES: calc 10.2 fc < 80% of owner 15 fc under the W/sf cap
- 204A MECH.: 0.63 W/sf > owner cap 0.4 with the smallest count (1) - needs owner variance
- 204A MECH.: calc 24.0 fc < 80% of owner 30 fc under the W/sf cap
- 209 MECHANICAL: calc 14.0 fc < 80% of owner 30 fc under the W/sf cap
- 216 MECH.: 0.88 W/sf > owner cap 0.4 with the smallest count (1) - needs owner variance
- 213A MECHANICAL: calc 12.8 fc < 80% of owner 30 fc under the W/sf cap
- 212A MECHANICAL: calc 12.8 fc < 80% of owner 30 fc under the W/sf cap
- 208C MECHANICAL: 0.44 W/sf > owner cap 0.4 with the smallest count (1) - needs owner variance
- 208C MECHANICAL: calc 16.8 fc < 80% of owner 30 fc under the W/sf cap
- 206 SPRKLR RISER: 0.61 W/sf > owner cap 0.4 with the smallest count (1) - needs owner variance
- 206 SPRKLR RISER: calc 23.3 fc < 80% of owner 30 fc under the W/sf cap
- 208B ELECTRICAL: calc 12.6 fc < 80% of owner 30 fc under the W/sf cap
- 208A DATA: 0.73 W/sf > owner cap 0.4 with the smallest count (1) - needs owner variance

## Not in this design
Power, circuiting, panel schedules, conduit and controls wiring are not included (lighting only). Controls intent from an owner standard is not designed here.

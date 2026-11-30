# Union Hill 2nd floor - preliminary lighting design log

**PRELIMINARY - NOT FOR CONSTRUCTION**

**Mode:** learned. Learned from your engineer's designed floor (approved rulebook).

**Precedence:** owner rules > learned rulebook > textbook procedure (lumen method, CU from room cavity ratio, LLF 0.8). Checks: ASHRAE 90.1-2013 space-by-space LPD, NFPA 101 7.9 (1 fc avg egress in EM mode), 7.10 exit signs.

**Inputs:**
- architectural plan: plans.pdf p37
- rooms: rooms-f2.csv
- rulebook: learned\rulebook.csv (approved by test reviewer (emulated engineer gate))
- schedule: inputs\schedule.csv
- owner standard: none
- exits: inputs\exits-f2.csv

## Totals
- 100 fixtures {'LG72': 54, 'LG48': 33, 'L4': 9, 'SL1': 4} + 4 exit signs; 25 emergency fixtures.
- 5,000 W over 8,354 sf = 0.60 W/sf. ASHRAE 90.1-2013 space-by-space allowance 8,771 W -> PASS (trade-off across spaces).
- Conflicts logged: 17 (`conflicts.csv`). DXF read-back check: OK {'LG72': 54, 'LG48': 33, 'L4': 9, 'SL1': 4, 'XA': 2, 'XB': 2}.

## Rooms
| Room | Name | sf | Fixtures | W/sf vs allow | calc fc / target | EM | Egress EM | Source | Conf | Deviations |
|---|---|---|---|---|---|---|---|---|---|---|
| 211 | CLASSROOM | 781 | 9 LG72 | 0.62 / 1.24 PASS | 47.1 / 40 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) | HIGH |  |
| 213 | CLASSROOM | 737 | 8 LG72 | 0.59 / 1.24 PASS | 43.8 / 40 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) | HIGH |  |
| 215 | CLASSROOM | 737 | 8 LG72 | 0.59 / 1.24 PASS | 43.8 / 40 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) | HIGH |  |
| 210 | CLASSROOM | 711 | 8 LG72 | 0.61 / 1.24 PASS | 45.4 / 40 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) | HIGH |  |
| 212 | CLASSROOM | 724 | 8 LG72 | 0.60 / 1.24 PASS | 44.6 / 40 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) | HIGH |  |
| 214 | CLASSROOM | 750 | 8 LG72 | 0.58 / 1.24 PASS | 43.0 / 40 | 2 |  | learned rule 'classroom' (per_sf, n=4, HIGH) | HIGH |  |
| 208 | CLASSROOM | 345 | 4 LG72 | 0.63 / 1.24 PASS | 42.1 / 40 | 1 |  | learned rule 'classroom-small' (per_sf, n=2, MED) | MED |  |
| 202 | WORK ROOM | 122 | 1 LG72 | 0.44 / 1.11 PASS | 23.6 / 40 | 1 |  | learned rule 'workroom' (per_sf, n=1, LOW (n=1)) | LOW | area 122 sf outside learned 580-580 sf; density rule extrapolated |
| 200 | CORRIDOR | 1330 | 13 LG48 | 0.41 / 0.66 PASS | 16.9 / 10 | 3 | 1.1 fc EM avg (OK) | learned rule 'corridor' (per_ft, n=5, HIGH) | HIGH | EM raised 2 -> 3 for 1 fc egress |
| 207 | CORRIDOR | 300 | 4 LG48 | 0.56 / 0.66 PASS | 17.9 / 10 | 1 | 1.3 fc EM avg (OK) | learned rule 'corridor' (per_ft, n=5, HIGH) | HIGH |  |
| 205 | BOYS | 200 | 3 LG48 | 0.63 / 0.98 PASS | 32.8 / 15 | 1 |  | learned rule 'toilet' (per_sf, n=4, HIGH) | HIGH |  |
| 203 | GIRLS | 200 | 3 LG48 | 0.63 / 0.98 PASS | 32.8 / 15 | 1 |  | learned rule 'toilet' (per_sf, n=4, HIGH) | HIGH |  |
| 201 | JANITOR | 47 | 1 LG48 | 0.89 / 1.24 PASS | 28.6 / 15 | 0 |  | learned rule 'janitor' (fixed, n=2, MED) | MED |  |
| 217 | STAFF | 60 | 1 LG48 | 0.70 / 1.11 PASS | 26.9 / 40 | 0 |  | learned rule 'staff toilet' (fixed, n=1, LOW (n=1)) | LOW |  |
| 204 | SUPPLIES | 95 | 2 LG48 | 0.88 / 0.63 OVER (trade-off) | 28.3 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) | MED | area 95 sf > 2x learned max 45: switched to 1 per 45.0 sf |
| 210A | SUPPLIES | 60 | 1 LG48 | 0.70 / 0.63 OVER (trade-off) | 26.9 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) | HIGH |  |
| 211A | SUPPLIES | 55 | 1 LG48 | 0.76 / 0.63 OVER (trade-off) | 24.4 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) | HIGH |  |
| 212B | SUPPLIES | 45 | 1 LG48 | 0.93 / 1.24 PASS | 29.9 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) | HIGH |  |
| 213B | SUPPLIES | 45 | 1 LG48 | 0.93 / 1.24 PASS | 29.9 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) | HIGH |  |
| 214A | SUPPLIES | 45 | 1 LG48 | 0.93 / 1.24 PASS | 35.8 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) | HIGH |  |
| 215A | SUPPLIES | 45 | 1 LG48 | 0.93 / 1.24 PASS | 29.9 / 15 | 0 |  | learned rule 'supplies' (fixed, n=6, HIGH) | HIGH |  |
| 204A | MECH. | 35 | 1 L4 | 1.31 / 0.95 OVER (trade-off) | 41.6 / 15 | 0 |  | learned rule 'mechanical' (fixed, n=5, HIGH) | HIGH |  |
| 209 | MECHANICAL | 60 | 1 L4 | 0.77 / 0.95 PASS | 24.3 / 15 | 0 |  | learned rule 'mechanical' (fixed, n=5, HIGH) | HIGH |  |
| 216 | MECH. | 25 | 1 L4 | 1.84 / 0.95 OVER (trade-off) | 58.2 / 15 | 0 |  | learned rule 'mechanical' (fixed, n=5, HIGH) | HIGH |  |
| 213A | MECHANICAL | 75 | 1 L4 | 0.61 / 0.95 PASS | 22.2 / 15 | 0 |  | learned rule 'mechanical' (fixed, n=5, HIGH) | HIGH |  |
| 212A | MECHANICAL | 75 | 1 L4 | 0.61 / 0.95 PASS | 22.2 / 15 | 0 |  | learned rule 'mechanical' (fixed, n=5, HIGH) | HIGH |  |
| 208C | MECHANICAL | 50 | 1 L4 | 0.92 / 0.95 PASS | 29.1 / 15 | 0 |  | learned rule 'mechanical' (fixed, n=5, HIGH) | HIGH |  |
| 206 | SPRKLR RISER | 36 | 1 L4 | 1.28 / 0.95 OVER (trade-off) | 40.4 / 15 | 0 |  | learned rule 'riser' (fixed, n=1, LOW (n=1)) | LOW |  |
| 208B | ELECTRICAL | 74 | 1 L4 | 0.62 / 0.95 PASS | 21.9 / 15 | 1 |  | learned rule 'electrical' (per_sf, n=2, MED) | MED | area 74 sf outside learned 116-201 sf; density rule extrapolated |
| 208A | DATA | 30 | 1 L4 | 1.53 / 0.95 OVER (trade-off) | 48.5 / 15 | 0 |  | learned rule 'data' (fixed, n=1, LOW (n=1)) | LOW |  |
| STA | STAIR A | 230 | 2 SL1 | 0.59 / 0.69 PASS | 21.5 / 10 | 2 | 4.2 fc EM avg (OK) | learned rule 'stair' (per_sf, n=2, MED) | MED |  |
| STB | STAIR B | 230 | 2 SL1 | 0.59 / 0.69 PASS | 23.0 / 10 | 2 | 4.5 fc EM avg (OK) | learned rule 'stair' (per_sf, n=2, MED) | MED |  |

## Exit signs
- X-01 XA (1 face) in 200: stair A door from corridor 200
- X-02 XA (1 face) in 200: stair B door from corridor 200
- X-03 XB (2 face) in 207: corridor 207/200 turn
- X-04 XB (2 face) in 200: corridor 200 mid-point, two directions

## Flags for the engineer
- none

## Not in this design
Power, circuiting, panel schedules, conduit and controls wiring are not included (lighting only). Controls intent from an owner standard is not designed here.

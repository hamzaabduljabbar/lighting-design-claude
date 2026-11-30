# Union Hill 2nd floor - preliminary lighting design log

**PRELIMINARY - NOT FOR CONSTRUCTION**

**Mode:** textbook-only. TEXTBOOK-ONLY: reasonable design + load estimate, not your engineer's style.

**Precedence:** owner rules > learned rulebook > textbook procedure (lumen method, CU from room cavity ratio, LLF 0.8). Checks: ASHRAE 90.1-2013 space-by-space LPD, NFPA 101 7.9 (1 fc avg egress in EM mode), 7.10 exit signs.

**Inputs:**
- architectural plan: plans.pdf p37
- rooms: rooms-f2.csv
- rulebook: none (textbook-only)
- schedule: library/textbook-fixtures.csv
- owner standard: none
- exits: inputs\exits-f2.csv

## Totals
- 143 fixtures {'LP': 89, 'T24': 6, 'T22': 32, 'S2': 6, 'S4': 4, 'W4': 6} + 4 exit signs; 32 emergency fixtures.
- 4,180 W over 8,354 sf = 0.50 W/sf. ASHRAE 90.1-2013 space-by-space allowance 8,771 W -> PASS (trade-off across spaces).
- Conflicts logged: 0 (`conflicts.csv`). DXF read-back check: OK {'LP': 89, 'T24': 6, 'T22': 32, 'S2': 6, 'S4': 4, 'W4': 6, 'XA': 2, 'XB': 2}.

## Rooms
| Room | Name | sf | Fixtures | W/sf vs allow | calc fc / target | EM | Egress EM | Source | Conf | Deviations |
|---|---|---|---|---|---|---|---|---|---|---|
| 211 | CLASSROOM | 781 | 14 LP | 0.57 / 1.24 PASS | 40.7 / 40 | 2 |  | textbook procedure | MED |  |
| 213 | CLASSROOM | 737 | 14 LP | 0.61 / 1.24 PASS | 42.6 / 40 | 2 |  | textbook procedure | MED |  |
| 215 | CLASSROOM | 737 | 14 LP | 0.61 / 1.24 PASS | 42.6 / 40 | 2 |  | textbook procedure | MED |  |
| 210 | CLASSROOM | 711 | 13 LP | 0.58 / 1.24 PASS | 41.0 / 40 | 2 |  | textbook procedure | MED |  |
| 212 | CLASSROOM | 724 | 13 LP | 0.57 / 1.24 PASS | 40.2 / 40 | 2 |  | textbook procedure | MED |  |
| 214 | CLASSROOM | 750 | 14 LP | 0.60 / 1.24 PASS | 41.8 / 40 | 2 |  | textbook procedure | MED |  |
| 208 | CLASSROOM | 345 | 7 LP | 0.65 / 1.24 PASS | 40.9 / 40 | 1 |  | textbook procedure | MED |  |
| 202 | WORK ROOM | 122 | 4 T24 | 1.05 / 1.11 PASS | 52.5 / 40 | 0 |  | textbook procedure | MED |  |
| 200 | CORRIDOR | 1330 | 13 T22 | 0.23 / 0.66 PASS | 10.6 / 10 | 7 | 2.7 fc EM avg (OK) | textbook procedure | MED |  |
| 207 | CORRIDOR | 300 | 4 T22 | 0.32 / 0.66 PASS | 11.2 / 10 | 2 | 2.6 fc EM avg (OK) | textbook procedure | MED |  |
| 205 | BOYS | 200 | 3 T22 | 0.36 / 0.98 PASS | 20.5 / 15 | 1 |  | textbook procedure | MED |  |
| 203 | GIRLS | 200 | 3 T22 | 0.36 / 0.98 PASS | 20.5 / 15 | 1 |  | textbook procedure | MED |  |
| 201 | JANITOR | 47 | 1 T22 | 0.51 / 1.24 PASS | 17.9 / 15 | 0 |  | textbook procedure | MED |  |
| 217 | STAFF | 60 | 2 T24 | 1.07 / 1.11 PASS | 44.8 / 40 | 0 |  | textbook procedure | MED |  |
| 204 | SUPPLIES | 95 | 2 T22 | 0.51 / 0.63 PASS | 17.7 / 15 | 0 |  | textbook procedure | MED |  |
| 210A | SUPPLIES | 60 | 1 T22 | 0.40 / 0.63 PASS | 16.8 / 15 | 0 |  | textbook procedure | MED |  |
| 211A | SUPPLIES | 55 | 1 T22 | 0.44 / 0.63 PASS | 15.3 / 15 | 0 |  | textbook procedure | MED |  |
| 212B | SUPPLIES | 45 | 1 T22 | 0.53 / 1.24 PASS | 18.7 / 15 | 0 |  | textbook procedure | MED |  |
| 213B | SUPPLIES | 45 | 1 T22 | 0.53 / 1.24 PASS | 18.7 / 15 | 0 |  | textbook procedure | MED |  |
| 214A | SUPPLIES | 45 | 1 T22 | 0.53 / 1.24 PASS | 22.4 / 15 | 0 |  | textbook procedure | MED |  |
| 215A | SUPPLIES | 45 | 1 T22 | 0.53 / 1.24 PASS | 18.7 / 15 | 0 |  | textbook procedure | MED |  |
| 204A | MECH. | 35 | 1 S2 | 0.43 / 0.95 PASS | 16.0 / 15 | 0 |  | textbook procedure | MED |  |
| 209 | MECHANICAL | 60 | 1 S4 | 0.50 / 0.95 PASS | 18.7 / 15 | 0 |  | textbook procedure | MED |  |
| 216 | MECH. | 25 | 1 S2 | 0.60 / 0.95 PASS | 22.4 / 15 | 0 |  | textbook procedure | MED |  |
| 213A | MECHANICAL | 75 | 1 S4 | 0.40 / 0.95 PASS | 17.1 / 15 | 0 |  | textbook procedure | MED |  |
| 212A | MECHANICAL | 75 | 1 S4 | 0.40 / 0.95 PASS | 17.1 / 15 | 0 |  | textbook procedure | MED |  |
| 208C | MECHANICAL | 50 | 2 S2 | 0.60 / 0.95 PASS | 22.4 / 15 | 0 |  | textbook procedure | MED |  |
| 206 | SPRKLR RISER | 36 | 1 S2 | 0.42 / 0.95 PASS | 15.6 / 15 | 0 |  | textbook procedure | MED |  |
| 208B | ELECTRICAL | 74 | 1 S4 | 0.41 / 0.95 PASS | 16.9 / 15 | 1 |  | textbook procedure | MED |  |
| 208A | DATA | 30 | 1 S2 | 0.50 / 0.95 PASS | 18.7 / 15 | 1 |  | textbook procedure | MED |  |
| STA | STAIR A | 230 | 3 W4 | 0.33 / 0.69 PASS | 13.5 / 10 | 3 | 6.3 fc EM avg (OK) | textbook procedure | MED |  |
| STB | STAIR B | 230 | 3 W4 | 0.33 / 0.69 PASS | 14.4 / 10 | 3 | 6.7 fc EM avg (OK) | textbook procedure | MED |  |

## Exit signs
- X-01 XA (1 face) in 200: stair A door from corridor 200
- X-02 XA (1 face) in 200: stair B door from corridor 200
- X-03 XB (2 face) in 207: corridor 207/200 turn
- X-04 XB (2 face) in 200: corridor 200 mid-point, two directions

## Flags for the engineer
- none

## Not in this design
Power, circuiting, panel schedules, conduit and controls wiring are not included (lighting only). Controls intent from an owner standard is not designed here.

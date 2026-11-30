# Lighting Design Claude

A free Claude Code skill. It drafts a floor's **lighting** layout from architectural PDFs, in the style of an
engineer whose drawings you already have, and it learns from your corrections.

**PRELIMINARY - NOT FOR CONSTRUCTION.** A first draft for an engineer to review, not a design.

## What it does
- Reads the fixture schedule (text layer, or OCR when the schedule is drawn as outlines) for lumens and watts per type.
  It doesn't assume a value the sheet prints.
- Learns a rulebook from a floor your engineer already designed: fixture type per room type, count per sf
  (or per foot of corridor), emergency share, exit signs, and which way the rows run. Row direction covers rows
  relative to the long axis and to the window wall, plus corner rooms with two window walls.
- The engineer approves the rulebook before anything is designed. A rule from a few rooms is kept when those rooms
  agree. Only a single example, or rooms that disagree, fall back to the textbook procedure.
- Designs the target floor room by room. The owner standard wins, then the learned rules, then the textbook lumen
  method.
- Checks every room against a lumen-method fc, ASHRAE 90.1-2013 LPD and NFPA 101 emergency lighting (1 fc egress).
  Places exit signs and logs every conflict.
- Outputs `room-table.xlsx`, `fixture-schedule.xlsx`, `conflicts.csv`, `design-log.md`, a marked-up PDF/PNG and an
  editable DXF in feet. The DXF has blocks with TYPE/ROOM/WATTS/EMERGENCY/ID and layers E-LITE-FIXT/EMER/EXIT/TAGS,
  E-ANNO-SCHED/TITL and A-ANNO-XREF-BKGD. All outputs are labelled PRELIMINARY.

## What it does not do
- No power, circuits, panel schedules, conduit or controls wiring.
- No photometric calculation. It uses the average lumen method only.
- It doesn't learn from a different engineer, and it can't guess owner rules you don't give it.

## Corrections: it learns from your fixes
When the draft is wrong, tell it once and the rulebook changes for every room of that type, on this floor and the next.
- **Say it.** For example: "In corner labs, rows run toward the south window wall." Claude turns the sentence into
  rulebook edits (room type, field, old -> new) with `run.py correct --say ... --set lab.corner_rows=...`.
- **Draw it.** Fix the tool's DXF in CAD and hand it back: `run.py correct --dxf edited.dxf`. It matches blocks by
  ID and finds the added, removed, moved, rotated, retyped and EM-changed fixtures per room. It then proposes rule
  changes for row direction (including the corner rule), count per sf, fixture type and emergency.
- Nothing changes until you approve the diff (`--apply --by <name>`). Every edit is logged in
  `learned/corrections.csv` (date, source, rule, field, old, new, reason). The rulebook is re-approved in your name and
  the floor is redesigned. It reports which rooms changed and checks that nothing outside the corrected room types
  moved (the old outputs are kept in `out/before-correction-*`).
- **The rulebook is per-firm and local.** It lives in your project folder, is never uploaded, and is yours to keep
  correcting.

## Tested results (honest)
"Layout" = quantity within ±20% AND rows running the same way as the real engineer's. Quantity is the fixture count
on Union Hill, and W on Bliss, because Bliss linear pendants are 4 ft units. Scored with `tests/score_orient.py`
only after each design was done. The design never saw the real sheet or a score file.

| Test | Quantity ±20% | Orientation | Layout incl. orientation |
|---|---|---|---|
| Union Hill (2-storey school), learn p71 -> design p37 | 26/32 | 24/31 | **21/32** |
| Bliss Hall (university), learn floors 1/3/4/5 -> design floor 2, **before** (last run) | W 6/21 | 13/15 | 4/21 |
| Bliss Hall, **after** (schedule lumens read, consistent rules kept, corner-room rule) | W 8/21 | 15/15 | **8/21** |
| Bliss correction test: start with no classroom/corner row rule | W 8/21 | 9/15 | 4/21 |
| ... after 1 message ("corner labs: rows toward the south window wall") | W 8/21 | 11/15 | 6/21 |
| ... after 1 edited DXF (rows rotated in classroom 210 only) | W 8/21 | 15/15 | 8/21 |

Bliss total W is 5,163 vs 5,857 real (-12%). The hand-guided Bliss run reached 9/21 on W.

Other tests (unchanged from earlier versions):

| Test | Result |
|---|---|
| Fresh learn from 1 floor, designed the other blind (Union Hill) | 26/32 rooms on count, 25/32 on W, total W +3%, 99 vs 99 fixtures |
| Textbook-only (no designed floor) | totals within 6%, but rooms poor: 0/21 (Bliss) and 8/32 (Union Hill). Every engineer picks fixtures differently |
| Learned from a different engineer (Oakman) | failed, 3/11. Learn from the SAME engineer |
| Mock owner standard | totals -1% / -6%. Real owner rules are needed for accuracy |

What fixed Bliss, without tuning to the answer:
1. BL1 lumens are now read from the schedule (800 lm/ft printed; 600 had been assumed, which put classrooms 35% over).
2. The classroom rule came from 2 rooms on 2 floors with the same W/sf, so it is now kept instead of set back to the
   textbook.
3. Corner labs 220 and 280 have windows on two walls. The training corner rooms (labs 320 and 380, plus 3 others,
   5/6 in all) run their rows toward the window wall on the building's long facade, and design now applies that rule.

**Still wrong on Bliss:** the team rooms are under (1 unit vs 2), because the meeting rule mixes 107-1,095 sf rooms.
Classrooms 240/260 (950 sf) are 40% over because the density comes from 1,200 sf rooms. The lobby, corridor and
lounge are under, and the electrical rooms are at half. The correction step is the intended way to fix these for a
firm, but none of these was "fixed" with the answer key for the scores above.

Example run included on Union Hill floor 2 (`examples/unionhill-run/`). Test folders: `test-orient/unionhill`,
`test-orient/bliss` (`prev-run/` = before) and `test-orient/bliss-correct` (`run_test.sh`).

## Requirements
Python 3.12+ and `pip install -r requirements.txt` (pymupdf, ezdxf, openpyxl). Tesseract is optional, for scanned or
outlined schedules. It runs in Claude Code: Claude reads the drawings, and `run.py` does the deterministic steps.

## Quick start
In Claude Code, open this folder and say:
"Draft the lighting for floor 2: arch plan `plans.pdf` p37. Learn from our designed floor p71, schedule p81."
Claude follows `SKILL.md`: render -> schedule -> detect -> learn -> **you approve the rulebook** -> design ->
correct (whenever you fix something). With no designed floor, add "textbook-only".

## Time
Reading the designed floor is the slow part: about 30-45 minutes of Claude studying the drawing. The scripts take seconds.

MIT licence.

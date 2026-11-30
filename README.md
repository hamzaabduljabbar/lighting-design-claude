# autoConst-lighting-draft

A free Claude Code skill. It drafts a floor's **lighting** layout from architectural PDFs, in the style of an
engineer whose drawings you already have.

**PRELIMINARY - NOT FOR CONSTRUCTION.** A first draft for an engineer to review, not a design.

## What it does
- Learns a rulebook from one floor your engineer already designed: fixture type per room type, count per sf
  (or per foot of corridor), emergency share and exit signs. Claude reads the sheet and the scripts measure the vectors.
- The engineer approves the rulebook before anything is designed.
- Designs the target floor room by room. Owner standard wins, then the learned rules, then the textbook lumen method.
- Checks every room against a lumen-method fc, ASHRAE 90.1-2013 LPD and NFPA 101 emergency lighting (1 fc egress).
  Places exit signs and logs every conflict.
- Outputs: `room-table.xlsx`, `fixture-schedule.xlsx`, `conflicts.csv`, `design-log.md`, a marked-up PDF/PNG and an
  editable DXF in feet (blocks with TYPE/ROOM/WATTS/EMERGENCY/ID; layers E-LITE-FIXT/EMER/EXIT/TAGS,
  E-ANNO-SCHED/TITL, A-ANNO-XREF-BKGD).

## What it does not do
- No power, circuits, panel schedules, conduit or controls wiring.
- No photometric calculation. It uses the average lumen method only.
- It doesn't learn from a different engineer, and it can't guess owner rules you don't give it.

## Tested results (Union Hill, a 2-storey school; Bliss Hall, a university building)
| Test | Result |
|---|---|
| Fresh learn from 1 floor, designed the other blind (Union Hill, packaged skill, `test` run) | 26/32 rooms within ±20% on count, 25/32 on W, total W +3%, 99 vs 99 fixtures, emergency 30 vs 27 |
| Earlier hand-guided version (Union Hill) | 28/32 rooms within ±20% W |
| Same method, Bliss Hall | 9/21 rooms, total -9% |
| Textbook-only (no designed floor) | totals within 6%, but rooms poor: 0/21 and 8/32. Every engineer picks fixtures differently |
| Learned from a different engineer (Oakman) | failed, 3/11. Learn from the SAME engineer |
| Mock owner standard | totals -1% / -6%. Real owner rules are needed for accuracy |

Example run included on Union Hill floor 2 (`examples/unionhill-run/`): 100 fixtures, 5,000 W, 0.60 W/sf, 25 EM.
The earlier hand-run design had 100 fixtures, 5,004 W and 27 EM.

## Requirements
Python 3.12+, `pip install -r requirements.txt` (pymupdf, ezdxf, openpyxl). Tesseract is optional, for scanned sheets.
It runs in Claude Code: Claude reads the drawings, and `run.py` does the deterministic steps.

## Quick start
In Claude Code, open this folder and say:
"Draft the lighting for floor 2: arch plan `plans.pdf` p37. Learn from our designed floor p71, schedule p81."
Claude follows `SKILL.md`: render -> detect -> learn -> **you approve the rulebook** -> design.
With no designed floor, add "textbook-only".

MIT licence.


## Time
Reading the designed floor is the slow part: about 30-45 minutes of Claude studying the drawing. The scripts take seconds.

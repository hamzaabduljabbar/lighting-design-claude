# Read the engineer's designed lighting floor -> observations.csv + schedule.csv

You have: `work/p<N>.png` + `-tile*.png` (designed lighting floor), `work/p<N>-candidates.png/.csv/-classes.csv`
(symbol candidates by size class), and the schedule page render.

1. **Schedule first.** From the fixture schedule page write `schedule.csv`:
   `type,description,mounting,lumens,watts,length_ft,width_ft,source`. One row per type, exit signs included.
   Lumens/watts must be read from the page; if a value is not on the sheet, write it and say ASSUMED in `source`.
2. **Map size classes to types.** Look at the candidates overlay: say which class is which schedule type
   (e.g. `C2 36x18 pt = 2x4 panel`). Classes that are not fixtures (door swings, columns, tags) are ignored.
   Use type tags printed beside fixtures to split classes that share a size (LG72 vs LG48).
3. **Per room**, write one row in `observations.csv`:
   `room_id,name,room_type,area_sf,area_src,length_ft,width_ft,fixtures,emergency,exit_signs,shelter,notes`
   - `fixtures` like `LG72x8` or `LG48x3 L4x1`. Count from the drawing; use `detect --rooms` counts as a cross-check.
   - `area_sf`: lighting sheets rarely print areas. Take them from the code/life-safety plan (it usually lists every
     room's area and occupant load) or the architectural floor plan / room schedule FOR THE SAME FLOOR - pass that page
     to `render` too. `area_src` = the sheet (e.g. `G1.1 p2`). Only if no sheet gives it, measure the room with
     `run.py crop` (box in plan points / pt_per_ft) and write `est <how>`. `length_ft`/`width_ft` for corridors and walkways (needed for the per-foot rule).
   - `room_type`: short lower-case use name (`classroom`, `corridor`, `toilet`, `mechanical`...). Keep the same name
     for the same use; split a type only when the engineer clearly treats it differently (e.g. `classroom-small`).
   - `emergency` = EM fixtures in the room. **Look for emergency notes, inverter/generator/storm shelter notes and EM
     tags, not just shaded symbols.** Read the sheet notes and storm-shelter notes first (`run.py crop` on the notes
     block): if a note puts every fixture in an area on an inverter/generator/EM circuit, those fixtures are EM even
     though they are drawn unshaded - count them and say which note in `notes`. `exit_signs` = signs in that room.
   - `shelter` = Y if the room is in a storm-shelter/inverter zone (its EM is learned separately).
   - `notes`: anything that explains an odd room (storm shelter, inverter, sheet edge, partial count).
4. Report totals per type and check them against the class counts. Differences must be explained before `learn`.
Other-building insets (e.g. an existing building's restroom plan on the same sheet) may be included only if the
same engineer designed them; mark `notes` = `inset`. Use `run.py crop --box x0,y0,x1,y1` (plan points) or
`--cell r2c3` to zoom; the PNG is upright even on rotated sheets and the command prints the px -> pt mapping.
If `render` reported OCR words for the schedule page (`p<N>-ocr-words.csv`), use them to fill lumens/watts and
check them against the image.
Never invent a room you cannot see. Mark a count read at a sheet edge or under clutter in `notes`.

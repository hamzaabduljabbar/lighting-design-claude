# Read the target architectural floor -> rooms.csv + exits.csv

You have `work/p<N>.png` + tiles of the architectural floor plan, the words CSV, and (if present) a code/area plan.
Zoom with `run.py crop --pdf <set> --page <N> --box x0,y0,x1,y1 --out work` (plan points) or `--cell r2c3`.
The crop prints `x_pt = x0 + px_x/zoom`: use it to turn crop pixels into page points for room rectangles.

`rooms.csv`: `room_id,name,room_type,area_sf,area_src,x0,y0,x1,y1,ceiling_ft,egress,shelter,window_side,window_sides`
- One row per room to be lit. `room_type` must use the SAME names as the learned rulebook where the use is the same.
- `area_sf` from a code/life-safety plan or room schedule if it exists, else measured (`area_src` = `est ...`).
- `x0,y0,x1,y1` = the room's rectangle in page points of the rendered page (`p<N>.png` is 1 px = 1 pt).
  L-shaped rooms: the main rectangle; say so in `area_src`. Ceiling height from the RCP if shown, else 9.
- `shelter` = Y if the code/life-safety plan puts the room inside a storm shelter / refuge area.
  `egress` = Y for a room (not a corridor/stair) that is part of the exit path (e.g. exit through an assembly room).
  These drive the NFPA 101 procedure EM minimum.
- `window_side` = N/S/E/W: the room wall with windows, as the page is displayed (top = N). Blank for interior rooms.
  Design lays the rows the way the engineer did relative to the windows (learned); with no learned direction it
  falls back to rows parallel to the window wall and flags LOW.
- `window_sides` = EVERY wall with windows, space separated (e.g. `S E` for a corner room). `window_side` stays the
  main one. A corner room uses the learned corner rule (rows toward the main facade or the end facade).
`exits.csv`: `sign_id,type,x_pt,y_pt,room_id,reason` - from the life-safety/egress plan.
- Rule: a sign at every exit door and every stair door, and at every change of direction on the egress path
  (NFPA 101 7.10), plus the learned style (e.g. if the engineer used double-face XB signs mid-corridor or at a
  corridor tee, do the same).
- Upper floors: the code plan often draws exit symbols only on floor 1. Then exits = the stair doors on this floor
  + each corridor turn/tee toward them. Design adds a sign at any stair with none and flags it.
Use the exit types in the schedule.
Do not open the target floor's own electrical sheet - that would not be a design, it would be a copy.

# Owner lighting standard -> owner-rules.csv (+ owner-fixtures.csv)

Read the owner standard (md/pdf/text). For each room use it covers write a row in `owner-rules.csv`:
`room_type,target_fc,max_w_sf,fixture_type,em_min,source`
- `room_type` = rulebook room type or library category (`classroom, office, corridor, stair, toilet, storage,
  mechanical, electrical, ...` from `library/room-types.csv`).
- `fixture_type` only when the owner names a fixture different from the engineer's; add that type to
  `owner-fixtures.csv` (same columns as schedule.csv). If the owner gives no lumens/watts, write typical values
  and say ASSUMED in `source`.
- `em_min` = minimum emergency fixtures per room the owner requires.
- `source` = section/clause.
Things the script does not design (controls, CCT, markerboard lights, sensors) go to the user as a list in your
summary, and stay in the owner document. Do not drop them silently.

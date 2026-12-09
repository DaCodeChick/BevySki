# MacSki Timing, Scoring & Top Skiers (CONFIRMED)

Functions: `check_the_time` 0x100121f8, `TimerPStringFromTicks` 0x10018bbc,
`LocalTimerPStringFromTicks` 0x10018c64, `DiffTimerPStringFromTicks` 0x10018ec4,
`MakeTimerPStringMask` 0x1001907c, `PascalStringFramesPerSecond` 0x10018dc4,
`add_to_top_five` 0x10017e3c, `ReadTopSkiers`/`WriteTopSkiers` 0x1001781c/0x10017a98,
`EndOfRunResults` 0x10018a8c, `ShowTopSkiers` 0x10018460.

## Clock

- Base unit: **Mac tick (1/60 s)**. `elapsed` (DAT_10035620) accumulates per-frame tick deltas
  while skiing (started at 0 by `setup_slope_start`; `ResetTime` seeds the frame-delta history).
- Frame deltas come from `TickCount()` differences; a 10-sample moving average computes FPS
  (DAT_10035468/0x1003546c ring), used for (a) the physics `speedScale` and (b) the optional
  caps-lock FPS readout (vendor history confirms "Caps lock for frames per second").
- **Penalties** add directly to `elapsed`: missed/wrong-side gate = +1200 ticks (20 s),
  with buzzer (sound 0x3f9) and a 10-tick HUD flash (DAT_100355ec).
- Collision class 0x0f gives −420 ticks (time credit).
- **Time freeze**: collision class 0x0c sets DAT_100355f8 = 600 ticks; while it counts down the
  clock is paused (`elapsed` not incremented), a ticking clock sound alternates
  (sounds 0x458+{(tick/60)&1 pattern}), and when it expires sound 0x3fa plays.
- Time is displayed as `M:SS.hh` capped at 59:59.99 (masks: `59:59.99`, `=0:00.00`,
  `+9:59.99`, `-:--.--` found as code data strings 0x10034948..0x10034962).

## On-slope HUD timer states (`check_the_time`, DAT_10037da2)

Checkpoint object indices (from object count N, q = min(N/3,25)):
`c1 = N/2 − q`, `c2 = N/2`, `c3 = N/2 + q`, `c4 = N − q`.

| State | Entered when | Display |
|-------|--------------|---------|
| 0 | start | current elapsed time |
| 2 | passing c2 (mid-course) | **split**: captures time so far (DAT_1003561c), shows `±` difference vs the stored best time for this course; also shows the *rank face* image (image code 420+rank) of the top-skier you're currently beating/losing to, computed by comparing elapsed against the five stored times; window timer DAT_100355f4 = 1800 ticks |
| 1 | passing c1 or c3 (before window expires) | back to elapsed (or best time if no record) |
| 3 | c3 passed and window expired | intermediate |
| 4 | passing c4 (final quarter) | `-:--.--` mask (splits over) — or final time |

With Option held the display swaps to alternate reference values (`DAT_100380a4` gate:
whether a best time exists).

## End of run

`EndOfRunResults(reason, elapsed, splitTime)`:
- reason ≠ 0 → "bad news" dialog (run invalid, e.g. registration/demo limit).
- Otherwise `add_to_top_five(elapsed, splitTime)`:
  - Insert into 5-slot board if elapsed < worst (table at 0x10037ee4, entries 0x58 bytes).
  - New record → congratulations strings (STR# 0x212 items 1/2), rank sound 0x1f5 (501?);
    otherwise "you placed" message (item 3), sound 500.
  - Prompts the player for a name (`AnswerMeThis`, default name from TEXT resource 500/501),
    stores name (32 chars), date (`IUDateString`), the split time, and the **weather settings
    in force** (4 shorts) with the entry.
  - If placed in top five → immediately show the Top Skiers board (`top_five_skiers`).
- Not placed → show the finish time message (STR# 0x212 item 9/10, with delta vs best).

## Top-five storage format

Stored in a **'TOP5' resource (type 0x544F5035, id 1000)** inside the *course file's resource
fork* (or the MacSki preferences file for the built-in random course). Run-length compressed and
lightly obfuscated: per long `^ 0x053319AD`, per string char `^ 0xBF`, per short `^ 0xBA`.
Trailer: run count (u16 ^ 0x84) and total-time accumulator (u32 ^ 0x53319AD), both capped at
9000 runs. Entry (0x58 bytes): time (int), aux time (int), name, date string, 4 weather shorts.

The `.MPP` string (0x10034963) is the course file-type marker used when registering file types
(see CL_BuildFileTypeArray usage in course dialogs).

## FPS readout

`PascalStringFramesPerSecond` renders the moving-average FPS as a running "time-like" string
(the vendor's v1.7 change: "Frames-per-second now displays a running average"); shown when the
caps-lock preference is enabled.
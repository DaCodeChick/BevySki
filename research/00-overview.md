# MacSki v1.7 — Research Overview

Target: `MacSki v1.7` (Storm Impact, Inc., 1996), PowerPC big-endian 32-bit PEF application,
analyzed in Ghidra at image base `0x10000000`. The binary carries Metrowerks debug names
(`.debug::name`) for ~1000 functions and `.glue::` names for all Toolbox imports, which makes
behavior recovery highly reliable.

Companion evidence on disk (from the original distribution):
- `MacSki Courses/` — 38 course files + 1 stray Finder icon file (custom binary format, fully
  decoded and checksum-verified 38/38, see 02-course-format.md)
- `MacSki Color Art`, `MacSki Sounds` — external data files (0 bytes in our copy; referenced by code)
- `MacSki History v1.7` — vendor version history (secondary evidence only)

## What the game is (player view)

MacSki is a top-down-ish, vertically scrolling downhill skiing game in a single game window:

- The player sees a snowy slope scrolling upward past the skier; the skier is drawn near the top
  third of the window and steers left/right down the hill.
- **Steering is mouse-x based**: the skier turns toward the horizontal offset between the mouse
  pointer and the skier (confirmed: `human_controls` @ 0x100129b8 reads `GetMouse`, computes
  `mouse.h - skier_screen_x` into the steering variable). The mouse can also be hidden/recentered
  (`CenterMouse`, `CenterMouseCenter`).
- Holding the mouse far **above** the skier tucks the skier (speed boost, `DAT_10037d96=1`);
  holding it far **below** brakes (`DAT_10037dc0=1`). Threshold ≈ ±91 px vertical.
- Keyboard steering is fully reconfigurable (5 assignable keys, `skiing_keys` @ 0x1000c1c4):
  left, right, brake, tuck/jump, plus one more action key. Defaults live in `DAT_10035379..DAT_10035382`.
- Colliding with obstacles makes the skier fall; the player then presses a key/clicks to stand up
  (with a brief invulnerability flash). Confirmed in course help text and `game_over_man` @ 0x10015ab0.
- Courses contain scenery, hazards, and *gate objects* that implement course "types"
  (slalom, giant-slalom-like center gates, stone arches, snowman-bumping, etc.). Passing gates on
  the wrong side (or missing required ones) adds a **time penalty** and plays a buzzer.
- A run ends at the bottom of the course; the results dialog shows the time (with penalties),
  splits against checkpoints, and the **Top Skiers** board (top five times per course, stored in a
  companion file). Time display strings: `-:--.--`, `=0:00.00`, `+9:59.99`, `59:59.99`
  (timer masks in code data).
- Additional modes/features discovered: **Slopes** (skiing), **Course Editor** (full in-app course
  construction with palette, undo, copy/paste), **Images** mode (picture viewer), **Lessons**,
  **Brew's Ski Lodge** (attract/menu screen with animated lights), weather (wind/snow), sounds,
  registration flow, AppleTalk "duplicate found" guard.

## Confirmed core loop (from `main` @ 0x100003c0 and `DoGameMode` @ 0x10007c60)

```
main:
  SetUpBody; DoMacSkiStartUp; SetUpMacSkiMenus; show_menus; SetUpSerialTalk
  ShowWindow(course window); GoToBrewsSkiLodge
  (registration / info dialogs on first run)
  if no course open: OpenCourse(1)   // opens default/random course
  loop:
    if gameActive && !paused: DoGameMode()
    if Slopes mode active:  LookForSpecialKeypresses (async key polling), delay/idle
    else: wait for next event (WaitNextEvent style)
    dispatch: mouse down / key down / update / activate / Apple events / disk
```

`DoGameMode`:
- Slopes active → `DoSkiing()`
- else Editor active → `DoEditor()`
- else Images/lodge idle handling; in Brew's Ski Lodge, animates lights when idle.

`DoSkiing` @ 0x1001204c (per frame):
```
check_the_time()            // fps-scaled clock, penalties, splits, snow tick
if not fallen: human_controls()
CenterMouse()               // keep pointer centered/hidden appropriately
adjust_skier()              // physics + steering integration + trails
if animate: animate_slope()
DrawSlope(...)              // render slope, objects, skier, HUD
CheckForCollisions()        // object collisions & gate logic
game_over_man()             // fall/stand-up/end-of-run state machine
```

## Key global state (program-local, verified by use)

| Addr | Name (proposed) | Meaning |
|---|---|---|
| 0x10037db2 | skierX | skier x position in course coords (clamped 10..950) |
| 0x10035604 | skierY | distance down course; ≥100,000,000 triggers ending; ≥ course length ends run |
| 0x10037dba | skierAngle | 10..130 (0x46=70 = straight down; /10 = image sector) |
| 0x10037db4 | skierSpeed | scalar speed |
| 0x10037db6 | skiAnim | skier leg-animation frame |
| 0x10037dbc | skierImage | quantized angle*10-based image index into image table |
| 0x10037d92 | steer | steering input (mouse delta or keys) |
| 0x10037d96 | tuck | tuck flag (mouse above / space) |
| 0x10037dc0 | brake | brake flag (mouse below / key) |
| 0x10037dae | skierState | 0 skiing, 1 fallen-waiting, 2 sliding-out, 3 done |
| 0x10037de2 | fallAnim | fall/crash animation state machine (0 = none) |
| 0x10035620 | elapsed | elapsed time in 60Hz ticks incl. penalties |
| 0x10037d9a | segment | current course segment index |
| 0x1003536c | imageTable | pointer to 30-byte-per-image record table (codes 1..464) |
| 0x10034b70/b74 | segments | slope segment table (10-byte entries) + count |
| 0x10035628 | speedScale | fps-derived per-frame physics scale |

(Names are proposals; Ghidra renaming tracked in the symbol ledger as work proceeds.)

## Document map

- `01-ui-menus-dialogs.md` — windows, menus, dialogs, HUD, game modes, lessons, lodge ✅
- `02-course-format.md` — course file binary format (decoded, checksum verified) ✅
- `03-skiing-physics.md` — movement model, steering, tuck/brake, falling, jumps ✅
- `04-objects-collisions.md` — image/object table, collision classes, gates & penalties ✅
- `05-rendering.md` — slope rendering, camera, trails, snow, overview bar ✅
- `06-weather-sound.md` — wind, snow effects, lighting, sound resource map ✅
- `07-timing-scoring.md` — clock, penalties, splits, top-five board ✅
- `08-editor.md` — course editor behavior ✅
- `09-assets-unresolved.md` — asset inventory, blocked extraction, open questions ✅
- `reimplementation.md` — final consolidated Rust/Bevy specification

Default key bindings (from `reset_ski_keys` 0x1000bcdc): pause = grave/backquote (keycode 0x32),
brake/stand-up = ↓, tuck = ↑, steer right = →, steer left = ←; all five rebindable.
# MacSki UI: Windows, Menus, Dialogs, Modes & Lodge (CONFIRMED unless noted)

Functions: `main` 0x100003c0, `SetUpMacSkiMenus` 0x1000c9e0, `do_menu` 0x1000ca6c,
`DoKeypress`/`DoMouseClick` event dispatch, `StartGameMode` 0x10007d38, `NextGameModeServant`
0x100080e4, `GameModeMessage` 0x100087c8, `DrawGameModePicture` 0x100084cc,
`GoToBrewsSkiLodge` 0x1001657c, `SetUpLights`/`DoALightStep` 0x10016590/0x10016c4c,
`GeneralOptionsDialog` 0x1000ec60, `SkisDialog` 0x10015f28, `weather` 0x1001910c,
`registration` dialogs, `AnswerMeThis` prompt helper.

## Main window & chrome

- Single main window (window resource via CL_ setup; `WindowRef_10034aec`); all drawing goes to
  its port. Window content rect cached at `Rect_1003533e`.
- Cursor: custom cursors from resource fork (`crsr`/`CURS` types); hidden during play.
- Menu bar built by `_cl_set_up_menus(&DAT_10035420, 200, 0xcc, …)`: menu resources numbered
  ~0xc8.. (Apple, MacSki, File, Edit, plus context menus 0xc9/0xcb etc. are addressed by id in
  `do_menu` and `zoom_menu`). Help menu gets 9 items from STR# 0xd2 when registered
  (`DAT_1003848a == 1`). **Unresolved**: exact menu titles/items live in MENU/STR# resources;
  the resource fork parse is blocked (see 09-assets).
- Every mode refreshes menus via `show_menus` (enable/disable per mode).

## `do_menu` dispatch (menu id 0xc9 = primary MacSki menu; item numbers confirmed)

| Item | Action |
|------|--------|
| 1 | New course (EditorSuperReset path) |
| 2 | Open course (file dialog → `OpenCourse`) |
| 4 | Save course |
| 5 | Save course as |
| 6 | Revert course |
| 8 | Toggle editor (`IsEditorActive` → `TurnEditorOff` … else `TurnEditorOn(0)`; ends images/lessons/slopes first) |
| 10 | Toggle info display (set_info/get_info) |
| 11 (0xb) | Course overview dialog |
| 12 (0xc) | Top five skiers board |
| 14 | Technical support dialog |
| 16 (0x10) | MacSki info dialog |
| 17 (0x11) | MacSki registration dialog |
| 19 (0x13) | Quit |

A second menu region (offset menu, id base `SHORT_10035418` set from registration data at setup;
relative id −0x406a) dispatches: info dialog, technical support, and **lesson selection**
(`TurnOnOrOffLesson(item−1)` — lessons 1..9).

Other menus: File menu also handles course Open/Print via Apple events (`kAEOpenDocuments`,
`kAEPrintDocument` handled in the event loop — confirmed in main). Skis dialog reachable from
menu item 4 and from a hidden function (secret menu path, HYPOTHESIS: Option-click).

## Key defaults (`reset_ski_keys` 0x1000bcdc) — Mac key codes + chars

| Action | Key code | Char | Key |
|--------|----------|------|-----|
| pause/back (`0x10035379`) | 0x32 | 0x60 | **`** (grave) |
| brake / stand-up (`0x1003537b`) | 0x7d | 0x1f | **↓** |
| tuck (`0x1003537d` region) | 0x7e | 0x1e | **↑** |
| steer right (`0x1003537f`) | 0x7c | 0x1d | **→** |
| steer left (`0x10035381`) | 0x7b | 0x1c | **←** |

Rebindable via a keys dialog (values written to 0x10035379..82 and saved in preferences).
ESC also pauses; clicking also unpauses and simulates the brake key (stand up).

## Game modes & attract loop

- `StartGameMode(mode, duration)`: sets mode in `0x100351cc`, auto-advance deadline
  `0x100351c8 = TickCount + duration`, tears down images/lessons/editor overlays, draws the
  mode's PICT, shows menus.
- Modes 2..9 each draw PICT resource `mode + 0x1f41` (8002..8009), color or B&W per display
  setting, plus a small overlay strip resource `mode + 0x1f73` for some modes; slide-in animation
  for modes 3/5/7/9 (quarter-window width scroll rect).
- **Mode 2 = Brew's Ski Lodge** (`GoToBrewsSkiLodge` → `StartGameMode(2, 26000)`): the attract
  screen after ~7.2 min idle, and the launch screen. Draws PICT 8002 centered, then animates
  **19 string lights** (`SetUpLights` fixed positions; `DoALightStep` random blink patterns:
  chase, twinkle, sweep, all-on, all-off, randomized; step cadence gated by TickCount ~200 ms
  bursts with `CL_WaitFor(1)` between bulbs).
- `NextGameModeServant(start, wrapped, dur)` cycles mode 2→9→(wrap to start) — the attract
  sequence advancing through the shipped lesson/intro pictures; `DoGameMode` calls it when the
  deadline passes while idle in the lodge.
- Status line (`GameModeMessage`): bottom-center, Chicago 9 bold (TextFont 3, size 9, face bold),
  string from STR# 0x23a: 1=lodge, 2=lesson, 3=editor, 4=images, 8=slopes.

## Lessons

- Lessons 1..9 toggled via menu (`TurnOnOrOffLesson`), each lesson = scripted slope run
  (Images mode + guidance strings). `QuickEndImages`/`QuickEndLessons` tear down; lessons count
  toward the demo/registration limits (PROBABLE).

## Dialogs

- **Skis dialog** (`SkisDialog` 0x10015f28): 3×3 grid of ski combinations (two radio groups of 3:
  `0x10037dfe` rows, `0x10037e00` columns), each cell shows a picture; description text assembled
  from STR# 0x208 (3 strings + template item 4). Choosing a cell calls `ski_settings` which
  derives physics: top speed, steering divisor, gravity drive, friction (see 03). Cancel reverts.
- **General options** (`GeneralOptionsDialog` 0x1000ec60): 7 settings — timer position (4 radio,
  default 4 = bottom-right), plus checkboxes: sound-related, FPS display, window animation,
  inverted something. `AreGeneralOptionsNormal` gates a "Reset" button; defaults:
  5436=1, 544a=1, 5440=0, 5442=4, 5448=0, 5446=0, 5444=1.
- **Sound options**: master on/off (`SHORT_10035438`), multiple-sounds capability auto-detected
  (`CL_IsMultipleSoundsCapableOnThisMachine`), sound variants (0x1003543c: variant 3 = random
  pick among 3 landing sounds), 0x1003543e variant toggle. Defaults all 0.
- **Weather** dialog: see 06.
- **Name prompt** (`AnswerMeThis`): editable text field dialog used for top-five entries and
  registration; default name from TEXT resource 500/501.
- **Registration / info**: `MacSkiRegistrationDialog` + info dialog; registration stores a name +
  code (DAT_1003848a flag gates help-menu items and `SHORT_10035418` lesson-menu offset).
  Demo/limited behavior: `ExtraCheckRegistration`-adjacent counters (`DAT_10034e86/88/89`) limit
  unregistered use (PROBABLE: run count / time limit; exact thresholds not traced).
- Course dialogs (open/save) are standard file dialogs with course file type (`.MPP` marker
  string 0x10034963) and Apple-event handling (open/print/revert messages processed in main loop).

## Ski settings formulas (`ski_settings` 0x10016330) — equipment physics

With `R = 0x10037dfe` (0..2), `C = 0x10037e00` (0..2), `steep = course int SHORT_10034b80`,
`snow = SHORT_100380d4` (13..16):

```
steerDivisor = ((5 − R) + C) × 3            // 9..21; bigger = lazier steering
equipSum     = C + R + 1                     // 1..5
gravityDrive = steep×3 + snow×2 + equipSum   // base drive speed into skier_vector
speedCap     = ((C + 3) − R) × 135 + 90      // 225..765
glideBoost   = equipSum × 25 + 45            // added at leg-anim frame 5 (glide kick)
friction     = (5 − equipSum) × 12 + 15       // passive resistance
```

So "fast" skis (low R, high C) trade steering sharpness for a high cap; powder snow (higher snow
setting) increases drive. These are the exact per-equipment numbers for the reimplementation.
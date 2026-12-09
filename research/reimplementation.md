# MacSki Reimplementation Specification (Rust / Bevy)

**Audience:** a Rust/Bevy developer who has never played MacSki. Everything below was recovered
from static analysis of `MacSki v1.7` (Storm Impact, 1996); addresses are cited per detail in the
companion docs `01`–`09` in this folder. This file is the single actionable spec: read it first,
dip into the numbered docs for evidence.

---

## 1. The game in one paragraph

MacSki is a single-window, vertically-scrolling downhill ski game. You ski down an endless-ish
course (typically 10k–100k course-units long) populated with trees, rocks, moguls, jumps, gates,
snowmen and other objects. Steering is **mouse-position based** (the skier turns toward your
cursor); holding the cursor high tucks you (speed), low brakes. Hitting objects at speed makes
you tumble and fall; you press a key (or click) to stand up. Courses are timed: mid-course splits
compare you against the stored **Top Five** times for that course, gate misses add 20-second
penalties, and finishing inserts you into the local high-score board. Around the core loop sit a
full **course editor**, a **weather** system (snow density, wind gusts, light/shadow overlays),
**lessons**, an attract-mode **Brew's Ski Lodge** screen with animated string lights, and 38
shipped course files in a custom binary format.

## 2. Fixed constants (all CONFIRMED)

| Constant | Value | Where |
|---|---|---|
| Tick rate | 60 Hz (`TickCount` based) | timing |
| Course width | 0..999 course units; skier clamped 10..950 | physics |
| Screen X scale | `screenX = courseX / 2` | rendering |
| Skier screen anchor | 20 px from window top (`0x14`) | rendering |
| Default angle | 70 ("straight down"); range 10..130 | physics |
| Angle→pose | `pose = angle / 10` (1..13), mirror at 7 | physics |
| Direction table | dx factors by sector: 1:1.0, 2:0.85, 3:0.75, 4:0.62, 5:0.56, 6:0.32, 7:0; `dy = speed − dx`; positions advance `component >> 4` per frame | `skier_vector` 0x10013ed8 |
| Mouse tuck/brake threshold | ±91 px vertical (0x5a/0x5b) | `human_controls` 0x100129b8 |
| Mouse steering box | ±100 px × ±20 px around skier, pointer re-centered | `CenterMouse` |
| Keyboard steering value | ±262 (0x106) | `human_controls` |
| Edge scrub | angle <20 or >120 → `speed −= 7`/frame | `adjust_skier` 0x10012c60 |
| Hard-turn tumble trigger | 3-frame steer-sum > 330 and speed > 250 | `adjust_skier` |
| Fall speed clamp | `speed >>= 2`, cap 75 (0x4b) | `skier_fall_down` 0x100156cc |
| Gate miss penalty | +1200 ticks (20 s) + buzzer sound 1017 | `JustPassedObject` 0x100019b4 |
| Time freeze credit | −420 ticks; freeze duration 600 ticks | collision class 0x0c/0x0f |
| Time display cap | 59:59.99 (M:SS.hh) | `TimerPStringFromTicks` |
| Trail history | 200 segments × 12 B (2 ski tracks × 2 pts), ~6.7 s | `draw_ski_trails` |
| Object window | keep objects within skierY + viewportH + 140 | `Advance_end_shape` |
| Default ski keys | grave=pause, ↓=brake/stand, ↑=tuck, ←/→=steer | `reset_ski_keys` |
| FPS-normalization | `speedScale` from 10-sample moving-average FPS; all increments multiplied by it | `check_the_time` |

### Ski equipment (3×3 grid, `ski_settings` 0x10016330)

`R` = row 0..2, `C` = column 0..2, `steep` = course steepness int, `snow` = 13..16:

```
steerDivisor = ((5 − R) + C) × 3           // 9..21   (angle += steer/divisor)
equipSum     = C + R + 1                    // 1..5
gravityDrive = steep×3 + snow×2 + equipSum  // base forward drive
speedCap     = ((C + 3) − R) × 135 + 90     // 225..765
glideBoost   = equipSum × 25 + 45           // pulse at leg-anim frame 5
friction     = (5 − equipSum) × 12 + 15     // per-frame passive drag
```

### Weather / wind (06)

- Snow: screen-space pattern scroll; density 13..16 rows/frame + crosswind 17..20 cols/frame.
- Lighting: two QuickDraw pattern overlays (PenMode patCopy / invert) toggled by settings 21..24 /
  25..29.
- Gusts: when idle, `rand(50) ≤ gustChance` starts a gust of `rand(gustChance)` ticks; per tick
  `dx += windX·20·gustTicks`, `dy += windY·20·gustTicks` (dy clamped ≥ 0). Wind vector rerolled
  per run.

## 3. Core loop (Bevy mapping)

```rust
// 60 Hz fixed timestep; every original per-frame increment is × speedScale
struct Skier { x: i16, y: i32, angle: i16 /*10..130*/, speed: i16,
               state: SkierState /* Skiing, Fallen, SlidingOut, Finished */,
               fall_anim: u8, tuck: bool, brake: bool, steer: i16 }

fn ski_step(&mut self, input: Input, w: &World) {
    // 1. input: mouse steering (pointer box ±100×±20 around skier screen pos),
    //    tuck if pointer >91px above, brake if >91px below; or keys ±262
    // 2. tumble check: 3-frame steer-sum > 330 && speed > 250
    // 3. angle += steer / steerDivisor; clamp 10..130
    // 4. speed += skier_vector(speed).dy − 2  (gravity drive)
    //    + tuck boost / −friction / edge scrub(−7 beyond 20..120) / brake +2
    //    clamp 0..speedCap
    // 5. (dx,dy) = skier_vector(speed); apply wind gust; x += dx>>4 (clamp 10..950),
    //    y += dy>>4
    // 6. advance object window; append trail points if moved
    // 7. swept collision 1-px substeps against objects in window (see §5)
    // 8. clock: elapsed += frame_ticks unless frozen; penalties add directly
}
```

Frame order (mirrors `DoSkiing`): input → physics → camera/scroll → render visible objects
(Y-sorted) → collisions → run-state machine.

**Run state machine:** READY (press tuck/any to start; timer starts) → SKIING → on hard hit
FALLEN (tumble anim ~17 frames, then wait; ↓/click stands up, brief grace) → on course end
SLIDING OUT (decelerate, angle wobble, speed<11 → FINISHED) → results dialog → lodge.

## 4. Course format (02 — fully decoded, checksum-verified)

Every 16-bit int: bytes XOR `0xBA`, big-endian signed. Strings: bytes XOR `0x5B`, NUL-terminated,
Mac Roman, ≤254. Checksum: 16-bit accumulator init `0x7011`; XOR each decoded int (u16) and each
decoded char (sign-extended & 0xFFFF); trailing 2 raw bytes must equal it. Reference decoder:
`evidence/decode_course.py`; all 38 shipped courses verify (checksum rule re-verified this session).

```
i16 magic (validate 100..=159; shipped files use 150)
str title, str description, str author, str hint
i16 ×5, i32 (two i16s), i16 ×6
i32 startX (default 475), i32 startY
i16 ×6 (discarded; field#9 = steepness used by physics; others legacy)
u16 objectCount (clamp 0..3600)
  objectCount × { i16 x, i16 imageCode, i32 y }
u16 checksum
```

- Objects are stored **Y-sorted** after load. Course kinds: 0 normal, 1 = "Algorithmia" random
  course (object list ignored; generator below).
- **Random course generator** (08): 300 objects; `y=100`; per object `x=rand(950)`,
  `code=200+rand(143)`, anchored by image y-offset, `y_next += rand(100)`; regenerate per run
  unless the user edited it.

## 5. Objects, images & collisions (04/05)

- **Image table**: 30-byte records, code 1..464; fields: bbox 4×i16 (top,left,bottom,right),
  hot-spot i8 (+8), anchors i8 (+0xc, +0x11), **behavior class u8 (+0x1b)**, pixel handles.
  Load from encrypted+packed `'wrms'` id 999/1000 (see §8 assets) — or substitute your own sprite
  atlas keyed by the same codes.
- **Behavior classes** (evidence: `JustPassedObject` 0x100019b4 + `adjust_skier` switch):
  0 hard-fall obstacle, 2 bump (halve speed), 3 soft spray (stumble), 0x0a wall (bounce/clamp),
  0x0b speed pad (speed := cap), 0x0c time freeze (600 ticks paused), 0x0e knockable (moves),
  0x0f time credit (−420), 0x11..0x1d gate family, 0x14 snowman (falls over), 0x1e..0x20 movers
  (horizontal drift −8/+4/+3 per class in `animate_slope` 0x100154d4).
- **Collision**: swept test — march the skier 1 px at a time from prev to new position, testing
  the object's bounding rect (anti-tunneling). On hit: dispatch by class → fall / bump / spray /
  gate logic.
- **Gates**: per course "gate type" 0..6 rules; passing a gate on the wrong side or skipping a
  required gate → +1200 ticks, buzzer, alternating-side bookkeeping.

## 6. Timing, scoring, Top Five (07)

- Elapsed = Σ frame ticks + penalties − credits; freeze pauses accumulation.
- Splits at object indices `N/2−q, N/2, N/2+q, N−q` with `q = min(N/3, 25)`; at the mid split
  show `±` delta vs the best stored time and the portrait (image 420+rank) of the top-skier you
  are currently relative to.
- **Top Five board**: 5 slots per course, stored in a `'TOP5'` (0x544F5035, id 1000) resource in
  the *course file's resource fork* (packed + obfuscated: longs ^0x053319AD, chars ^0xBF,
  shorts ^0xBA; entry 88 B: time, aux time, name[32], date, 4 weather shorts; trailer: run count
  ^0x84, total ^0x53319AD). New entries prompt for a name (default TEXT 500/501).
  For the reimplementation: a JSON/ron file per course is fine — keep the fields.

## 7. UI / modes / editor / lodge (01/08)

- **Menus**: New/Open/Save/SaveAs/Revert course, toggle editor, course overview, top skiers,
  info/registration/tech-support, quit. Help menu = 9 strings (STR# 0xd2).
- **HUD**: timer box 0x5b×0x1e px, position option 1..4 (default bottom-right,
  left/right × top/bottom); secondary split line above/below it.
- **Course overview**: modal map, real sprites scaled ⅓, vertical chunks of 30,000 units,
  scrollbar pan; live skier position marker.
- **Editor**: direct editing of the live object array (backup/restore for revert). Palette strip
  of image codes (142 normal / 145 with Option), click-to-place, drag to move, Option-drag to
  duplicate, double-click object = pick its image, arrows nudge 1 px, Space place at cursor,
  Delete/Backspace remove, PgUp/PgDn palette scroll (±150), arrows ±6, edge auto-scroll, X/Y/
  palette scrollbars with course-length scaling (courseLen/30000+1 beyond 30k), undo + clipboard
  scrap (⌘X/C/V), New resets viewport to X=(980−w)/2, Y=0.
- **Brew's Ski Lodge** (attract/idle): centered picture (PICT 8002) with **19 fixed-position
  string lights** running 10 randomized blink patterns (chase/twinkle/sweep/full), step cadence
  ~200 ms bursts; after ~7.2 min idle cycles through modes 2..9 (lesson/intro PICTs 8002..8009,
  odd modes slide in from a side).
- **Status line**: bottom-center Chicago 9 bold, one of 5 strings per mode (lodge/lesson/editor/
  images/slopes).
- **Lessons**: 9 scripted guided runs (menu items 1..9). Script format unresolved (09).
- **Weather dialog**: 4 radio groups (snow 13..16, cross-snow 17..20, shade A 25..29, shade B
  21..24) + gust settings; per-course persistence; saved with each top-five entry.

## 8. Asset pipeline

1. **Courses**: parse with the verified decoder (§4) → ship as data; write a saver honoring the
   checksum. 38 samples in `MacSki Courses/` (plus one stray Finder `Icon` file to ignore) +
   `evidence/courses_decoded.txt` (object-code census). All 38 checksum-verify with
   `evidence/decode_course.py`.
2. **Sprites/sounds/PICTs**: blocked in this analysis copy (encrypted `'wrms'`/snd resources;
   resource fork is Storm-packed; see 09 for the extraction plan). Plan B (recommended): run
   MacSki under Basilisk II/SheepShaver once, dump the image table + sounds, or redraw assets in
   the same *slots* (codes 1..464, sound ids 1000..1026/1100..1117) so behavior maps 1:1.
   `MacSki Color Art`/`MacSki Sounds` files are 0 bytes in our copy.
3. **Fonts**: original NFNT (Chicago family); substitute a modern bitmap-Chicago.
4. **Patterns**: 1×1/8×8 QuickDraw patterns for snow/trails/lighting — replace with shader noise;
   trail rendering = two polylines from the 200-segment ring, alternating tone.

## 9. Suggested build order (milestones)

1. **Scrolling slope + skier physics** (§2/§3) with placeholder sprites; mouse steering feel is
   the acceptance test (angle/steer/table exact).
2. **Course loader** (§4) + object rendering + swept collisions (§5); play a shipped course.
3. **Falls/tumbles/state machine**, trails, sounds hooks.
4. **Timing + gates + Top Five** (§6); results dialog.
5. **Editor** (§7) with save/load round-trip (checksum).
6. **Weather + lodge attract + overview**; polish.

## 10. Fidelity notes & known gaps

- All numbers above are exact from the binary; "feel" differences will come only from frame
  pacing (original is 60 Hz tick-based with fps normalization) and asset differences.
- Unresolved (09): sprite pixels, lesson scripting, registration limits, two unused course ints,
  some cosmetic strings. None block milestones 1–6.
- Do not "fix" the dy = speed − dx approximation or the hand-tuned sector table — they are the
  original's physics, verified by address.
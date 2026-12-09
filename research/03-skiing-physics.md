# MacSki Skiing Physics & Control (CONFIRMED from disassembly)

Primary functions: `DoSkiing` 0x1001204c, `human_controls` 0x100129b8, `adjust_skier` 0x10012c60,
`skier_vector` 0x10013ed8, `skier_fall_down` 0x100156cc, `game_over_man` 0x10015ab0,
`setup_slope_start` 0x10011654, `check_the_time` 0x100121f8, `recalculate_slope_position` 0x10011c44.

All physics run **per frame** and are scaled by an FPS-derived factor so behavior approximates
60 Hz on any machine (confirmed in `check_the_time`: a moving-average FPS is computed and the
global `speedScale` FLOAT_10035628 is derived from it; constants at 0x100344d0..0x100344e8).

## Coordinate system

- Course space: X ≈ 0..999 (skier clamped 10..950 in physics; wall clamps 10..950),
  Y = distance down the course, increasing. Start Y from course file (usually 0).
- Screen space: horizontal is **half-scale**: `screenX = courseX/2` for the skier
  (`sVar13 = skierX >> 1` in `DrawSlope`), objects drawn at `objX − skierX/2`;
  vertically 1:1 with the camera locked so the skier sits at screen y ≈ 20 px from the top
  (`screenY = objY − (skierY − 0x14)`; skier drawn at fixed `y = 0x14 + imgOffY`).
- Skier angle: 10..130 degrees-ish integer, **70 = straight down** (default 0x46).
  Angle/10 (1..13) selects the 13 skier sprite poses and mirrors around 7.

## Input (`human_controls`)

- **Mouse steering (default)**: `steer = mouseGlobalX − skierScreenX` (pixels). Sensitivity is
  reduced at low `speedScale` via a linear ramp (constant DOUBLE_100344b8).
  - Mouse more than **91 px above** the skier → `tuck = 1` (crouch for speed).
  - Mouse more than **91 px below** → `brake = 1` (snowplough brake).
  - The pointer is kept inside a ±100 px × ±20 px box around the skier
    (`SetUpSki` sets the box; `CenterMouse` clamps it each frame), so steering is relative.
- **Keyboard steering** (alternative mode; keys configurable, `skiing_keys`):
  - Left key → steer = −262 (0x106), Right key → +262, scaled down at high speedScale.
  - Brake key → brake; Tuck key or **Space** → tuck.
- Mouse clicks and most keys are also "get up" inputs while fallen (see below).

## Per-frame integration (`adjust_skier`)

Order of operations (simplified pseudocode from the decompilation):

```
prevX = skierX; prevY = skierY; prevAngle = angle
if state == FALLEN_SLIDE (dae==2):
    // sliding out after finish
    if speed > 0 and not tumbling:
        angle += turnRate * speedScale        (bounded animation, see below)
        if angle goes out of [70..129]: angle wraps toward clamp
        speed -= slopeTurn * speedScale
        if speed > 250: play skid sound, spawn snow spray (random 1..5 or 5..8)
else if not tumbling (fallAnim==0):
    // 3-sample turn-rate detector
    rate = recent[0]+recent[1]+recent[2]      // shift register of steer deltas
    recent = [recent[1], recent[2], ...]
    if |rate| > 330 and speed > 250:          // hard turn at speed → tumble risk
        reset turn register; spawn snow spray; possibly play crash-prep sound
    angle += steer / slopeDivisor             // slopeDivisor from course slope data
    if boostTimer: speed -= boostDecay; spray=9
    if flagX: flagY += ...
// angle clamp: 10..130; quantized image angle = (angle/10)*10
if legAnim==5 and animating: speed += jumpBoost
if state != READY(1):
    (dx,dy) = skier_vector(speed*cos...)      // see below
    if state != FALLEN_SLIDE or dy < slopeY:  speed += dy − 2      // gravity along slope
    if braking: speed += 2
if quantizedAngle < 20 or > 120: speed −= 7   // steep edge angles scrub speed
if tuck and state==SKIING:
    speed += tuckBoost; tuckBoost decays (DOUBLE_10034498 * speedScale per frame)
speed = clamp(speed, 0, speedLimit DAT_10037dfa)
// leg animation: when speed < 381: anim frame advances cyclically 0..6
//                 381..511: +7 ; >=511: +8  (faster stride at speed)
// fallen-slide adds to X; normal: (dx,dy) applied below
if not tumbling:
    (dx,dy) = skier_vector(speed)             // decompose speed by angle
    if state != READY: (dx,dy) = WindChill(dx,dy)   // wind pushes skier
    skierX += dx >> 4                          // 16-bit fixed point: /16
    clamp X to [10,950] with speed reset at walls (× DOUBLE_10034488)
    skierY += dy >> 4
    if skierY > 100_000_000: turn_on_ending_sequence()
    advance object window index (d9a) past objects more than 0x8c above skier
    if position or angle changed: add_ski_trails(prevX,prevY,prevAngle → X,Y,angle)
```

### Direction decomposition (`skier_vector`)

Angle sector `s = angle/10` (1..13); mirror `s>7 → 14−s`; sign flipped for s ≤ 7 (left half):

| sector | dx (horizontal component) | dy (vertical) |
|-------|---------------------------|----------------|
| 7 (angle 70) | 0 | speed |
| 6 / 8 | ∓ 0.32·speed | speed − dx |
| 5 / 9 | ∓ 0.56·speed | … |
| 4 / 10 | ∓ 0.62·speed | … |
| 3 / 11 | ∓ 0.75·speed | … |
| 2 / 12 | ∓ 0.85·speed | … |
| 1 / 13 | ∓ speed | 0 |

Coefficients are exact doubles at 0x10034460..0x10034480 (read from the packed data segment):
**c6 = 0.32, c5 = 0.56, c4 = 0.62, c3 = 0.75, c2 = 0.85, c1 = 1.0** — a hand-tuned table, not
trigonometric. dy is computed as `speed − dx` (an approximation, not exact trig). Sign: sectors
1..7 give negative dx (left), 8..13 positive (right). **Net effect**: turning costs forward
progress; sideways movement is lateral only.

### Steering response

`angle += steer / slopeDivisor` where `slopeDivisor` (`DAT_10037df8`) comes from the **ski
equipment selection** — `ski_settings` 0x10016330: `slopeDivisor = ((5 − R) + C) × 3`, R/C are the
two 3-level ski-dialog axes (see 01/03-equipment). Bigger divisor = lazier steering. Combined with the ±950 wall clamp and the
angle scrub at extremes, this yields the characteristic "arc at the edge of the screen" feel.

### Tuck & brake

- Tuck adds `tuckBoost` (DAT_10037dea) to speed once per frame while held; the boost decays by
  `k · speedScale` per frame and clamps at 0. Tuck is therefore a *sustained acceleration*,
  capped by `speedLimit` (DAT_10037dfa, set per course/objects — collision type 0x0b sets
  speed directly to the limit: a **speed pad**).
- Brake adds +2/frame (weak) but the main braking effect comes from collision type 2 objects
  (speed halved) and from steep-angle scrub (−7/frame beyond ±50° from straight).

## Falling, tumbling, standing up

State machine `skierState` (DAT_10037dae): `0=SKIING, 1=READY/FALLEN (waiting for input),
2=SLIDING OUT (post-finish), 3=FINISHED`.

- Hard collision → `skier_fall_down(1,...)`: speed >>= 2 (≤75), skier nudged back up-slope
  (`y = collisionY − speed`), `recalculate_slope_position()`, fall animation `fallAnim=1`
  (or 7 if speed < 250), crash sound 0x452; trails gap.
- While `fallAnim != 0` (`adjust_skier`): angle tumbles toward a target (165°/181°/149° chosen
  by impact angle), speed decays exponentially (constant DOUBLE_10034490), landing sounds play
  (0x451/0x450/0x3fb.. variants), a snow-spray particle sequence runs, and after the animation
  completes (`fallAnim` wraps past 16) the skier's angle snaps to 40°/100°/70° depending on the
  fall direction, `fallAnim=0`, and the state becomes FALLEN (`dae=1`).
- **Fallen state**: world keeps rendering; press brake key (or click — handled via
  `DoSlopeKeypress`/`DoSlopeClick`) → stand up: `dae=0`, and a **grace/flash period** begins
  (`DAT_100355e8 = TickCount + 1680` ticks = 28 s worth of ticks, but the flash logic in
  `game_over_man` re-arms `OffSlopes` only after it expires — effectively brief invulnerability
  is governed by `DAT_10034b38` object flags instead; see 04).
- Soft collisions (type 3, spray) can put the skier into `dcc=1` "stumble" mode: speed retained,
  ski trails gapped, stumble animation counter runs (`d55f0` ticks, up/down sequence capped at 7).
- **Dog easter egg**: after the 6th+ fall (`de6 ≥ 5`), `skier_fall_down` sets `dde=1` and a dog
  runs across the screen during the next fall animation (`wheres_the_dog` @ 0x100150e8 supplies
  animated image codes from a table at 0x100347d4; dog screen-x animated in `adjust_skier`'s
  fallAnim==0xb branch; barking sounds 0x44c/0x44d..).

## Run start & end

- `setup_slope_start`: resets all state; skier at (startX from file, startY); angle 70;
  **state = 1 (READY)** — the run begins when the player presses the "up" input;
  grace timer `DAT_100355e8 = TickCount + 0x690`.
- Checkpoint object indices computed from object count N:
  `q = min(N/3, 25)`; split-2 at `N/2 − q`, mid at `N/2`, split-3 at `N/2 + q`, final at `N − q`.
- Reaching the course end (skierY ≥ end Y computed from the last object, or Y ≥ 100,000,000)
  → `turn_on_ending_sequence`: state=2, finish sound 0x3f7. Skier slides out (decelerating,
  angle wobble), then state=3 → `EndOfRunResults(time, penalties...)` (see 07), then back to
  the lodge (`OffSlopes`).
- `OffSlopes`: returns to Brew's Ski Lodge unless in lesson/image mode; increments run counter;
  unregistered copies get periodic registration/info dialogs (demo limiting, see 01).
# MacSki Weather, Wind, Snow & Lighting Effects (CONFIRMED)

Functions: `weather` (dialog) 0x1001910c, `weather_settings` 0x100197cc, `ResetWeather` 0x100196a4,
`IsWeatherNormal` 0x10019758, `set_wind` 0x100198b8, `WindChill` 0x10019998,
`snow_effect` 0x10019c7c, `rotate_snow_down` 0x10019be0, `rotate_snow_across` 0x10019c2c,
`lighting_effect` 0x10019af4. Consumed from `check_the_time` (animation tick), `adjust_skier`
(wind), `DrawSlope`/`draw_ski_trails` (lighting).

## Weather settings (player-configurable per course run)

The Weather dialog (`weather`) exposes four radio groups; values are stored in shorts:

| Global | Meaning | Observed value range |
|--------|---------|----------------------|
| SHORT_100380d4 | falling-snow density (vertical snow) | 13..16 (0x0d..0x10) |
| SHORT_100380d6 | cross-blowing snow amount | 17..20 (0x11..0x14) |
| SHORT_100380d8 | shading/lighting overlay A | 25..29 (0x19..0x1d) |
| SHORT_100380da | shading/lighting overlay B | 21..24 (0x15..0x18) |

Gust parameters (wind chance/strength) live near SHORT_100380b0..ba.
"Normal" = the default combination (`IsWeatherNormal`); a Reset button restores defaults.
The chosen weather is **saved with each top-five time** (see 07).

## Snow rendering

Every animation tick (every ~7 ticks while skiing, `check_the_time` → `snow_effect`):

- `rotate_snow_down` × (snow density value): shifts the snow QuickDraw pattern origin downward —
  the classic "rotating pattern" snowfall.
- `rotate_snow_across` × (cross amount): same, horizontally (wind-blown snow).

The snow is a screen-space pattern overlay (Pattern resources; GetIndPattern IDs 1000+), not
world-space particles.

## Lighting/shadow overlays

`lighting_effect(rect)` is applied to every freshly drawn sprite/trail rect when either shading
setting ≠ 0:

- overlay A (SHORT_100380d8 ≠ 0): `PenMode 0x0b` (patCopy-ish) with Pattern_100380cc over the rect;
- overlay B (SHORT_100380da ≠ 0): `PenMode 9` (highlight/invert) with Pattern_100380c4.

These produce dappled light/shadow bands moving over the slope as the pattern offsets rotate.

## Wind (gusts) — `set_wind` + `WindChill`

Per course run, `set_wind` picks a wind vector:

```
base = (rand(0..10) − C1) / C2          // signed strength, constants 0x10034508..0x10034518
windX = C3 − base                        // horizontal component
if rand(2)==0: windX *= C4               // 50%: halve/sign variants (C4 = 0x10034510)
if rand(2)==0: windY-ish *= C4
```

`WindChill(dx, dy)` applies gusts to the skier's per-frame velocity decomposition:

```
if gustTimer <= 0:
    if rand(50) <= gustChance: gustTimer = rand(gustChance)   // start a gust
else:
    dx += windX * (gustTimer * 20)
    dy += windY * (gustTimer * 20)
    dy = max(dy, 0)              // gusts never slow you below zero forward push
    gustTimer -= 1
```

So wind arrives as random short **gusts** whose push ramps with the remaining gust ticks —
producing the "burr of wind" feel; between gusts there is no effect. Wind is re-rolled per run
(`setup_slope_start` → via `set_wind` in `SetupDefaultCourse`/course open paths).

## Sound system

- Sounds are **'snd '-family resources**, loaded packed and inflated by the Storm CL library
  (`CL_LoadResourceSounds(start, end)`), preloaded per slope entry (`LoadAllSounds` 0x100091f0).
- Two ranges:
  - **1000..1026 (0x3e8..0x402)** — always loaded: game-event sounds. Known uses:
    0x3f7 (1015) ending sequence, 0x3f9 (1017) gate-miss buzzer, 0x3fa (1018) time-freeze
    expiry, 0x458-ish ticking clock variant (see 07).
  - **1100..1117 (0x44c..0x45d)** — loaded only when sound effects enabled
    (`SHORT_10035438 == 0`): ski/crash effects; 0x454+rand(4) = random slope-start whoosh,
    crash sounds 0x454..0x457 + rand, landing sounds picked by variant setting
    (0x1003543c == 3 → random of 3).
- Playback: `PlayASound(id, priority)` / `MacSkiPlaySoundResource(id, n)` wrap
  `CL_PlaySoundResource`; ids > 1099 are suppressed when effects are off. Crash sounds
  (0x45c/0x45d) get a 300 ms forced timeout (`CL_SetSoundTimeOutByReference`) so overlapping
  crashes don't stack.
- `CL_IsMuted()` (system sound on/off) gates all loading.
- Sound options (defaults 0): master effects on/off, multiple-sounds capability (auto-detected),
  landing-sound variant.
- All sounds stopped on leaving slopes (`CL_EndAllSound`) and before results (`SimpleWaitUntilAll-
  SoundsAreStopped` in `game_over_man` state 3).

## Interaction summary

- Weather affects only presentation (snow patterns, shading) **plus** the gust system's
  velocity perturbations; it never changes course geometry.
- Weather choices persist per course (saved in preferences/top-five entries).
- Sound is independent of weather; both are per-machine preferences except weather.

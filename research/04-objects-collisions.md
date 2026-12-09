# MacSki Objects, Image Table, Collisions & Gates (CONFIRMED)

Primary functions: `CheckForCollisions` 0x10001434, `DoObjectCollision` 0x1001c84,
`JustPassedObject` 0x100019b4, `SetUpCollisions` 0x10001304, `InsertImageIntoCourse` 0x10009944,
`animate_slope` 0x100154d4, `ReadImageDataAndImages` 0x1000ab38.

## The image table

All drawable/collidable things are **images** in one table (`DAT_1003536c`, a pointer to a
decompressed handle). Loaded by `ReadImageDataAndImages` @ 0x1000ab38:

```
h = GetResource('wrms', mode + 999)      // 'wrms' resource, id 999+graphicsMode
CL_EncryptHandle(h, key DAT_10038a28)    // stored encrypted in the fork (anti-rip)
CL_StandardUnpack(h)                     // run-length decompressed in memory
imageTable = *h
```

The skier itself is an image: its image index is derived from its angle
(`skierImage = (angle/10)*10`, i.e. indices 10..130). Course objects use image codes ~200..349
in shipped courses; the table supports 1..464 (clamped in `InsertImageIntoCourse`, default 290).
Other index ranges are used for HUD bits (e.g. 0x1a4+rank = 420+rank "top skier" face pictures).

**Image record: 30 (0x1e) bytes.** Verified field uses:

| Offset | Size | Meaning (verified by use) |
|--------|------|---------------------------|
| +0x00 | short | top-Y bound relative to object anchor (used: `img[2]-img[0]` height) |
| +0x02 | short | bottom-Y bound / used in height |
| +0x04 | short | left bound part (`img[3]-img[1]` width) |
| +0x06 | short | right bound part |
| +0x08 | short | X draw offset (byte-read at +0x08/+0x09 in places) |
| +0x0e | short/byte | collision-box left X relative to anchor |
| +0x10 | byte | collision-box right/edge marker |
| +0x11 | byte | Y offset for collisions/draw |
| +0x12 | short | alternate image code (animation frame; used in `animate_slope`) |
| +0x14/+0x16/+0x18 | short | replacement image codes for center/left/right hit results |
| +0x1a | byte | sound number base (0 = none; else play `code+999`) |
| +0x1b | byte | **behavior class** (below) |

## Behavior classes (byte +0x1b) — `DoObjectCollision` switch

| Class | Effect on collision (CONFIRMED) |
|-------|--------------------------------|
| 0 | plain obstacle → skier falls (hard) |
| 2 | **bump**: speed >>= 1, no fall (bushes etc.) |
| 3 | soft: spray sound (0x454+rand4), stumble (see 03), no full fall unless slow |
| 0x0a | wall-like: clamps skier angle back to 10 or 130, no fall |
| 0x0b | **speed pad**: speed = speedLimit |
| 0x0c | sets DAT_100355f8 = 600 (time-freeze bonus timer! see 07) |
| 0x0d | sound 0x3fe+rand5, no fall code change |
| 0x0e | **knockable object**: object is displaced (x ±10, y +34/+44) instead of hurting |
| 0x0f | penalty: DAT_10035620 −= 420 (time *credit*), flash timer set |
| 0x10 | DAT_10035608 = max(60, current) — sets a 60-tick HUD/boost meter |
| 0x14 | **snowman**: side hit (class code 4) → bounce sound 0x45a, no fall; other hits fall. In gate-type courses the "hit" rule differs (see gates) |
| 0x11..0x1d | **gate family** (see below) |
| 0x1e/0x1f/0x20 | animated movers: x += 3 / x −= 8 / x += 4 per animation tick |
| 0x1c/0x1d | **moving gates**: x oscillates ±(2−rand4) per tick and y steps ±3 at 4-px x-boundaries |

Collision entry also checks: object flag byte@+4 bit0 = "already scored/consumed"; bit2 =
"pass-through for tumbling skier" (skier in fall animation ignores it).

Side detection: compare skier-rect center vs object center-y → `side ∈ {0 center/top, 1,2, 4 right, 8 left}`
(class codes 0/1/2/4/8). The replacement-image fields +0x14/+0x16/+0x18 are indexed by side
(0→+0x14, 1→+0x16, 2→+0x18): e.g. a gate flag changes picture after being passed.

## Swept collision

`CheckForCollisions` unions the skier's previous-frame box with the current box and tests objects
in the active index window (`d9a..dd2`). When the previous box overlapped but the current doesn't,
it walks the swept region in 1-px steps (interpolating with the slope gradient `dVar15`) to find
the first touching sub-rect — so fast skiers don't tunnel through objects. On overlap:
`DoObjectCollision`; on pass-by of gate-class objects: `JustPassedObject`.

## Gate logic (`JustPassedObject` + course gate type SHORT_10034b82)

Gate image classes: 0x11 (generic), 0x12 (left-flag), 0x13 (right-flag), 0x14 (arch/snowman),
0x15 (center gate), 0x16/0x17/0x18 (slalom pairs), 0x1c/0x1d (moving gates).

Which classes count as gates depends on the course's gate type (course file field 8):

| gate type | counting gate classes | rule for no-penalty pass |
|-----------|----------------------|--------------------------|
| 0 | none | — |
| 1, 2 | 0x16,0x17,0x18 | **alternate sides**: first gate sets expected side (tracker DAT_10034b3c), then must alternate left/right; passing the same side twice = miss |
| 3 | 0x16,0x17 | same-side-twice = miss (tracker init 1) |
| 4, 5 | 0x15 | must pass **center** (side==4) |
| 6 | 0x14 | must pass **center** |
| (5 also) | 0x1c,0x1d | moving gates, center pass |

- Classes 0x12/0x13 always count: 0x12 requires passing on side 8, 0x13 on side 2.
- A miss (wrong side/required gate passed wrong) → **penalty: elapsed += 1200 ticks (20 s)**,
  buzzer sound 0x3f9, HUD flash (DAT_100355ec = TickCount+10).
- Each gate object is consumed once (flag bit0), then its picture may be replaced (passed state).

This matches the shipped courses' own hint texts: slalom ("ski left of the first flag, right of
the second…"), Snowmen ("you won't fall when hitting snowmen"), Stonehenge ("go through the
center of each arch").

## Moving/animated objects (`animate_slope`, per animation tick ~ every 7 ticks)

- Types 0x1c/0x1d: horizontal jitter `x += 2 − rand(0..3)`, with y stepping +3/−3 when x crosses
  multiples of 4 — they weave down-slope.
- 0x1e: x += 3; 0x1f: x −= 8; 0x20: x += 4 (drifting hazards).
- Any image with +0x12 ≠ 0 swaps its image code each tick (frame animation).

## Object storage

Objects live in a flat array (DAT_10034b70, 10 bytes each): `short x, short imageCode,
long y, byte flags` (+2 pad). Sorted by Y. The active drawing/collision window is maintained by
index (`d9a` first near object, `dd2` last visible). `FindCourseObject`/`InsertCourseObject`
(@0x10009648/0x10009818) keep the array Y-sorted for the editor.
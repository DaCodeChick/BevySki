# MacSki Course File Format (CONFIRMED — decoded & checksum-verified)

Source: `ReadCourse` @ 0x10002d44, `WriteCourse` @ 0x100031e0, `get_int/get_long/get_chars/get_check`
@ 0x10003860..0x10003a08, `put_*` @ 0x10003634..0x1000379c. Validated against all 38 course files in the
shipped `MacSki Courses/` folder: every file decodes and its trailing checksum matches.

## Encoding primitives

All multi-byte integers are **big-endian**. Bytes are lightly obfuscated:

- **int (16-bit)**: each byte stored XOR `0xBA`. Accumulates into the running checksum.
- **long (32-bit)**: two ints.
- **string**: NUL-terminated; each byte stored XOR `0x5B`; max length 254. Accumulates into checksum
  with the *sign-extended* byte value (chars ≥ 0x80 XOR `0xFFxx` into the 16-bit accumulator).
- **check (16-bit)**: stored as *raw* bytes (no XOR).
- Checksum: 16-bit XOR accumulator initialized to **0x7011**; each decoded int XORs the 16-bit value,
  each decoded char XORs the sign-extended byte. The file ends with the 2-byte checksum (raw).

```
checksum = 0x7011
for each int v:    checksum ^= v            (16-bit)
for each char c:   checksum ^= signext(c)   (16-bit)
```

## Field layout (all big-endian, obfuscated as above)

| # | Type | Field (runtime global) | Meaning (verified) |
|---|------|------------------------|--------------------|
| 1 | int | magic check | Must be 100..159 (all files: **150**). Otherwise "MacSki doesn't own this file" alert |
| 2 | str | DAT_10038904 | Course title (≤254 chars) |
| 3 | str | DAT_10034d86 | Description text |
| 4 | str | DAT_10034c86 | Author name |
| 5 | str | DAT_10034b86 | Hint / help text shown to the player |
| 6 | int | SHORT_10034b7e | **Course kind**: `1` = built-in random course (see below); `0/2` = normal file course |
| 7 | int | SHORT_10034b84 | Unknown (read; see note) |
| 8 | int | SHORT_10034b82 | **Gate/course type** — controls which objects count as gates & the passing rule (see 04) |
| 9 | int | SHORT_10034b80 | Unknown (read; see note) |
| 10 | int | SHORT_10034b7c | **Skier start X** (course units; default 475) |
| 11 | long | LONG_10034b78 | **Skier start Y** (course units; usually 0) |
| 12..17 | int ×6 | (discarded) | Read and ignored on load |
| 18 | int | object count | Clamped to 0..3600 (`0xE10`) |
| 19 | rec × count | object records | Each: `int x`, `int imageCode`, `long y` |
| 20 | check | checksum | Raw 16-bit |

Object records are stored sorted by Y (courses place objects down the hill). X is a course-unit
coordinate (observed range ≈ −41..973; playable band 0..999). Y is distance down the course.

## Random ("Algorithmia") courses

When field 6 == 1, the object list is ignored and `SetupDefaultCourse` @ 0x10002264 calls
`RandomCourse` @ 0x10002124 to generate a procedural course; the file's own strings are replaced
from STR# resource 0x230. The shipped file *Algorithmia* is exactly this: magic 150, kind=1,
0 objects. (Vendor history v1.7: "Fixed a PowerPC bug which could have made Algorithmia less
random on the first run" — corroborates runtime generation.)

## Top-five times file

`ReadTopSkiers` @ 0x1001781c is called with the course's FSSpec; the string `.MPP` (0x10034963)
is the companion high-score file extension used beside the course (see 07-timing-scoring.md).

## Worked example (shipped file " Easy First Course")

```
magic=150
title=" Easy First Course"
desc ="This is a short, simple course to help you learn MacSki. ..."
author="David Cook"
hint ="Head straight down. If the skier collides with an obstacle, the skier will fall,
        and you'll need to click the mouse button or press a key to stand up."
kind=2, f7=0, gateType=0, f9=0, startX=475, startY=0
sixInts=0..., count=117
objects: (x, code, y): (390,200,77) (670,201,180) (325,203,219) (607,328,316) ...
checksum verified (0x8663)
```

## Course metadata observed across the shipped set

- Gate types present in the wild: 0 (free), 1 (alternating slalom), 2 (alternating slalom),
  3 (consecutive-side rule), 4 (center gates; snowmen course), 5 (moving gates), 6 (arches).
- Object image codes range 200..349 in shipped courses (the image table supports 1..464).
- Course Y lengths observed: ~3000..~9200 course units.
- Titles/descriptions/authors are plain MacRoman text; several courses contain humor and
  instructions that double as in-game documentation of mechanics (slalom sides, snowmen
  bumping, Stonehenge arches, "squish the penguins").
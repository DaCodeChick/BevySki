# MacSki — Asset Inventory, Extraction Status & Open Questions

## Assets known to exist (from code + disk)

| Asset | Source | Status |
|---|---|---|
| Course files (38 real + 1 stray) | `MacSki Courses/` folder on disk | ✅ fully decoded & checksum-verified 38/38 (`evidence/decode_course.py`, `courses_decoded.txt`; the 39th entry `Icon\r` is a Finder icon file, not a course) |
| Sprite/image tables | resource `'wrms'` id 999 (B&W) / 1000 (color) in the app resource fork; encrypted (`CL_EncryptHandle`) + packed (`CL_StandardUnpack`) | ❌ blocked (below) |
| Slope/snow patterns | QuickDraw pattern resources referenced by address (0x100380c4 snow, 0x10035634 trail-alt, 0x10038e62 trail, 0x100380cc/0x100380c4 lighting overlays) | ❌ ids not yet resolved (need PICT/'PAT ' resource walk) |
| Sounds | 'snd '-family resources, ids 1000..1026 (events) and 1100..1117 (effects), packed | ❌ blocked |
| Game-mode pictures | PICT resources 8002..8009 (lodge + lesson/intro slides), overlays 8019+ | ❌ blocked |
| Menus / dialogs / strings | MENU, DLOG/DITL, STR# (0x208 skis, 0x212 results, 0x230 default course, 0x23a status line, 0xd2 help), TEXT 500/501, ICON/cicn/cicn-family, cursors (`crsr`/`CURS`), fonts (NFNT) | ❌ blocked |
| Version history | `MacSki History v1.7` on disk | ✅ (secondary evidence only) |
| `MacSki Color Art`, `MacSki Sounds` | on disk, **0 bytes** in this copy | ❌ data absent |

## Resource-fork extraction status (BLOCKED, documented)

- The app's resource fork was extracted to `evidence/mackski.rsrc` (428,133 bytes) via
  `xattr -px com.apple.ResourceFork`.
- macOS `Rez`/`DeRez` reject the needed options on this fork (`-o`, `-all`, `-list` unimplemented);
  `resourcesfork`/`ResourceFun` pip packages unavailable (PEP 668, no distribution).
- The fork's resource-map header at offset 0x677dc does **not** parse as a standard Mac resource
  map (likely Storm "CL" packing/obfuscation of the map itself). A type table is partially visible
  at 0x677fc (CURS, crsr, CNTL, cicn, BNDL, hfdr, FREF, FOND, DLOG, DITL, dctb, ics4/3, ICON,
  ICN#, icl8/4, RPAT#, NFNT, MENU, iSki, ics8 …).
- **Next attempt (recommended):** hand-written parser that (1) walks the visible type/name table
  chain at 0x677fc, (2) for each resource handle checks whether data begins with a plausible
  packed-stream header (Storm packing used by CL_StandardUnpack — the same unpacker the app uses
  for `'wrms'`/sounds), and (3) decrypts with the app's `CL_EncryptHandle` key schedule
  (reverse-engineerable from 0x1000a858 area). All image/sound/PICT extraction depends on this.
- Fallback: run the real MacSki under an emulator (Basilisk II / SheepShaver) and dump resources
  from memory — out of scope for static analysis but the highest-yield path if pursued.

## Open questions / unresolved behavior (fidelity impact)

1. **Sprite pixel data & animation frame lists** — the image table's 30-byte records are mapped,
   but the actual bitmaps (and the per-pose frame sequencing beyond what physics implies) need the
   `'wrms'` extraction above. *Impact: visual fidelity only; geometry/behavior is fully specified.*
2. **Exact ski/equipment names & stat descriptions** — STR# 0x208 strings; the *formulas* are
   confirmed (01/03), only the marketing text is missing.
3. **Registration/demo limits** — counters `DAT_10034e86/88/89` and `ExtraCheckRegistration`
   exist; exact thresholds/behavior for unregistered use not traced. *Impact: none for a
   reimplementation (skip registration).*
4. **Lesson scripting** — 9 lessons exist; the script format (object scripting vs. canned runs)
   was not traced. *Impact: optional feature.*
5. **Course ints b84/b82** (file fields 2 and 8 in 02-course-format) — read into globals
   `SHORT_10034b84/b82` but no gameplay consumer found in traced paths; b80 (steepness) IS used.
   Likely legacy/reserved. *Impact: negligible.*
6. **Secret/hidden features** — Option-key palette variant in editor (0x91 vs 0x8e codes), a
   hidden menu function, dog easter egg (`wheres_the_dog`) confirmed but its trigger fully
   mapped? (trigger = fall on dog image). Minor.
7. **Fonts** — NFNT resources (Chicago-based UI) unresolved; a modern reimplementation would use
   a bitmap Chicago substitute.
8. **Two decompile addresses never fetched** (`.SetUpButtons`, `.IsOnScreenButton` — lodge
   on-screen buttons). Lodge interactive elements (clickable signs → modes) therefore only
   partially described.
9. **`DAT_10037dbe` passed as EndOfRunResults reason** — game_over_man passes the low byte of
   skierAngle there; the results-dialog branch for reason≠0 was read earlier but the exact
   reason vocabulary (which callers pass what) is only partially enumerated.

## Confidence summary

- Physics, controls, timing, scoring, course format, collision rules, editor, weather, modes:
  **CONFIRMED** from decompilation with addresses cited in docs 01–08.
- Asset contents (pixels, sounds, strings): **UNKNOWN** pending resource extraction.
- Items marked PROBABLE/HYPOTHESIS above are the only inference gaps; none block a faithful
  gameplay reimplementation.
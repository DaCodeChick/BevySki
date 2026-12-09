# MacSki Course Editor (CONFIRMED where noted)

Functions: `TurnEditorOn` 0x10005b1c-…, `DoEditor` 0x10005210, `DoEditorClick` 0x1000626c,
`DoEditorKeypress` 0x10006a98, `EditorSuperReset` 0x10006c1c, `CheckEditorScrollBars` 0x10006dcc,
`CreateCourseObjectAtMousePointFromImage`, `editor_move`, `editor_clear`, `MoveCourseHighlightObject`,
`DrawEditorSlope` 0x10005760.

## Model

- The editor works **directly on the live course object array** (same 10-byte records as skiing:
  x, imageCode, y). No separate document model — `BackupCourse`/`RestoreBackupCourse` provide
  revert (skier collisions mutate the same array during a run).
- Editor viewport: `EditorX` (0x10034fe6 area, course-X of left edge) and `EditorY`
  (0x10034ff0, course-Y of top edge). Scrollbars convert control values via scale factor
  `0x10034fe0` (= 1 normally; course length/30000+1 for courses > 30,000 units).
- Highlighted (selected) object index in `0x10034f68` (−1 = none); marquee drawn each frame.

## Palette (image picker)

- A palette strip lists up to `0x10035074` image codes (0x8e=142 for normal edit, 0x91=145 when
  the Option key is held — a second, extended palette; PROBABLY "all images" mode).
- Click a palette item → pick up a new object (mode 1 "moving"); selected palette index scrolls
  with ↑/↓ (±6) and Page↑/Page↓ (±150) keys; palette auto-scrolls (Pattern_10035064 shift) when
  an item is dragged at the strip edge.
- **Double-click an object on the slope** → its image becomes the palette selection
  (`SetPaletteImageSelected`).

## Mouse interactions (`DoEditorClick`, `DoEditor`)

- Click+drag on empty slope with a palette item picked: **create** object at cursor
  (`CreateCourseObjectAtMousePointFromImage`, new code 0x16/0x19 default); the created object
  stays selected and continues following the mouse until click-down inside the slope rect commits
  the move (`editor_move`) — click-up places it.
- Click on an existing object (not double-click): pick it up and drag (mode 3).
- Option/⌘-click on an existing object: **duplicate+drag** (mode 2, carries the object's image
  code).
- Double-click timing gate: `CL_IsDoubleClickExtraTime` (standard ~double-click interval).
- Click empty space: deselect (`SetCourseHighlight(-1)`).
- Drag inside edge margins: `EditorAutoScroll` pans the viewport while dragging.
- Scrollbars: X, Y, and palette-start controls are real window controls (FindControl/TrackControl,
  part codes 0x14..0x17 with drag tracking via a routine descriptor).

## Keys (`DoEditorKeypress`)

| Key | Action |
|-----|--------|
| ← → ↑ ↓ | nudge highlighted object 1 px (MoveCourseHighlightObject ±1,0/0,±1) |
| Space | create object of palette image at current mouse point |
| Delete (0x7f) / Backspace (0x08) | delete highlighted object (`editor_clear`) |
| ↑/↓ (palette keys 0x0d/0x0b) | palette selection ±6 |
| Page↓/Page↑ (0x1a/0x04) | palette selection ±150 |

Editor keypresses also record `0x10035560/61` like other modes. (Undo/copy/paste exist:
`ResetEditorUndo`, `SetEditorCopyScrap` — clipboard scrap support, exact keys not traced;
⌘X/C/V menu items go through editor scrap functions. HYPOTHESIS: standard Mac edit keys.)

## Editor cycle / mode plumbing

- Menu toggle (item 8 of menu 0xc9) or ⌘E-ish path calls `TurnEditorOn(0)`: exits images/lessons/
  slopes (`ShortOffSlopes(1)` — note: exits *without* restoring the backup course), shows the
  editor display, refreshes menus.
- `EditorSuperReset` (New Course path): clears selection/undo/scrap state, recenters viewport
  (EditorX = (980 − courseWidth)/2, EditorY = 0), palette index 0, redraws.
- Leaving a run returns the editor viewport to where the skier was
  (`ShortOffSlopes`: EditorX = skierX − (editorScroll−0x1e)/2, EditorY = skierY).

## Random course ("Algorithmia") — `RandomCourse` 0x10002124

```
objectCount = 300
y = 100
repeat 300 times (while y < 100,000,001):
    x = rand(950)
    code = 200 + rand(143)              // 200..342 (gates/obstacle/trees etc.)
    y = y_next − imageYOffset(code)     // anchored so images don't overlap the seam
    y_next += rand(100)                 // vertical spacing 0..99
    store (x, code, y)
flags: SHORT_10034b7e = 1 (course is random)
```

- Random courses regenerate each run (`ShortOffSlopes` → `RandomCourse()` again when the random
  flag is set and the course wasn't user-modified `DAT_10034e87==0`).
- The default "lodge" course is a random course with STR# 0x230 strings, startX 475 (0x1db),
  startY 0 (`SetupDefaultCourse` 0x10002264).
- Course ints: startX default 475; `SHORT_10034b80` (course steepness, from file field 9) feeds
  skier gravity drive (see 03); `SHORT_10034b7c` = start X.
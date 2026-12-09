# MacSki Rendering Pipeline (CONFIRMED)

Functions: `DrawSlope` 0x10014138-…, `draw_ski_trails` 0x10014b5c, `gap_ski_trails`,
`draw_overview`/`draw_overview_objects` 0x1000a1c0/0x1000a2a0, `SetTimerRects` 0x1000c71c,
`lighting_effect` 0x10019af4 (see 06), image loading `ReadImageDataAndImages` 0x1000ab38.

## Window & coordinate mapping

- Everything draws into the single MacSki window's QuickDraw port (window ~"Rect_1003533e",
  width W, height H). Course→screen: `screenX = courseX/2`, `screenY = courseY − skierY + (H−ish)`.
  The skier anchor sits ~20 px from the top (`sVar12 = skierY − 0x14`).
- Sprites are 1/2-scale: course objects are placed in course units, but drawn at their natural
  bitmap size (screen X halves the object's course X).

## Image (sprite) table

- Loaded at startup from encrypted+packed resource `'wrms'` id `999 + graphicsMode`
  (graphicsMode 0/1 = B&W/color; the `MacSki Color Art` file is the color art set).
- Records are **30 bytes**: 4 shorts top,left,bottom,right (bitmap bbox), signed-char hot-spot X
  (+8), chars +0xc/+0x11 (vertical anchors: skier attach / object baseline), behavior class byte
  (+0x1b, see 04), plus pixel data pointers. GrefPort `0x100351dc` (mask) + `0x10035248` (color)
  hold the sprite mask and color bitmaps used for every blit.
- Every sprite blit is a **two-pass CopyBits**: mask pass (mode 3) then color pass (mode 1).
  A modern equivalent: premultiplied-alpha sprites.

## Skiing frame draw order (`DrawSlope`)

1. **Damage accumulation**: rects dirtied since last frame are queued in a ring
   (rect list at 0x100375a4, count 0x10037dc4). Each frame first repaints those stale rects with
   the snow pattern (solid pattern in editor/paused), keeping a history copy at 0x10036dcc.
2. **Ski trails** (`draw_ski_trails`): a ring of **200 trail segments**, each 12 bytes =
   2 polylines of 2 points (the left and right ski tracks), in course coordinates
   (0x100355e4). Only segments newer than the head pointer (0x10037dd0) are drawn this frame;
   draws accumulate into a dirty rect. Track pattern alternates: pattern 0x10038e62 default,
   pattern 0x10035634 when the segment's x hits the special condition (uVar2==1 check) —
   producing alternating groomed/tracked look. `gap_ski_trails` (on falls) inserts a break.
3. **Course objects**: iterate the active object window `0x10037d9a .. 0x10037dd2` (Y-sorted,
   maintained by `Advance_end_shape`/`recalculate_slope_position`), destination
   `sx = obj.x + imgHotX − skierScreenX`, `sy = obj.y + imgYoff − (skierY − 20)`; crop to window;
   two-pass blit; apply `lighting_effect` per rect while a run is active.
4. **Skier sprite**: image index 0x10037dbc into the image table (13 poses × leg-animation
   frames × fall/tumble states, see 03), anchored with the image's +0xc anchor:
   `sy = skierY − 20 − anchor`.
5. **HUD**: timer text (see SetTimerRects below), rank face during split windows, penalty flash.

Redraw is fully incremental (dirty-rect); a modern reimplementation can simply clear+redraw,
but the per-object window culling (only ~2 screens of the 300–3600 objects) is worth keeping.

## Ski trails data

Each frame a moving skier appends 3 points (two MoveTo/LineTo pairs) — previous frame position
and current, per ski — to the 200-segment ring (~400 frames ≈ 6.7 s of visible tracks at 60 fps).
Trails are stored in course coordinates so they scroll with the world.

## HUD timer layout (`SetTimerRects`, General option 1..4)

- Options 1/2 place the timer **left** (x = window.left+10), 3/4 **right** (x = right−100);
  options 2/4 place it **bottom** (y = bottom−0x23), 1/3 **top** (y = top+0x1f).
- Timer box is 0x5b×0x1e px; a secondary readout (split/best, `DAT_10037d7c` rect) sits
  0x1b px above/below it. Default option = 4 (bottom-right).
- During the split window the timer area also hosts the **rank face** (top-skier portrait,
  image 420+rank) and `±` delta string.

## Course overview map (`course_overview` → `draw_overview`)

- Modal dialog (resource 0x11f8) with a scrollable map pane. Renders the *actual sprite images*
  shrunk by integer factor 3 (`draw_overview_objects`, scale param 8=3): each object's bitmap is
  CopyBits-scaled to 1/3 size at `(obj.x − viewX)/3, (obj.y − viewTop)/3`.
- Vertical scale: course is chunked in 30,000-unit sections (SHORT_10035458); scrollbar thumb =
  100/scale px, page = 3×paneHeight/scale. Shows live skier Y (slopes) or editor Y position.
- Draggable scrollbar pans the map; used both as a navigation aid and ("Course Overview" menu
  item) while paused/skiing.

## Color/B&W handling

- `DAT_1003532d` = color flag; picture resources are fetched color-or-B&W via `_cl_get_picture(...,
  colorFlag)`. Image tables are likewise per graphics mode (`'wrms'` id 999 vs 1000).
- All pattern fills (snow, trails, lighting) use QuickDraw patterns; snow shading uses
  PenMode 0x0b/9 overlays (see 06).

## Screen "gaps"

- `ClippingRect`/`Rect_1003533e` bounds all drawing; mouse clicks outside the window rect are
  ignored except dialog processing. The cursor is hidden during play (`main` sets
  `portBits.rowBytes |= 0x80` hack) and centered via `CenterMouse` each frame in keyboard mode.
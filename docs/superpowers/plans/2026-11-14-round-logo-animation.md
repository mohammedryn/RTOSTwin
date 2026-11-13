# Round logo and stable hover animation

User-authorized correction to the existing image-logo workflow. Source of truth:
the user's Figma file aWuKuHk9ByLvYh1Z2PMwnQ, demo 2:2, idle 2:3, hover 2:16.
Use its exported SVG and 0.7-second EASE_IN_AND_OUT transition. Native ring
rotations are clockwise 92, -116 and 74 degrees about (132,132); the dot stays
fixed. Preserve CLI size, commands and preferences. No further design approval.

Root causes: traced cubic curves do not share circular geometry; every repaint
uses a=T to replace image data under the same ID (Kitty deletes old placements);
hover only eases toward a fixed tilt for half a second then stops. Previous
verification used synthetic input rather than moving a pointer over VS Code.

1. Add ignored regressions for source SVG fidelity, hover/leave timing, reversal,
   cached frame swaps, bounded cleanup and preferences. Observe RED before fixes.
2. Retain the Figma SVG unchanged. Rasterize 25 transparent poses by transforming
   its named ring groups around the design centre; no path redraw or whole-mark
   rocking. Package the SVG, poses and source/motion specification.
3. Keep decoded poses cached on true Kitty. For VS Code, prepare the next PNG
   under an inactive ID before placing it: overwritten tiles evict cached data.
   Never retransmit the currently displayed ID, and never upload unchanged
   frames on keyboard redraws. Batch preparation/placement and preserve cursor.
4. Match Figma's hover and return states, settling after 0.7 seconds each way.
   Stop background work at rest/exit and honor preferences.
5. Verify actual VS Code pointer movement via the isolated development-host
   renderer and capture multiple frames, including stationary hover, typing,
   resize, leave and exit. No user extensions/Ponytail, no MCU changes.
6. Focused and required repository checks, review, Graphify, ledger and focused
   authorized commits. New checks/recordings remain ignored under build/.

Figma was connected after the user's refresh. Read the supplied asset through
get_design_context, then exact reactions/transforms through the Plugin API;
get_motion_context returns no tracks for these Smart Animate variants. The
source file remains unchanged. Do not claim an MP4/keyframe export was used.

Native xterm verification exposed compatibility issues: lowercase image delete
frees cached data, and overwriting tiles evicts source data. VS Code uses an
inactive image ID and its single image-per-cell tiles without per-frame deletes.
True Kitty uses cached place-before-hide. Full screen
clears and resizes invalidate the owned cache before repaint; normal frames only
re-place cached data. Verify repeated enter/leave and Ctrl+L in real VS Code.

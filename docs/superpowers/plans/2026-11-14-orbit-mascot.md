# Fingerprint mascot and hover implementation plan

**Goal:** Replace the Claude-shaped mark with a light-green terminal adaptation
of the user's supplied broken concentric cyan rings and centre dot. Preserve
the working asterisk animation and existing project commands.

**Design:** A fixed 12-column, six-row Unicode ring mark with a solid centre,
brief eased ring rotation and centre lean on pointer entry/movement. Use pastel green
#a6e3a1 for logo and work indicator. Render actual terminal cells rather than a
raster image; exact photograph curves depend on terminal glyphs. ASCII/no-motion
fallbacks remain. The image answers the requested shape; the hover reaction is
the implementation choice because the user did not select one.

**Architecture:** Pure, bounded mascot raster/frame state in terminal_mascot.py.
Let prompt-toolkit render the live header as part of its prompt, with native
mouse handlers and refresh, rather than rewriting terminal scrollback by raw
cursor coordinates. Remove the live header on prompt acceptance so successive
commands do not accumulate banners. Keep main-thread backend execution and
existing work-indicator cleanup. No alternate-screen app or firmware changes.
Use a dedicated FormattedTextControl: PromptSession strips mouse callbacks from
multiline prompt fragments. Schedule frames only during a reaction, and stop
after it settles rather than polling or redrawing the idle terminal.

**Steps:**

1. Ignored RED/GREEN checks for shape bounds, green colors, hover hit testing,
   state transitions, no-motion fallback and actual prompt mouse dispatch.
2. Add ring rendering and live header, retaining sanitization, resizing, history,
   completion, stdin restoration and command routes. Disable mouse capture when
   motion is disabled; Shift-selection remains the terminal override.
3. Verify native prompt-toolkit pipe/Windows ConPTY behavior, render previews,
   run focused/required repository checks and refresh Graphify.
4. Update guide/ledger and make a focused authorized local commit. Keep new
   tests, raw UI observations and previews ignored; preserve prior evidence.

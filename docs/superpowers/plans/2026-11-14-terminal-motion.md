# Terminal presentation and motion implementation plan

**Goal:** Match the compact, quiet terminal layout and working animation in the
user-supplied Claude Code screenshot, retaining RTOSTwin commands and identity.

**Design:** Three-line orange block mascot/header, muted version/path, no large
welcome panel, slogans, cyan palette, boxed prompt or reversed footer. Thin
horizontal rules surround the editing line. A rotating orange asterisk and real
elapsed time indicate actual work; no artificial delay or fake percent. Pause
motion while a backend writes a question/partial line. Stop and restore cursor
on success, failure and interruption. Keep inline scrollback and optional
prompt-toolkit; do not introduce an alternate-screen app or change MCU code.
The supplied screenshot establishes layout/colors, not exact frame timing.

**Architecture:** `terminal.py` owns compact rendering/prompt. A small
`terminal_activity.py` context manager owns bounded thread/event animation and
serialized terminal output. Commands continue on the main thread so Ctrl+C and
existing wizard input retain their behavior. Plain/redirected/NO_COLOR and
`RTOSTWIN_NO_ANIMATION=1` paths have no animated escape sequences.

**Tasks:**

1. Add ignored local checks for compact bounded rendering, prompt styling,
   active animation, partial-question pause/resume, cleanup and plain output;
   confirm failures against existing code.
2. Implement rendering/activity integration, reduce help clutter, retain command
   routes, sanitization and explicit integration confirmations.
3. Exercise real prompt-toolkit virtual input and capture a terminal preview;
   run focused checks and repository-required verification, refresh Graphify.
4. Record evidence/limits in the ledger and make a focused local commit. Keep
   new tests/previews untracked and preserve personal files and earlier evidence.

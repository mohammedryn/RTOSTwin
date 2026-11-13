# Smooth image logo in the VS Code terminal

**Goal:** Replace the rejected enlarged character mark with the small smooth
72px vector design already previewed, retaining hover and the work indicator.

**Evidence:** Installed VS Code 1.146.0. Microsoft documents Kitty PNG support
from 1.110; on Windows enable terminal.integrated.enableImages and
terminal.integrated.windowsUseConptyDll with GPU acceleration auto/on. Native
GIF/Kitty animation-frame actions are not assumed: update static PNG poses.
The source SVG uses traced round-ended curves from the user's reference.

**Architecture:** Package source SVG and small transparent pre-rendered PNG
poses. Probe the actual terminal with bounded Kitty query/size replies through
the existing prompt-toolkit input; preserve unrelated typeahead. An owned image
ID/placement paints into a reserved compact header region after rendering.
Refresh static poses for gentle whole-logo tilt, never rearrange ring geometry.
Delete only the owned placement/data on commands, exit, resize or failure.
No graphics ACK means a small text header, never the rejected giant bitmap.
No network/model/editor dependency at runtime. Existing work indicator stays.

**Steps:**

1. Validate PNG protocol/query parsing/cleanup with ignored RED/GREEN checks.
2. Create reusable browser-rasterized assets from SVG; package them explicitly.
3. Integrate a compact header/probe and mouse poses while preserving stdin,
   completion, history, no-motion preferences and ordinary JSON CLI output.
4. Preserve .vscode/settings.json before adding only two image settings; do not
   stage it. Test actual VS Code via an isolated development-host test extension
   using its Terminal API, with other extensions disabled; observe via screenshot.
5. Required existing checks, source review, Graphify, guide/ledger and focused
   authorized local commits. New tests/evidence stay ignored. No firmware change.

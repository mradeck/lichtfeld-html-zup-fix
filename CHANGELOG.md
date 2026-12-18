# Changelog

Version format `vYY.MM.major.subversion`, see the README. Versions 26.1.1 and
26.2.1 were renamed to v26.12.1.0 and v26.12.2.0; the code is unchanged.

## v26.12.2.0 (2026-12-18)

- New: "Ausrichtung des Splats" in the plugin tab. "Erkennen" estimates
  whether the splat's up direction is +Z or -Z (from where tall objects such
  as buildings and trees stick out of the ground). "Richtig herum drehen"
  rotates the selected splat 180° about X so +Z is up. Undo with Ctrl+Z.
  This fixes the orbit camera turning the scene upside down with
  Up axis = +Z.
- Changed: the HTML patch can now put +Z or -Z up. +Z uses rotation
  `(-90, 0, 0)` and matches LichtFeld with Up axis = +Z. -Z uses
  `(90, 0, 0)`, the behaviour of v26.12.1.0, which was right only for data
  stored upside down.
- HTML export: "Oben" can be Auto (detected from the scene), +Z or -Z.
- Fixing existing files: choose +Z or -Z. An already patched file can be
  switched to the other direction. Default is -Z, since exports made with
  v26.12.1.0 came from upside-down data.
- The start camera is moved 45° above the target if the converted camera
  would end up level with or below it.
- `tools/fix_html_zup.py` is now a thin wrapper around `zup_patch.py` and
  takes `--up=+z` (default) or `--up=-z`.

## v26.12.1.0 (2026-12-18)

- First release.
- Plugin tab "HTML Z-up": HTML export with Z up, and a fixer for existing
  HTML exports (single file or folder).
- Standalone script `tools/fix_html_zup.py`.
- Rotation `(0, 0, 180)` becomes `(90, 0, 0)`; start camera position and
  target are converted so the framing stays the same.

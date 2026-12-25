# HTML Z-up Fix (LichtFeld Studio plugin)

Version v26.12.3.1

Two fixes for Z-up drone and survey scenes in LichtFeld Studio v0.5.4.x and v0.5.5:

1. **Upside-down splats.** Some COLMAP reconstructions store "up" as -Z.
   With the project's Up axis set to +Z, the orbit camera then turns the
   scene upside down on the first click. The plugin detects this and turns
   the splat over (180° about X).
2. **HTML viewer export.** LichtFeld writes HTML viewers (SuperSplat Viewer
   1.9.0) that always load the splat with a fixed
   `setLocalEulerAngles(0, 0, 180)` rotation (COLMAP convention, Y down),
   whatever the project's up axis is. Z-up scenes then lie on their side.
   The plugin replaces that rotation so Z points up and converts the start
   camera.

## Install

In LichtFeld Studio, install the plugin from its GitHub URL:

```python
import lichtfeld as lf
lf.plugins.install("https://github.com/mradeck/lichtfeld-html-zup-fix")
```

This installs the latest state of `main` without a checksum. To pin a version
and have LichtFeld (v0.5.5 or later) verify it, give the commit and the SHA-256
of its archive; both are listed in the notes of each release from v26.12.3.0 on:

```python
lf.plugins.install("https://github.com/mradeck/lichtfeld-html-zup-fix@<commit>#sha256=<hash>")
```

Or copy this repository into `%USERPROFILE%\.lichtfeld\plugins\html_zup_fix`
and restart LichtFeld Studio.

## Use

Tab **HTML Z-up** in the right panel. The language (German or English) is
switched at the top of the tab:

- **Splat orientation**
  - **Detect** estimates whether the selected splat (or all splats) has
    +Z or -Z up. It looks at where tall objects such as buildings and
    trees stick out of the ground, so it suits outdoor and drone scenes.
  - **Turn right side up (180° about X)** rotates the selected splat (or all
    splats) 180° about X. Undo with Ctrl+Z. Save the project afterwards; the
    rotation is also baked into every export.
- **Export HTML**: exports the selected splat (or all splats) as an
  HTML viewer and patches the file right after the export finishes.
  One button each for +Z up, -Z up and automatic (detected).
- **Result**: shows how the last export or fix went. The green button carries the
  file name and opens the file in the browser; **Show in folder** shows where it is.
- **Fix existing HTML**: takes an HTML file or a folder and writes
  `*_zup.html` next to each file (or overwrites it, if ticked). Use the +Z or
  -Z button. If a patched file shows the scene upside down, patch it again with the
  other setting.

### Which direction?

| Setting | Viewer rotation | Use for |
|---|---|---|
| +Z up | `(-90, 0, 0)` | scenes that look right in LichtFeld with Up axis = +Z, e.g. after "Turn right side up" |
| -Z up | `(90, 0, 0)` | data still stored upside down; this was the only behaviour of v26.12.1.0 |

## Without LichtFeld Studio

`tools/fix_html_zup.py` patches an exported HTML file from the command line:

```
python tools/fix_html_zup.py export.html [out.html] [--up=+z|--up=-z]
```

Default is `--up=+z`; default output is `export_zup.html` next to the input.
Camera animation tracks (`animTracks`) are not converted.

## Compatibility

Tested with LichtFeld Studio v0.5.4.3 (build `06c9a0406`) and v0.5.5 and its embedded
SuperSplat Viewer 1.9.0. If a later LichtFeld version gets an up-axis option
for the HTML export, the HTML part of this plugin is no longer needed.

## Versioning

Versions follow `vYY.MM.major.subversion`, the same scheme as the
author's other projects:

| Part | Meaning | Example |
|---|---|---|
| `YY` | two-digit year of the release | `26` |
| `MM` | two-digit month of the release (leading zero) | `12` |
| `major` | running release number (1, 2, 3, ...) | `2` |
| `subversion` | hotfix or bugfix on that release (0, 1, ...) | `0` |

A new release sets `major` + 1 and `subversion` to 0, with year and month
of that day. A hotfix only raises `subversion`; year and month stay those of
the release. `pyproject.toml` stores the version as `YYMM.major.subversion`
(for example `2612.2.0` for `v26.12.2.0`), git tags use the display form
(`v26.12.2.0`). See [CHANGELOG.md](CHANGELOG.md).

## License

MIT, see [LICENSE](LICENSE).

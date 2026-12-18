# HTML Z-up Fix (LichtFeld Studio plugin)

Version 26.1.1

LichtFeld Studio v0.5.4.x writes HTML viewers (SuperSplat Viewer 1.9.0) that
always load the splat with a fixed `setLocalEulerAngles(0, 0, 180)` rotation
(COLMAP convention, Y down), whatever the project's up axis is. Z-up scenes,
such as drone or georeferenced captures, then lie on their side in the
exported viewer.

This plugin changes that rotation to `(90, 0, 0)` and converts the start
camera (position and target), so the framing stays the same and Z points up.

## Install

In LichtFeld Studio, install the plugin from its GitHub URL:

```python
import lichtfeld as lf
lf.plugins.install("https://github.com/mradeck/lichtfeld-html-zup-fix")
```

Or copy this repository into `%USERPROFILE%\.lichtfeld\plugins\html_zup_fix`
and restart LichtFeld Studio.

## Use

Tab **HTML Z-up** in the right panel:

- **HTML exportieren (Z oben)**: exports the selected splat (or all splats)
  as an HTML viewer and patches the file right after the export finishes.
- **Bestehende HTML korrigieren**: takes an HTML file or a folder and writes
  `*_zup.html` next to each file (or overwrites it, if ticked).

## Without LichtFeld Studio

`tools/fix_html_zup.py` patches an exported HTML file from the command line:

```
python tools/fix_html_zup.py export.html [out.html]
```

Default output is `export_zup.html` next to the input. Camera animation
tracks (`animTracks`) are not converted.

## Compatibility

Tested with LichtFeld Studio v0.5.4.3 (build `06c9a0406`) and its embedded
SuperSplat Viewer 1.9.0. If a later LichtFeld version gets an up-axis option
for the HTML export, this plugin is no longer needed.

## Versioning

Versions follow `YY.push.iteration`, for example 26.1.1. See
[CHANGELOG.md](CHANGELOG.md).

## License

MIT, see [LICENSE](LICENSE).

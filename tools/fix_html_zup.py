"""Patch a LichtFeld Studio HTML viewer export so a Z-up scene shows Z up.

LichtFeld (v0.5.4.x) loads the splat with setLocalEulerAngles(0, 0, 180) (OpenCV/COLMAP
Y-down convention) no matter which up axis is set. For Z-up data this leaves the
scene standing on its side in the PlayCanvas (Y-up) viewer.

This script sets that rotation to (90, 0, 0) and moves the start camera
(position + target) along, so the framing stays the same.

Usage:  python fix_html_zup.py export.html [out.html]
Default output: export_zup.html next to the input.
"""
import json, re, sys
from pathlib import Path

src = Path(sys.argv[1])
dst = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_name(src.stem + "_zup.html")
html = src.read_text(encoding="utf-8")

old_rot = "entity.setLocalEulerAngles(0, 0, 180);"
if html.count(old_rot) != 1:
    sys.exit("gsplat rotation 0 0 180 not found exactly once (already patched?)")
html = html.replace(old_rot, "entity.setLocalEulerAngles(90, 0, 0);", 1)

# old viewer frame o -> data (-ox, oy, -oz) -> new viewer frame (-ox, -oz, -oy)
def conv(v):
    x, y, z = v
    return [-x, -z, -y]

m = re.search(r"settings:(\{.*?\})\n", html)
if m:
    s = json.loads(m.group(1))
    cam = s.get("camera", {})
    for k in ("position", "target"):
        if k in cam:
            cam[k] = [round(c, 6) for c in conv(cam[k])]
    if s.get("animTracks"):
        print("note: animTracks are not converted")
    html = html[:m.start(1)] + json.dumps(s, separators=(",", ":")) + html[m.end(1):]
    print("camera:", cam.get("position"), "->", cam.get("target"))

dst.write_text(html, encoding="utf-8")
print("written:", dst)

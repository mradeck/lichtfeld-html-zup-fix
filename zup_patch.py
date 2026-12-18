"""Patch a LichtFeld HTML viewer export so the scene's Z axis points up.

Pure stdlib, usable from the plugin and from the command line:
    python zup_patch.py export.html [out.html] [--up=+z|--up=-z]

LichtFeld Studio v0.5.4.x always loads the splat with
setLocalEulerAngles(0, 0, 180) (COLMAP, Y down). This module replaces that
rotation so that either +Z or -Z of the exported data points up:

    up "+z": (-90, 0, 0)  the scene looks like LichtFeld with Up axis = +Z
    up "-z": ( 90, 0, 0)  for data where "up" points to -Z (the v26.12.1.0 behaviour)

A file that was already patched can be switched to the other direction.
"""
import json
import math
import re
import sys
from pathlib import Path

_ROT_FMT = "entity.setLocalEulerAngles({}, 0, {});"
ROTATIONS = {
    "legacy": _ROT_FMT.format(0, 180),
    "+z": _ROT_FMT.format(-90, 0),
    "-z": _ROT_FMT.format(90, 0),
}
_SETTINGS_RE = re.compile(r"settings:(\{.*?\})\n")
_MIN_ELEVATION_DEG = 10.0
_START_ELEVATION_DEG = 45.0


class AlreadyPatched(Exception):
    pass


# Viewer frame <-> file (data) frame for each rotation. f is the splat's own frame.
def _to_file(kind, o):
    x, y, z = o
    if kind == "legacy":  # Rz(180): o = (-fx, -fy, fz)
        return [-x, -y, z]
    if kind == "-z":      # Rx(90):  o = (fx, -fz, fy)
        return [x, z, -y]
    if kind == "+z":      # Rx(-90): o = (fx, fz, -fy)
        return [x, -z, y]
    raise ValueError(kind)


def _from_file(kind, f):
    x, y, z = f
    if kind == "legacy":
        return [-x, -y, z]
    if kind == "-z":
        return [x, -z, y]
    if kind == "+z":
        return [x, z, -y]
    raise ValueError(kind)


def _normalize_up(up):
    up = str(up).strip().lower().replace("up", "").strip()
    if up in ("+z", "z", "+"):
        return "+z"
    if up in ("-z", "-"):
        return "-z"
    raise ValueError(f"up must be '+z' or '-z', not {up!r}")


def current_rotation(html):
    """Return 'legacy', '+z' or '-z' for the viewer rotation in html."""
    found = [k for k, s in ROTATIONS.items() if s in html]
    if not found:
        raise ValueError("viewer rotation not found (unknown viewer version?)")
    if len(found) > 1 or html.count(ROTATIONS[found[0]]) > 1:
        raise ValueError("viewer rotation found more than once")
    return found[0]


def _lift_camera(position, target):
    """Keep target and distance; if the camera is (nearly) level or below, put it 45 degrees above."""
    v = [p - t for p, t in zip(position, target)]
    dist = math.sqrt(sum(c * c for c in v))
    if dist < 1e-9:
        return position
    elevation = math.degrees(math.asin(max(-1.0, min(1.0, v[1] / dist))))
    if elevation >= _MIN_ELEVATION_DEG:
        return position
    hx, hz = v[0], v[2]
    hl = math.hypot(hx, hz)
    if hl < 1e-9:
        hx, hz, hl = 0.0, 1.0, 1.0
    e = math.radians(_START_ELEVATION_DEG)
    return [target[0] + dist * math.cos(e) * hx / hl,
            target[1] + dist * math.sin(e),
            target[2] + dist * math.cos(e) * hz / hl]


def patch_text(html, up="+z"):
    up = _normalize_up(up)
    cur = current_rotation(html)
    if cur == up:
        raise AlreadyPatched(f"already {up} up")
    html = html.replace(ROTATIONS[cur], ROTATIONS[up], 1)

    m = _SETTINGS_RE.search(html)
    if m:
        s = json.loads(m.group(1))
        cam = s.get("camera", {})
        for k in ("position", "target"):
            if k in cam:
                cam[k] = _from_file(up, _to_file(cur, cam[k]))
        if "position" in cam and "target" in cam:
            cam["position"] = _lift_camera(cam["position"], cam["target"])
        for k in ("position", "target"):
            if k in cam:
                cam[k] = [round(c, 6) for c in cam[k]]
        html = html[:m.start(1)] + json.dumps(s, separators=(",", ":")) + html[m.end(1):]
    return html


def is_lichtfeld_html(path):
    with open(path, "rb") as f:
        head = f.read(64 * 1024)
    return b"LichtFeld Studio Viewer" in head


def default_out(src):
    src = Path(src)
    return src.with_name(src.stem + "_zup.html")


def patch_file(src, dst=None, up="+z"):
    """Patch src and write to dst (default: <name>_zup.html). dst may equal src."""
    src = Path(src)
    dst = Path(dst) if dst else default_out(src)
    html = patch_text(src.read_text(encoding="utf-8"), up)
    tmp = dst.with_name(dst.name + ".tmp")
    tmp.write_text(html, encoding="utf-8")
    tmp.replace(dst)
    return dst


def patch_folder(folder, up="+z", overwrite=False):
    """Patch every LichtFeld HTML in folder (not recursive). Returns (done, skipped)."""
    done, skipped = [], []
    for p in sorted(Path(folder).glob("*.html")):
        if not is_lichtfeld_html(p):
            continue
        if not overwrite:
            if p.stem.endswith("_zup"):
                continue
            if default_out(p).exists():
                skipped.append((p, "_zup copy exists"))
                continue
        try:
            done.append(patch_file(p, p if overwrite else None, up))
        except AlreadyPatched as e:
            skipped.append((p, str(e)))
        except Exception as e:
            skipped.append((p, str(e)))
    return done, skipped


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="Make a LichtFeld HTML viewer export show Z up.")
    ap.add_argument("src", help="exported .html file")
    ap.add_argument("dst", nargs="?", help="output file (default: <name>_zup.html)")
    ap.add_argument("--up", default="+z", choices=["+z", "-z"],
                    help="+z: like LichtFeld with Up axis +Z (default); -z: data whose up is -Z")
    a = ap.parse_args(argv)
    try:
        out = patch_file(a.src, a.dst, a.up)
    except AlreadyPatched as e:
        print("nothing to do:", e)
        return 0
    print("written:", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Patch a LichtFeld HTML viewer export so a Z-up scene shows Z up.

Pure stdlib, usable from the plugin and from the command line:
    python zup_patch.py export.html [out.html]
"""
import json
import re
import sys
from pathlib import Path

OLD_ROT = "entity.setLocalEulerAngles(0, 0, 180);"
NEW_ROT = "entity.setLocalEulerAngles(90, 0, 0);"
_SETTINGS_RE = re.compile(r"settings:(\{.*?\})\n")


class AlreadyPatched(Exception):
    pass


def _conv(v):
    # old viewer frame o -> data (-ox, oy, -oz) -> new viewer frame (-ox, -oz, -oy)
    x, y, z = v
    return [-x, -z, -y]


def is_lichtfeld_html(path):
    with open(path, "rb") as f:
        head = f.read(64 * 1024)
    return b"LichtFeld Studio Viewer" in head


def patch_text(html):
    n = html.count(OLD_ROT)
    if n == 0:
        if NEW_ROT in html:
            raise AlreadyPatched("already Z-up")
        raise ValueError("viewer rotation not found (unknown viewer version?)")
    if n > 1:
        raise ValueError("viewer rotation found more than once")
    html = html.replace(OLD_ROT, NEW_ROT, 1)

    m = _SETTINGS_RE.search(html)
    if m:
        s = json.loads(m.group(1))
        cam = s.get("camera", {})
        for k in ("position", "target"):
            if k in cam:
                cam[k] = [round(c, 6) for c in _conv(cam[k])]
        html = html[:m.start(1)] + json.dumps(s, separators=(",", ":")) + html[m.end(1):]
    return html


def default_out(src):
    src = Path(src)
    return src.with_name(src.stem + "_zup.html")


def patch_file(src, dst=None):
    """Patch src and write to dst (default: <name>_zup.html). dst may equal src."""
    src = Path(src)
    dst = Path(dst) if dst else default_out(src)
    html = patch_text(src.read_text(encoding="utf-8"))
    tmp = dst.with_name(dst.name + ".tmp")
    tmp.write_text(html, encoding="utf-8")
    tmp.replace(dst)
    return dst


def patch_folder(folder):
    """Patch every unpatched LichtFeld HTML in folder (not recursive). Returns (done, skipped)."""
    done, skipped = [], []
    for p in sorted(Path(folder).glob("*.html")):
        if p.stem.endswith("_zup") or not is_lichtfeld_html(p):
            continue
        if default_out(p).exists():
            skipped.append((p, "_zup copy exists"))
            continue
        try:
            done.append(patch_file(p))
        except AlreadyPatched:
            skipped.append((p, "already Z-up"))
        except Exception as e:
            skipped.append((p, str(e)))
    return done, skipped


if __name__ == "__main__":
    out = patch_file(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print("written:", out)

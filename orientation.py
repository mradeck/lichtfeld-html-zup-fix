"""Find out whether a splat is stored upside down (up = -Z) and turn it over.

Drone captures are mostly a flat ground with buildings and trees standing on
it. Along the vertical axis most splats sit on the ground, and the long tail
of the distribution points to where "up" is. If that tail points to -Z, the
scene is upside down for LichtFeld's Up axis = +Z, and the orbit camera turns
it over on the first click.
"""
import numpy as np

import lichtfeld as lf

MAX_SAMPLES = 200_000
CONFIDENT = 0.25  # |score| above this counts as a clear result


def splat_nodes(selected_only=True):
    scene = lf.get_scene()
    if scene is None:
        return []
    splats = [n for n in scene.get_nodes() if n.type == lf.scene.NodeType.SPLAT]
    if not selected_only:
        return splats
    selected = set(lf.get_selected_node_names())
    chosen = [n for n in splats if n.name in selected]
    return chosen or splats


def _node_z(node):
    """Z of the node's splat centers in scene (data) coordinates, sampled."""
    sd = node.splat_data()
    if sd is None:
        return None
    means = np.asarray(sd.get_means().cpu().numpy(), dtype=np.float64)
    if means.ndim != 2 or len(means) == 0:
        return None
    if len(means) > MAX_SAMPLES:
        means = means[:: len(means) // MAX_SAMPLES]
    m = lf.get_node_transform(node.name) or [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    # column-major 4x4: row 2 is m[2], m[6], m[10], m[14]
    return means[:, 0] * m[2] + means[:, 1] * m[6] + means[:, 2] * m[10] + m[14]


def detect_up(nodes):
    """Return dict(up='+z'|'-z'|None, score, p1, p50, p99) for the given splat nodes together."""
    zs = [z for z in (_node_z(n) for n in nodes) if z is not None and len(z)]
    if not zs:
        return {"up": None, "score": 0.0}
    z = np.concatenate(zs)
    p1, p50, p99 = np.percentile(z, [1, 50, 99])
    span = p99 - p1
    score = float(((p99 - p50) - (p50 - p1)) / span) if span > 0 else 0.0
    up = "+z" if score > CONFIDENT else "-z" if score < -CONFIDENT else None
    return {"up": up, "score": score, "p1": float(p1), "p50": float(p50), "p99": float(p99)}


def flip_x180(nodes):
    """Rotate each node 180 degrees about the scene X axis (undoable, one step per node)."""
    names = []
    for n in nodes:
        m = lf.get_node_transform(n.name)
        if m is None:
            continue
        m = list(m)
        for col in range(4):
            m[col * 4 + 1] = -m[col * 4 + 1]
            m[col * 4 + 2] = -m[col * 4 + 2]
        lf.set_node_transform(n.name, m, record_history=True)
        names.append(n.name)
    return names

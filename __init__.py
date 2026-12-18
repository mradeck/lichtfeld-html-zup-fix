"""HTML Z-up Fix plugin for LichtFeld Studio.

The HTML viewer export (v0.5.4.x) always loads the splat with a fixed
(0, 0, 180) rotation (COLMAP, Y down) and ignores the project's up axis.
This plugin exports HTML with Z up, or fixes HTML files exported before.
"""

import lichtfeld as lf

from .panels.zup_panel import HtmlZupPanel

_classes = [HtmlZupPanel]


def on_load():
    for cls in _classes:
        lf.register_class(cls)
    lf.log.info("HTML Z-up Fix plugin loaded")


def on_unload():
    for cls in reversed(_classes):
        lf.unregister_class(cls)
    lf.log.info("HTML Z-up Fix plugin unloaded")

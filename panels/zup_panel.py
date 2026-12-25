"""Panel: turn upside-down splats over, export HTML with Z up, fix existing HTML exports."""

import webbrowser
from pathlib import Path

import lichtfeld as lf

from .. import i18n, orientation, zup_patch

_PLUGIN = "html_zup_fix"
_HANDLER = "html_zup_fix.export_watch"
_FAIL = ("error", "failed", "failure", "cancelled", "canceled")

# One button per direction, so the choice cannot differ from what gets exported.
_EXPORT_BUTTONS = [("export_+z", "+z"), ("export_-z", "-z"), ("export_auto", None)]
_FIX_BUTTONS = [("fix_+z", "+z"), ("fix_-z", "-z")]

_WHITE = (1.0, 1.0, 1.0, 1.0)
_GREEN = (0.2, 1.0, 0.2, 1.0)
_YELLOW = (1.0, 0.8, 0.2, 1.0)
_RED = (1.0, 0.3, 0.3, 1.0)


def _load_language():
    """Saved choice, else LichtFeld's own language if we have it, else English."""
    codes = [code for code, _ in i18n.LANGUAGES]
    try:
        lang = lf.plugins.settings(_PLUGIN).get("language")
        if lang not in codes:
            lang = str(lf.ui.get_current_language())[:2].lower()
    except Exception:
        lang = None
    return lang if lang in codes else "en"


def _shorten(name, limit=52):
    """Cut long file names in the middle so they fit on a button."""
    if len(name) <= limit:
        return name
    tail = limit // 2
    return f"{name[:limit - tail - 1]}…{name[-tail:]}"


class HtmlZupPanel(lf.ui.Panel):
    id = "html_zup_fix.main_panel"
    label = "HTML Z-up"
    space = lf.ui.PanelSpace.MAIN_PANEL_TAB
    order = 70
    update_policy = "interval"  # v0.5.5 defaults to "dirty" and would show a stale status
    update_interval_ms = 500

    def __init__(self):
        self._lang = _load_language()
        self._path = ""
        self._overwrite = False
        self._status = None       # (text key, arguments), translated when drawn
        self._color = _WHITE
        self._pending = None      # (export path, up) we are waiting for
        self._seen_active = False
        self._dirty = False
        self._last = None         # last exported or fixed HTML file
        self._detected = None     # (scene generation, node names, result)

    def _t(self, key, **args):
        return i18n.text(self._lang, key, **args)

    # ── UI ───────────────────────────────────────────────────────────────
    # LichtFeld v0.5.5 scrambles the layout when widgets appear or disappear
    # between frames (buttons end up in the wrong section). So draw() always
    # emits the same widgets in the same order; only their texts change.
    def draw(self, ui):
        t = self._t
        scale = ui.get_dpi_scale()

        # Language
        for i, (code, name) in enumerate(i18n.LANGUAGES):
            if i:
                ui.same_line()
            mark = "● " if code == self._lang else "○ "
            if ui.button(f"{mark}{name}##zup_lang_{code}", (110 * scale, 0)):
                self._set_language(code)

        try:
            axis = lf.get_navigation_up_axis()
        except Exception:
            axis = "?"
        ui.text_disabled(t("axis", axis=axis))

        # Orientation
        ui.label(t("orientation"))
        nodes = orientation.splat_nodes()
        res = self._detection(nodes) if nodes else None
        if not nodes:
            found = t("no_splat")
        elif res is None:
            found = t("not_detected")
        else:
            found = t("detected", up=res["up"], score=res["score"])
        ui.text_wrapped(found)
        if ui.button(t("detect") + "##zup_detect", (-1, 0)) and nodes:
            self._detect(nodes, force=True)
        if ui.button_styled(t("flip") + "##zup_flip", "primary", (-1, 30 * scale)) and nodes:
            self._flip(nodes)
        ui.text_disabled(t("flip_hint"))

        ui.spacing()
        ui.separator()
        ui.spacing()

        # Export
        ui.label(t("export"))
        ui.text_disabled(t("export_hint"))
        busy = self._pending is not None
        for key, up in _EXPORT_BUTTONS:
            if ui.button_styled(f"{t(key)}##zup_{key}", "primary", (-1, 32 * scale)) and not busy:
                self._start_export(up)

        ui.spacing()
        ui.separator()
        ui.spacing()

        # Result of the last export or fix, with the file to click on
        ui.label(t("result"))
        ui.text_colored(t(self._status[0], **self._status[1]) if self._status else t("no_result"), self._color)
        text = t("open_html", name=_shorten(self._last.name)) if self._last else t("open_none")
        if ui.button_styled(text + "##zup_open_html", "success", (-1, 36 * scale)):
            self._open_last(folder=False)
        if ui.button(t("open_folder") + "##zup_open_folder", (-1, 0)):
            self._open_last(folder=True)

        ui.spacing()
        ui.separator()
        ui.spacing()

        # Existing files
        ui.label(t("fix"))
        ui.text_disabled(t("fix_path"))
        changed, val = ui.input_text("##zup_path", self._path)
        if changed:
            self._path = val.strip().strip('"')
        if ui.button(t("choose_folder") + "##zup_choose", (-1, 0)):
            folder = lf.ui.open_folder_dialog(title=t("folder_title"))
            if folder:
                self._path = folder
        ui.text_disabled(t("fix_hint"))
        ui.label(t("overwrite"))  # a checkbox keeps its first label when the language changes
        changed, val = ui.checkbox("##zup_overwrite", self._overwrite)
        if changed:
            self._overwrite = val
        for key, up in _FIX_BUTTONS:
            if ui.button_styled(f"{t(key)}##zup_{key}", "secondary", (-1, 28 * scale)):
                self._fix_existing(up)


    def on_update(self, doc):
        # v0.5.5 redraws the panel only when this returns True (or on input).
        changed, self._dirty = self._dirty, False
        return changed

    def _redraw(self):
        self._dirty = True
        redraw = getattr(lf.ui, "request_redraw", None)  # not in every version
        if callable(redraw):
            redraw()

    def _set_language(self, code):
        self._lang = code
        self._redraw()
        try:
            lf.plugins.settings(_PLUGIN).set("language", code)
        except Exception as e:
            lf.log.error(f"[HTML Z-up] could not save the language: {e}")

    # ── Orientation ──────────────────────────────────────────────────────
    def _detection(self, nodes):
        key = (lf.get_scene_generation(), tuple(n.name for n in nodes))
        if self._detected is None or self._detected[0] != key:
            return None
        return self._detected[1]

    def _detect(self, nodes, force=False):
        key = (lf.get_scene_generation(), tuple(n.name for n in nodes))
        if not force and self._detected is not None and self._detected[0] == key:
            return self._detected[1]
        try:
            res = orientation.detect_up(nodes)
        except Exception as e:
            lf.log.error(f"[HTML Z-up] detection failed: {e}")
            res = {"up": None, "score": 0.0}
        self._detected = (key, res)
        self._redraw()
        return res

    def _flip(self, nodes):
        try:
            names = orientation.flip_x180(nodes)
        except Exception as e:
            self._set(_RED, "flip_failed", error=e)
            return
        self._detected = None
        self._set(_GREEN, "flipped", names=", ".join(names))
        lf.log.info(f"[HTML Z-up] flipped 180 deg about X: {names}")

    # ── Export ───────────────────────────────────────────────────────────
    def _start_export(self, up):
        nodes = orientation.splat_nodes()
        if not nodes:
            self._set(_RED, "no_splat")
            return
        if up is None:
            up = self._detect(nodes, force=True)["up"]
            if up is None:
                self._set(_YELLOW, "ambiguous")
                return
        path = lf.ui.save_html_file_dialog(default_name=nodes[0].name)
        if not path:
            return
        if not path.lower().endswith(".html"):
            path += ".html"
        sd = nodes[0].splat_data()
        sh = sd.max_sh_degree if sd is not None else 3
        try:
            lf.export_scene(3, path, [n.name for n in nodes], sh)
        except Exception as e:
            self._set(_RED, "export_failed", error=e)
            return
        self._pending = (path, up)
        self._seen_active = False
        self._set(_YELLOW, "exporting", percent=0)
        lf.add_draw_handler(_HANDLER, self._watch_export)

    def _watch_export(self, context):
        if self._pending is None:
            return
        st = lf.ui.get_export_state()
        if st.get("active"):
            self._seen_active = True
            self._set(_YELLOW, "exporting", percent=int(st.get("progress", 0) * 100))
            return
        outcome = str(st.get("outcome", "")).lower()
        if not self._seen_active and outcome in ("", "idle"):
            return  # export not started yet
        (path, up), self._pending = self._pending, None
        lf.remove_draw_handler(_HANDLER)
        if st.get("error") or outcome in _FAIL:
            self._set(_RED, "export_failed", error=st.get("error") or outcome)
            return
        try:
            self._last = zup_patch.patch_file(path, path, up)
            self._set(_GREEN, "exported", up=up, name=self._last.name)
            lf.log.info(f"[HTML Z-up] exported and patched {path} ({up})")
        except Exception as e:
            self._set(_RED, "patch_failed", error=e)
            lf.log.error(f"[HTML Z-up] {e}")

    def _open_last(self, folder):
        """Open the last file in the default browser, or show it in the file manager."""
        if self._last is None:
            self._set(_YELLOW, "nothing_to_open")
            return
        if not self._last.is_file():
            self._set(_RED, "file_gone", name=self._last.name)
            return
        path = self._last.resolve()
        try:
            if folder:
                opened = lf.ui.reveal_in_file_manager(str(path))
            else:
                opened = webbrowser.open(path.as_uri())
            if not opened:
                raise OSError(path.name)
        except Exception as e:
            self._set(_RED, "open_failed", error=e)
            lf.log.error(f"[HTML Z-up] {e}")

    # ── Fix existing files ───────────────────────────────────────────────
    def _fix_existing(self, up):
        p = Path(self._path) if self._path else None
        if not p or not p.exists():
            self._set(_RED, "no_path")
            return
        try:
            if p.is_dir():
                done, skipped = zup_patch.patch_folder(p, up, self._overwrite)
                if done:
                    self._last = done[-1]
                self._set(_GREEN if done else _YELLOW, "folder_done", done=len(done), skipped=len(skipped))
                for f, why in skipped:
                    lf.log.info(f"[HTML Z-up] skipped {f}: {why}")
            else:
                self._last = zup_patch.patch_file(p, p if self._overwrite else None, up)
                self._set(_GREEN, "saved", name=self._last.name)
        except zup_patch.AlreadyPatched:
            self._set(_YELLOW, "already", up=up)
        except Exception as e:
            self._set(_RED, "error", error=e)
            lf.log.error(f"[HTML Z-up] {e}")

    def _set(self, color, key, **args):
        self._status = (key, args)
        self._color = color
        self._redraw()

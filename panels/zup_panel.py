"""Panel: HTML export with Z up, and fixer for existing HTML exports."""

import os
from pathlib import Path

import lichtfeld as lf

from .. import zup_patch

_HANDLER = "html_zup_fix.export_watch"
_FAIL = ("error", "failed", "failure", "cancelled", "canceled")


def _splat_nodes():
    scene = lf.get_scene()
    if scene is None:
        return []
    splats = [n for n in scene.get_nodes() if n.type == lf.scene.NodeType.SPLAT]
    selected = set(lf.get_selected_node_names())
    chosen = [n for n in splats if n.name in selected]
    return chosen or splats


class HtmlZupPanel(lf.ui.Panel):
    id = "html_zup_fix.main_panel"
    label = "HTML Z-up"
    space = lf.ui.PanelSpace.MAIN_PANEL_TAB
    order = 70
    update_interval_ms = 500

    def __init__(self):
        self._path = ""
        self._overwrite = False
        self._status = ""
        self._color = (1.0, 1.0, 1.0, 1.0)
        self._pending = None      # export path we are waiting for
        self._seen_active = False

    # ── UI ───────────────────────────────────────────────────────────────
    def draw(self, ui):
        scale = ui.get_dpi_scale()
        try:
            axis = lf.get_navigation_up_axis()
        except Exception:
            axis = "?"
        ui.text_disabled(f"Projekt-Up-Achse: {axis}")
        ui.text_wrapped("Der eingebaute HTML-Export dreht die Szene immer auf Y-oben. "
                        "Hier wird mit Z oben exportiert.")
        ui.spacing()

        busy = self._pending is not None
        if ui.button_styled("HTML exportieren (Z oben)", "primary", (-1, 32 * scale)) and not busy:
            self._start_export()

        ui.spacing()
        ui.separator()
        ui.spacing()
        ui.label("Bestehende HTML korrigieren")
        ui.text_disabled("Datei oder Ordner (Pfad einfügen):")
        changed, val = ui.input_text("##zup_path", self._path)
        if changed:
            self._path = val.strip().strip('"')
        if ui.button("Ordner wählen...", (-1, 0)):
            folder = lf.ui.open_folder_dialog(title="Ordner mit HTML-Exporten")
            if folder:
                self._path = folder
        changed, val = ui.checkbox("Original überschreiben (sonst *_zup.html)", self._overwrite)
        if changed:
            self._overwrite = val
        if ui.button_styled("Korrigieren", "secondary", (-1, 28 * scale)):
            self._fix_existing()

        if self._status:
            ui.spacing()
            ui.text_colored(self._status, self._color)

    # ── Export ───────────────────────────────────────────────────────────
    def _start_export(self):
        nodes = _splat_nodes()
        if not nodes:
            self._set("Keine Splat-Szene geladen.", error=True)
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
            self._set(f"Export fehlgeschlagen: {e}", error=True)
            return
        self._pending = path
        self._seen_active = False
        self._set("Exportiere HTML...", warning=True)
        lf.add_draw_handler(_HANDLER, self._watch_export)

    def _watch_export(self, context):
        if self._pending is None:
            return
        st = lf.ui.get_export_state()
        if st.get("active"):
            self._seen_active = True
            self._set(f"Exportiere HTML... {int(st.get('progress', 0) * 100)} %", warning=True)
            return
        outcome = str(st.get("outcome", "")).lower()
        if not self._seen_active and outcome in ("", "idle"):
            return  # export not started yet
        path, self._pending = self._pending, None
        lf.remove_draw_handler(_HANDLER)
        if st.get("error") or outcome in _FAIL:
            self._set(f"Export fehlgeschlagen: {st.get('error') or outcome}", error=True)
            return
        try:
            zup_patch.patch_file(path, path)
            self._set(f"Fertig (Z oben): {path}", success=True)
            lf.log.info(f"[HTML Z-up] exported and patched {path}")
        except Exception as e:
            self._set(f"Export ok, Korrektur fehlgeschlagen: {e}", error=True)
            lf.log.error(f"[HTML Z-up] {e}")

    # ── Fix existing files ───────────────────────────────────────────────
    def _fix_existing(self):
        p = Path(self._path) if self._path else None
        if not p or not p.exists():
            self._set("Pfad nicht gefunden.", error=True)
            return
        try:
            if p.is_dir():
                if self._overwrite:
                    done, skipped = [], []
                    for f in sorted(p.glob("*.html")):
                        if zup_patch.is_lichtfeld_html(f):
                            try:
                                done.append(zup_patch.patch_file(f, f))
                            except zup_patch.AlreadyPatched:
                                skipped.append((f, "already Z-up"))
                else:
                    done, skipped = zup_patch.patch_folder(p)
                self._set(f"{len(done)} korrigiert, {len(skipped)} übersprungen.", success=bool(done),
                          warning=not done)
                for f, why in skipped:
                    lf.log.info(f"[HTML Z-up] skipped {f}: {why}")
            else:
                out = zup_patch.patch_file(p, p if self._overwrite else None)
                self._set(f"Gespeichert: {out}", success=True)
        except zup_patch.AlreadyPatched:
            self._set("Datei ist schon Z-oben.", warning=True)
        except Exception as e:
            self._set(f"Fehler: {e}", error=True)
            lf.log.error(f"[HTML Z-up] {e}")

    def _set(self, msg, *, success=False, warning=False, error=False):
        self._status = msg
        self._color = ((0.2, 1.0, 0.2, 1.0) if success else
                       (1.0, 0.8, 0.2, 1.0) if warning else
                       (1.0, 0.3, 0.3, 1.0) if error else (1.0, 1.0, 1.0, 1.0))

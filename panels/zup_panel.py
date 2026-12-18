"""Panel: turn upside-down splats over, export HTML with Z up, fix existing HTML exports."""

from pathlib import Path

import lichtfeld as lf

from .. import orientation, zup_patch

_HANDLER = "html_zup_fix.export_watch"
_FAIL = ("error", "failed", "failure", "cancelled", "canceled")

_UP_ITEMS = ["+Z oben", "-Z oben"]
_UP_KEYS = ["+z", "-z"]
_EXPORT_ITEMS = ["Auto"] + _UP_ITEMS
_EXPORT_KEYS = [None] + _UP_KEYS


def _up_text(up):
    return {"+z": "+Z oben", "-z": "-Z oben (kopfüber)"}.get(up, "unklar")


class HtmlZupPanel(lf.ui.Panel):
    id = "html_zup_fix.main_panel"
    label = "HTML Z-up"
    space = lf.ui.PanelSpace.MAIN_PANEL_TAB
    order = 70
    update_interval_ms = 500

    def __init__(self):
        self._path = ""
        self._overwrite = False
        self._export_idx = 0
        self._fix_idx = 1  # files exported before v26.12.2.0 came from upside-down data
        self._status = ""
        self._color = (1.0, 1.0, 1.0, 1.0)
        self._pending = None      # (export path, up) we are waiting for
        self._seen_active = False
        self._detected = None     # (scene generation, node names, result)

    # ── UI ───────────────────────────────────────────────────────────────
    def draw(self, ui):
        scale = ui.get_dpi_scale()
        try:
            axis = lf.get_navigation_up_axis()
        except Exception:
            axis = "?"
        ui.text_disabled(f"Projekt-Up-Achse: {axis}")

        # Orientation
        ui.label("Ausrichtung des Splats")
        nodes = orientation.splat_nodes()
        if not nodes:
            ui.text_disabled("Keine Splat-Szene geladen.")
        else:
            res = self._detection(nodes)
            if res is not None:
                ui.text_wrapped(f"Erkannt: {_up_text(res['up'])} (Wert {res['score']:+.2f})")
            if ui.button("Erkennen", (-1, 0)):
                self._detect(nodes, force=True)
            if ui.button_styled("Richtig herum drehen (180° um X)", "primary", (-1, 30 * scale)):
                self._flip(nodes)
            ui.text_disabled("Dreht den Splat um 180° um X, damit +Z oben ist. Rückgängig mit Strg+Z. "
                             "Danach Projekt speichern.")

        ui.spacing()
        ui.separator()
        ui.spacing()

        # Export
        ui.label("HTML exportieren")
        changed, idx = ui.combo("Oben##zup_export_up", self._export_idx, _EXPORT_ITEMS)
        if changed:
            self._export_idx = idx
        ui.text_disabled("Auto erkennt die Ausrichtung. +Z oben: wie in LichtFeld mit Up axis +Z. "
                         "-Z oben: für Daten, die noch kopfüber stehen.")
        busy = self._pending is not None
        if ui.button_styled("HTML exportieren (Z oben)", "primary", (-1, 32 * scale)) and not busy:
            self._start_export()

        ui.spacing()
        ui.separator()
        ui.spacing()

        # Existing files
        ui.label("Bestehende HTML korrigieren")
        ui.text_disabled("Datei oder Ordner (Pfad einfügen):")
        changed, val = ui.input_text("##zup_path", self._path)
        if changed:
            self._path = val.strip().strip('"')
        if ui.button("Ordner wählen...", (-1, 0)):
            folder = lf.ui.open_folder_dialog(title="Ordner mit HTML-Exporten")
            if folder:
                self._path = folder
        changed, idx = ui.combo("Oben##zup_fix_up", self._fix_idx, _UP_ITEMS)
        if changed:
            self._fix_idx = idx
        ui.text_disabled("Exporte bis Version v26.12.1.0 brauchen meist -Z oben. Steht eine korrigierte Datei "
                         "kopfüber, mit der anderen Einstellung nochmal korrigieren.")
        changed, val = ui.checkbox("Original überschreiben (sonst *_zup.html)", self._overwrite)
        if changed:
            self._overwrite = val
        if ui.button_styled("Korrigieren", "secondary", (-1, 28 * scale)):
            self._fix_existing()

        if self._status:
            ui.spacing()
            ui.text_colored(self._status, self._color)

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
        return res

    def _flip(self, nodes):
        try:
            names = orientation.flip_x180(nodes)
        except Exception as e:
            self._set(f"Drehen fehlgeschlagen: {e}", error=True)
            return
        self._detected = None
        self._set(f"Gedreht: {', '.join(names)}. Kamera mit H zurücksetzen, Projekt speichern.",
                  success=True)
        lf.log.info(f"[HTML Z-up] flipped 180 deg about X: {names}")

    # ── Export ───────────────────────────────────────────────────────────
    def _start_export(self):
        nodes = orientation.splat_nodes()
        if not nodes:
            self._set("Keine Splat-Szene geladen.", error=True)
            return
        up = _EXPORT_KEYS[self._export_idx]
        if up is None:
            up = self._detect(nodes, force=True)["up"]
            if up is None:
                self._set("Ausrichtung nicht eindeutig erkannt. Bitte +Z oder -Z wählen.", warning=True)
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
        self._pending = (path, up)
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
        (path, up), self._pending = self._pending, None
        lf.remove_draw_handler(_HANDLER)
        if st.get("error") or outcome in _FAIL:
            self._set(f"Export fehlgeschlagen: {st.get('error') or outcome}", error=True)
            return
        try:
            zup_patch.patch_file(path, path, up)
            self._set(f"Fertig ({_up_text(up)}): {path}", success=True)
            lf.log.info(f"[HTML Z-up] exported and patched {path} ({up})")
        except Exception as e:
            self._set(f"Export ok, Korrektur fehlgeschlagen: {e}", error=True)
            lf.log.error(f"[HTML Z-up] {e}")

    # ── Fix existing files ───────────────────────────────────────────────
    def _fix_existing(self):
        p = Path(self._path) if self._path else None
        if not p or not p.exists():
            self._set("Pfad nicht gefunden.", error=True)
            return
        up = _UP_KEYS[self._fix_idx]
        try:
            if p.is_dir():
                done, skipped = zup_patch.patch_folder(p, up, self._overwrite)
                self._set(f"{len(done)} korrigiert, {len(skipped)} übersprungen.", success=bool(done),
                          warning=not done)
                for f, why in skipped:
                    lf.log.info(f"[HTML Z-up] skipped {f}: {why}")
            else:
                out = zup_patch.patch_file(p, p if self._overwrite else None, up)
                self._set(f"Gespeichert: {out}", success=True)
        except zup_patch.AlreadyPatched:
            self._set(f"Datei ist schon {_up_text(up)}.", warning=True)
        except Exception as e:
            self._set(f"Fehler: {e}", error=True)
            lf.log.error(f"[HTML Z-up] {e}")

    def _set(self, msg, *, success=False, warning=False, error=False):
        self._status = msg
        self._color = ((0.2, 1.0, 0.2, 1.0) if success else
                       (1.0, 0.8, 0.2, 1.0) if warning else
                       (1.0, 0.3, 0.3, 1.0) if error else (1.0, 1.0, 1.0, 1.0))

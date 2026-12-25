"""Panel texts in German and English."""

LANGUAGES = [("de", "Deutsch"), ("en", "English")]

TEXTS = {
    "de": {
        "axis": "Projekt-Up-Achse: {axis}",
        "orientation": "Ausrichtung des Splats",
        "no_splat": "Keine Splat-Szene geladen.",
        "not_detected": "Noch nicht erkannt.",
        "detected": "Erkannt: {up} (Wert {score:+.2f})",
        "detect": "Erkennen",
        "flip": "Richtig herum drehen (180° um X)",
        "flip_hint": "Dreht den Splat um 180° um X, damit +Z oben ist. Rückgängig mit Strg+Z. "
                     "Danach Projekt speichern.",
        "flipped": "Gedreht: {names}. Kamera mit H zurücksetzen, Projekt speichern.",
        "flip_failed": "Drehen fehlgeschlagen: {error}",
        "up_+z": "+Z oben",
        "up_-z": "-Z oben (kopfüber)",
        "up_none": "unklar",
        "export": "HTML exportieren",
        "export_hint": "Automatisch erkennt die Ausrichtung. +Z oben: wie in LichtFeld mit Up axis +Z. "
                       "-Z oben: für Daten, die noch kopfüber stehen.",
        "export_+z": "Exportieren: +Z oben",
        "export_-z": "Exportieren: -Z oben",
        "export_auto": "Exportieren: automatisch",
        "ambiguous": "Ausrichtung nicht eindeutig erkannt. Bitte mit +Z oder -Z exportieren.",
        "exporting": "Exportiere HTML... {percent} %",
        "export_failed": "Export fehlgeschlagen: {error}",
        "exported": "Fertig ({up}): {name}",
        "patch_failed": "Export ok, Korrektur fehlgeschlagen: {error}",
        "result": "Ergebnis",
        "no_result": "Noch nichts exportiert.",
        "open_html": "Öffnen: {name}",
        "open_none": "Öffnen (noch keine Datei)",
        "open_folder": "Im Ordner anzeigen",
        "nothing_to_open": "Noch keine Datei zum Öffnen. Bitte zuerst exportieren.",
        "file_gone": "Datei nicht mehr vorhanden: {name}",
        "open_failed": "Öffnen fehlgeschlagen: {error}",
        "fix": "Bestehende HTML korrigieren",
        "fix_path": "Datei oder Ordner (Pfad einfügen):",
        "choose_folder": "Ordner wählen...",
        "folder_title": "Ordner mit HTML-Exporten",
        "fix_hint": "Exporte bis Version v26.12.1.0 brauchen meist -Z oben. Steht eine korrigierte Datei "
                    "kopfüber, mit der anderen Einstellung nochmal korrigieren. Ohne Überschreiben "
                    "entsteht daneben eine *_zup.html.",
        "overwrite": "Original überschreiben:",
        "fix_+z": "Korrigieren: +Z oben",
        "fix_-z": "Korrigieren: -Z oben",
        "no_path": "Pfad nicht gefunden.",
        "folder_done": "{done} korrigiert, {skipped} übersprungen.",
        "saved": "Gespeichert: {name}",
        "already": "Datei ist schon {up}.",
        "error": "Fehler: {error}",
    },
    "en": {
        "axis": "Project up axis: {axis}",
        "orientation": "Splat orientation",
        "no_splat": "No splat scene loaded.",
        "not_detected": "Not detected yet.",
        "detected": "Detected: {up} (score {score:+.2f})",
        "detect": "Detect",
        "flip": "Turn right side up (180° about X)",
        "flip_hint": "Rotates the splat 180° about X so that +Z is up. Undo with Ctrl+Z. "
                     "Save the project afterwards.",
        "flipped": "Rotated: {names}. Reset the camera with H, then save the project.",
        "flip_failed": "Rotation failed: {error}",
        "up_+z": "+Z up",
        "up_-z": "-Z up (upside down)",
        "up_none": "unclear",
        "export": "Export HTML",
        "export_hint": "Automatic detects the orientation. +Z up: as in LichtFeld with Up axis +Z. "
                       "-Z up: for data still stored upside down.",
        "export_+z": "Export: +Z up",
        "export_-z": "Export: -Z up",
        "export_auto": "Export: automatic",
        "ambiguous": "Orientation could not be detected clearly. Please export with +Z or -Z.",
        "exporting": "Exporting HTML... {percent} %",
        "export_failed": "Export failed: {error}",
        "exported": "Done ({up}): {name}",
        "patch_failed": "Export ok, fix failed: {error}",
        "result": "Result",
        "no_result": "Nothing exported yet.",
        "open_html": "Open: {name}",
        "open_none": "Open (no file yet)",
        "open_folder": "Show in folder",
        "nothing_to_open": "No file to open yet. Please export first.",
        "file_gone": "File no longer exists: {name}",
        "open_failed": "Could not open: {error}",
        "fix": "Fix existing HTML",
        "fix_path": "File or folder (paste a path):",
        "choose_folder": "Choose folder...",
        "folder_title": "Folder with HTML exports",
        "fix_hint": "Exports up to version v26.12.1.0 mostly need -Z up. If a fixed file is "
                    "upside down, fix it again with the other setting. Without overwriting, the "
                    "result is saved next to it as *_zup.html.",
        "overwrite": "Overwrite original:",
        "fix_+z": "Fix: +Z up",
        "fix_-z": "Fix: -Z up",
        "no_path": "Path not found.",
        "folder_done": "{done} fixed, {skipped} skipped.",
        "saved": "Saved: {name}",
        "already": "File is already {up}.",
        "error": "Error: {error}",
    },
}


def text(lang, key, **args):
    """Text for key. An 'up' argument ('+z', '-z' or None) is translated too."""
    table = TEXTS.get(lang, TEXTS["en"])
    if "up" in args:
        args["up"] = table["up_" + (args["up"] or "none")]
    return table[key].format(**args)

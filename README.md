# Blackbox Storage

Retro-Terminalprogramm zum Verwalten eines Elektroniklagers und von Projekten
mit SQLite-Datenbank und lokalem HTML-Dashboard.

## Schnellstart

Benötigt Python 3.10 oder neuer; externe Pakete sind nicht erforderlich.

```bash
python blackbox_storage_boxes_v4_1.py
```

Beim ersten Start entstehen `storage.db` und `dashboard.html` im Projektordner.
Eine leere Datenbank erhält drei generische Demo-Einträge. Eigene Bestände können
danach im Programm eingegeben oder als CSV importiert werden. Bestehende
Datenbanken werden durch die Demo-Einträge nicht verändert.

Optional lassen sich Datenbank und Dashboard mit `BBS_DB` und `BBS_DASH`
umleiten. Beispiel PowerShell:

```powershell
$Env:BBS_DB = "C:\Daten\storage.db"
$Env:BBS_DASH = "C:\Daten\dashboard.html"
```

## Funktionen

- Bestand suchen, anlegen, bearbeiten, Mengen ändern und löschen
- Projekte/Baugruppen mit Lagerteilen verknüpfen
- CSV-Export und CSV-Import
- lokales HTML-Dashboard

Der CSV-Import überspringt IDs, die bereits in der Datenbank stehen, sowie
inhaltlich identische Zeilen. Neue Zeilen können eine leere ID haben. Mengen und
Mindestbestände dürfen nicht negativ sein.

## Dateien

- `blackbox_storage_boxes_v4_1.py` — gepflegte Programmversion
- `blackbox_storage_boxes.py` und `Code_erklarung.py` — ältere eigenständige
  Versionen; für neue Nutzung bitte die v4.1-Datei starten
- `storage.db`, `dashboard.html`, `export_items.csv`, `import_items.csv` —
  lokale Laufzeit- und Datendateien; nicht einchecken

Das Repository enthält derzeit keine Lizenzdatei. Eine Lizenz ist noch
festzulegen.

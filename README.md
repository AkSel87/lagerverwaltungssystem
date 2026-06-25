BLACKBOX STORAGE 

Retro-grünes **Inventar- und Projekt-Tracking** für deine Elektronik-Boxen (BOX 1–4).  
Terminal-Menüs für schnelles Arbeiten, plus ein HTML-Dashboard im **C64-Look**.

> Single-file app – keine externen Abhängigkeiten außer Python 3.x.

🚀 Schnellstart

bash
# 1) Python 3.x vorhanden? Dann einfach starten:
python blackbox_storage_boxes_v4_1_kommentiert.py

# Optional: eigene Pfade setzen (z. B. in PowerShell/Bash)
# Datenbank-Datei:
#   $Env:BBS_DB="C:\pfad\zu\storage.db"      |  export BBS_DB="/pfad/storage.db"
# Dashboard-Datei:
#   $Env:BBS_DASH="C:\pfad\dashboard.html"   |  export BBS_DASH="/pfad/dashboard.html"


Beim **ersten Start** wird automatisch:

- `storage.db` (SQLite) angelegt
- dein kompletter **Startbestand** für BOX 1–4 eingetragen
- das **Dashboard** geöffnet

🧭 Menüs

Hauptmenu
1) Lager anzeigen
2) Suchen
3) Neues Teil hinzufügen
4) Menge ändern
5) Teil bearbeiten
6) Teil löschen
7) Dashboard öffnen
8) Projekte / Baugruppen
9) CSV Export/Import
10) Beenden


Projekte / Baugruppen
1) Projekte anzeigen
2) Projekt anlegen
3) Projekt löschen
4) Projekt anzeigen (mit Teilen)
5) Teil zu Projekt hinzufügen
6) Teil aus Projekt entfernen
7) Zurück

CSV
1) Exportieren     -> export_items.csv
2) Importieren     <- import_items.csv
3) Zurück

🗂️ Datenmodell

- items – einzelne Lagerteile  
- assemblies – Projekte/Baugruppen  
- assembly_items – Verknüpfung *Projekt ⇄ Teil* (mit Menge)

Alle Tabellen liegen in der Datei **`storage.db`** (SQLite).

🌐 Dashboard (HTML)

- Datei: **`dashboard.html`**
- Inhalt:
  - Statistik (Gesamtteile, Projekte, Letzte Änderung, Jetzt)
  - Tabelle **Lagerteile** (alle Spalten)
  - Tabelle **Projekte/Baugruppen** (Stücklisten: *Name × Menge @ Ort*)
- Retro-Design (grün/schwarz) in reinem CSS, keine Frameworks nötig.

📥 CSV Import/Export

Export: erzeugt `export_items.csv` mit Spalten:

id,name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at


Import: liest `import_items.csv`.  
Nur **neue** Reihen werden eingefügt; vorhandene Items bleiben unverändert.

> Tipp: Für Bulk-Änderungen exportieren → in Excel/LibreOffice bearbeiten → als `import_items.csv` speichern → importieren.

🔧 Anforderungen

- Python 3.8+
- Keine externen Pakete

> Windows: Für saubere Umlaute die Konsole auf UTF‑8 stellen (optional):  
> `chcp 65001`

🧪 Entwickeln & Struktur

.
├── blackbox_storage_boxes_v4_1_kommentiert.py   # Hauptprogramm (stark kommentiert)
├── README.md
├── .gitignore
├── storage.db            # (laufzeit) Datenbank, wird NICHT eingecheckt
├── dashboard.html        # (laufzeit) Dashboard, kann ignoriert werden
├── export_items.csv      # (optional) Exportdatei
└── import_items.csv      # (optional) Importvorlage

Empfohlener Git-Workflow
bash
git init
git add blackbox_storage_boxes_v4_1_kommentiert.py README.md .gitignore
git commit -m "Initial Commit: BlackBox Storage v4.1 (commented)"

🛡️ Backup & Wiederherstellung

- Backup: einfach die Datei `storage.db` kopieren.
- Restore: `storage.db` zurück kopieren und Programm starten.

❓Troubleshooting

- Dashboard zeigt nichts an?
  Datei `dashboard.html` mit Doppelklick öffnen oder im Menü `7` neu bauen.

- **Umlaute/Sonderzeichen komisch?**  
  Konsole/Terminal auf UTF‑8 stellen. Unter Windows: `chcp 65001`.

- **Import meldet „Zeile X übersprungen“?**  
  Die CSV-Zeile hat falsche Werte (z. B. Text in einer Zahlenspalte). In Excel prüfen.

🤝 Lizenz & Beiträge

- Lizenz: MIT (oder anpassen, falls gewünscht)
- Pull Requests & Issues willkommen.

> Made with ❤️ for Sekko's Makerspace.

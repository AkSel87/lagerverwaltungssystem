#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BLACKBOX STORAGE — SEKKO (kommentierte Version)
===============================================
Ziel:
- Dein Lager (BOX 1–4) digital verwalten
- Projekte/Baugruppen anlegen und mit Teilen verknüpfen
- Dashboard im Retro-Look (grün/schwarz) erzeugen
- Alles in einer SQLite-Datenbank speichern (storage.db)

Wie lesen:
- Oben stehen Einstellungen
- Dann kommt das Datenbank-Schema (Tabellen)
- Danach: Funktionen für Lagerteile (Items)
- Danach: Funktionen für Projekte (Assemblies)
- Danach: Dashboard (HTML erzeugen)
- Zum Schluss: Die Menüs (Hauptmenü + Untermenüs)
"""

# ------------------------------ #
# 1) IMPORTE (Werkzeugkasten)    #
# ------------------------------ #

import os              # für Umgebungsvariablen & Dateien/Ordner
import sqlite3         # kleine, schnelle Datenbank (liegt in einer Datei)
import webbrowser      # um die HTML-Datei im Browser zu öffnen
import datetime as dt  # Datum/Zeit (z. B. "2025-10-20 21:30:00")
import csv             # CSV-Dateien importieren/exportieren
from pathlib import Path  # praktisches Arbeiten mit Pfaden

# ------------------------------ #
# 2) GRUND-EINSTELLUNGEN         #
# ------------------------------ #

# Falls du später andere Dateinamen willst, kannst du per Umgebungsvariable überschreiben.
# Sonst nehmen wir einfach die Standardnamen.
DB_FILE   = os.environ.get("BBS_DB", "storage.db")           # Datenbank-Datei
DASHBOARD = os.environ.get("BBS_DASH", "dashboard.html")     # HTML-Dashboard

# Kurze Hilfsfunktion: aktuelles Datum/Zeit als lesbarer Text
def now_iso():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# Verbindung zur Datenbank öffnen (und so einstellen, dass wir Spalten per Namen lesen können)
def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # dann geht row['name'] statt row[0]
    return conn


# ---------------------------------------- #
# 3) DATENBANK-SCHEMA (Tabellen anlegen)   #
# ---------------------------------------- #
# Erklärung:
# - items:    deine einzelnen Lagerteile
# - assemblies:   deine Projekte/Baugruppen (z. B. "WLAN-Scanner")
# - assembly_items:  Verknüpfung zwischen Projekt und Teil (z. B. Projekt X braucht Teil Y × 3)

SCHEMA = """
CREATE TABLE IF NOT EXISTS items(
  id INTEGER PRIMARY KEY AUTOINCREMENT,  -- fortlaufende Nummer
  name TEXT NOT NULL,                    -- Name des Teils
  category TEXT,                         -- Kategorie (LED, Sensor, ...)
  location TEXT,                         -- Ort (z. B. "BOX 1")
  box TEXT,                              -- nochmal Ort, damit es in Tabellen klar ist
  qty INTEGER NOT NULL DEFAULT 1,        -- Menge
  unit TEXT,                             -- Einheit (Stk, m, etc.)
  notes TEXT,                            -- Notizen
  uses TEXT,                             -- wofür benutzt / Projekt
  tags TEXT,                             -- Schlagworte
  min_qty INTEGER NOT NULL DEFAULT 0,    -- Mindestbestand (Warnungen später möglich)
  updated_at TEXT NOT NULL               -- letzte Änderung
);
CREATE INDEX IF NOT EXISTS idx_items_name ON items(name);
CREATE INDEX IF NOT EXISTS idx_items_loc  ON items(location);

CREATE TABLE IF NOT EXISTS assemblies(
  id INTEGER PRIMARY KEY AUTOINCREMENT,  -- Projekt-ID
  name TEXT NOT NULL,                    -- Projektname
  notes TEXT,                            -- Notizen zum Projekt
  created_at TEXT NOT NULL,              -- wann angelegt
  updated_at TEXT NOT NULL               -- wann zuletzt geändert
);

CREATE TABLE IF NOT EXISTS assembly_items(
  id INTEGER PRIMARY KEY AUTOINCREMENT,  -- Verknüpfung-ID
  assembly_id INTEGER NOT NULL,          -- zu welchem Projekt gehört das
  item_id INTEGER NOT NULL,              -- welches Teil
  qty INTEGER NOT NULL DEFAULT 1,        -- wie viele Stück davon
  FOREIGN KEY(assembly_id) REFERENCES assemblies(id) ON DELETE CASCADE,
  FOREIGN KEY(item_id) REFERENCES items(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_ai_asm ON assembly_items(assembly_id);
CREATE INDEX IF NOT EXISTS idx_ai_itm ON assembly_items(item_id);
"""

# Diese Funktion legt die Tabellen an, wenn die DB neu ist.
def init_db():
    conn = get_conn()
    with conn:
        conn.executescript(SCHEMA)
    conn.close()


# --------------------------------------------------- #
# 4) ERSTBEFÜLLUNG: DEIN ECHTES INVENTAR (BOX 1–4)   #
# --------------------------------------------------- #
# Diese Liste wird nur beim ALLERERSTEN Start benutzt (wenn die DB noch leer ist).
INITIAL_ITEMS = [
    # BOX 1 – Sensoren, Controller & LEDs
    ("Power Supply","Stromversorgung","BOX 1"),
    ("ULN2003","Treiber-IC","BOX 1"),
    ("ESP32 D1","Mikrocontroller","BOX 1"),
    ("LED Dioden","LED","BOX 1"),
    ("Distanz-Sensor","Sensor","BOX 1"),
    ("D1 Mini","Mikrocontroller","BOX 1"),
    ("Ampel LED","LED","BOX 1"),
    ("RGB LED","LED","BOX 1"),
    ("Bewegungs-Sensor","Sensor","BOX 1"),
    ("Temp-Sensor","Sensor","BOX 1"),
    ("Jumper Kabel","Kabel","BOX 1"),
    ("Joystick","Eingabe","BOX 1"),
    # BOX 2 – Bauteile & Module
    ("ESP8266","Mikrocontroller","BOX 2"),
    ("Widerstände 1M","Widerstand","BOX 2"),
    ("Widerstände 1k–6k","Widerstand","BOX 2"),
    ("LCD 2 Zeilen","Display","BOX 2"),
    ("NPN Transistoren","Transistor","BOX 2"),
    ("ELKOS (Elektrolyt-C)","Kondensator","BOX 2"),
    ("LED (Allgemein)","LED","BOX 2"),
    ("Servomotor","Aktoren","BOX 2"),
    ("NRF24L01","Funk 2.4GHz","BOX 2"),
    ("Widerstände 10R–200R","Widerstand","BOX 2"),
    ("Widerstände 330R–270k","Widerstand","BOX 2"),
    ("Widerstände 470R–680k","Widerstand","BOX 2"),
    # BOX 3 – Mikrocontroller & Displays
    ("Pico 2 + Adapter","Mikrocontroller","BOX 3"),
    ("LED Display","Display","BOX 3"),
    ("Jumper Kabel (2)","Kabel","BOX 3"),
    ("UNO Datenlogger","Shield/Modul","BOX 3"),
    ("SD Karte","Speicher","BOX 3"),
    ("LCD 4 Zeilen","Display","BOX 3"),
    ("D1 WiFi","Mikrocontroller","BOX 3"),
    ("NFC Chip","RFID/NFC","BOX 3"),
    ("NFC Set","RFID/NFC","BOX 3"),
    ("ESP32 + Adapter","Mikrocontroller","BOX 3"),
    ("UNO R3","Mikrocontroller","BOX 3"),
    # BOX 4 – Zubehör & Mechanik
    ("Pin Header","Steckverbinder","BOX 4"),
    ("Kondensator (gemischt)","Kondensator","BOX 4"),
    ("Potentiometer","Einsteller","BOX 4"),
    ("Jumper Set","Kabel","BOX 4"),
    ("Kabel Set","Kabel","BOX 4"),
    ("Breadboard Platten","Prototyping","BOX 4"),
    ("Motor","Aktoren","BOX 4"),
    ("Tastatur (Keypad)","Eingabe","BOX 4"),
    ("Verpackung","Zubehör","BOX 4"),
    ("Laderregler","Stromversorgung","BOX 4"),
    ("Verbinder","Steckverbinder","BOX 4"),
    ("USB-C Kabel","Kabel","BOX 4"),
]

# Diese Funktion trägt die Startteile nur ein, wenn "items" noch leer ist.
def seed_initial_inventory():
    conn = get_conn()
    with conn:
        c = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        if c == 0:  # DB ist leer → Startbestand eintragen
            now = now_iso()
            for n, cat, loc in INITIAL_ITEMS:
                conn.execute("""
                    INSERT INTO items(name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """, (n,cat,loc,loc,1,"Stk","", "", "", 0, now))
    conn.close()


# -------------------------------------- #
# 5) LAGER-FUNKTIONEN (Items im Terminal)#
# -------------------------------------- #

def list_inventory():
    """Zeigt alle Teile im Terminal als Tabelle."""
    conn = get_conn()
    rows = conn.execute("""
        SELECT id,name,category,location,box,qty,unit,min_qty,updated_at
        FROM items ORDER BY location,name
    """).fetchall()
    conn.close()
    if not rows:
        print("Keine Einträge."); return
    print("ID  | Name                         | Kategorie       | Ort    | Box    | Menge | Einh | Min | Geändert")
    print("-"*110)
    for r in rows:
        print(f"{r['id']:>3} | {r['name'][:27]:<27} | {(r['category'] or '-')[:14]:<14} | {(r['location'] or '-')[:6]:<6} | {(r['box'] or '-')[:6]:<6} | {r['qty']:>5} | {(r['unit'] or '-')[:4]:<4} | {r['min_qty']:>3} | {r['updated_at']}")

def search_items():
    """Sucht nach Namen, Kategorie, Ort, Notizen, Uses, Tags."""
    q = input("Suchbegriff (Name/Kategorie/Ort/Tags): ").strip()
    like = f"%{q}%"
    conn = get_conn()
    rows = conn.execute("""
        SELECT id,name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at
        FROM items
        WHERE name LIKE ? OR category LIKE ? OR location LIKE ? OR box LIKE ? OR notes LIKE ? OR uses LIKE ? OR tags LIKE ?
        ORDER BY location,name
    """, (like,like,like,like,like,like,like)).fetchall()
    conn.close()
    print(f"Treffer: {len(rows)}")
    for r in rows[:200]:
        print(f"[{r['id']}] {r['name']} | Kat:{r['category'] or '-'} | Ort:{r['location'] or '-'} | x{r['qty']} {r['unit'] or ''} | uses:{r['uses'] or '-'}")

def add_item():
    """Neues Teil anlegen (fragt dich im Terminal)."""
    name = input("Name*: ").strip()
    if not name: print("Abgebrochen (Name fehlt)."); return
    category = input("Kategorie: ").strip()
    location = input("Ort (BOX 1–4): ").strip() or "BOX 1"
    box = location
    try: qty = int(input("Menge (Standard=1): ").strip() or "1")
    except: qty = 1
    unit = input("Einheit (Standard=Stk): ").strip() or "Stk"
    notes = input("Notizen: ").strip()
    uses  = input("Uses/Projekt: ").strip()
    tags  = input("Tags (kommagetrennt): ").strip()
    try: min_qty = int(input("Mindestbestand (Standard=0): ").strip() or "0")
    except: min_qty = 0
    conn = get_conn()
    with conn:
        conn.execute("""
            INSERT INTO items(name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (name,category,location,box,qty,unit,notes,uses,tags,min_qty,now_iso()))
    conn.close(); print("✔ Gespeichert."); generate_dashboard(open_browser=False)

def change_quantity():
    """Menge eines Teils erhöhen oder verringern."""
    try: _id = int(input("ID des Teils: ").strip())
    except: print("Ungültige ID."); return
    mode = input("(+) erhöhen / (-) verringern? [+/-]: ").strip()
    try: delta = int(input("Anzahl: ").strip())
    except: print("Ungültige Anzahl."); return
    if mode == "-": delta = -abs(delta)
    else: delta = abs(delta)
    conn = get_conn()
    with conn:
        row = conn.execute("SELECT qty FROM items WHERE id=?", (_id,)).fetchone()
        if not row: print("ID nicht gefunden."); return
        new_qty = max(0, (row['qty'] or 0) + delta)
        conn.execute("UPDATE items SET qty=?, updated_at=? WHERE id=?", (new_qty, now_iso(), _id))
    conn.close(); print("✔ Menge aktualisiert."); generate_dashboard(open_browser=False)

def edit_item():
    """Teil bearbeiten (Name, Kategorie, Ort, Einheit, Notizen, Uses, Tags, Min)."""
    try: _id = int(input("ID des Teils: ").strip())
    except: print("Ungültige ID."); return
    conn = get_conn()
    r = conn.execute("SELECT * FROM items WHERE id=?", (_id,)).fetchone()
    if not r: print("ID nicht gefunden."); conn.close(); return
    print("Leer lassen = unverändert")
    name = input(f"Name [{r['name']}]: ").strip() or r['name']
    cat  = input(f"Kategorie [{r['category'] or ''}]: ").strip() or (r['category'] or '')
    loc  = input(f"Ort (BOX 1–4) [{r['location'] or ''}]: ").strip() or (r['location'] or 'BOX 1')
    box  = loc
    unit = input(f"Einheit [{r['unit'] or 'Stk'}]: ").strip() or (r['unit'] or 'Stk')
    notes= input(f"Notizen [{r['notes'] or ''}]: ").strip() or (r['notes'] or '')
    uses = input(f"Uses/Projekt [{r['uses'] or ''}]: ").strip() or (r['uses'] or '')
    tags = input(f"Tags [{r['tags'] or ''}]: ").strip() or (r['tags'] or '')
    try:
        min_qty = input(f"Min [{r['min_qty']}]: ").strip()
        min_qty = int(min_qty) if min_qty != "" else r['min_qty']
    except: min_qty = r['min_qty']
    with conn:
        conn.execute("""
            UPDATE items
            SET name=?, category=?, location=?, box=?, unit=?, notes=?, uses=?, tags=?, min_qty=?, updated_at=?
            WHERE id=?
        """, (name,cat,loc,box,unit,notes,uses,tags,min_qty,now_iso(),_id))
    conn.close(); print("✔ Aktualisiert."); generate_dashboard(open_browser=False)

def delete_item():
    """Teil löschen (per ID oder Namens-Suche)."""
    ident = input("ID (Zahl) ODER Namens-Teil: ").strip()
    if not ident: print("Abgebrochen."); return
    conn = get_conn()
    if ident.isdigit():
        rows = conn.execute("SELECT * FROM items WHERE id=?", (int(ident),)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM items WHERE name LIKE ?", (f"%{ident}%",)).fetchall()
    if not rows: print("Nichts gefunden."); conn.close(); return
    print("Kandidaten:")
    for r in rows:
        print(f" - [{r['id']}] {r['name']} (Ort:{r['location']}, x{r['qty']} {r['unit'] or ''})")
    ok = input("WIRKLICH löschen? (ja/nein): ").strip().lower()
    if ok not in ("ja","j","yes","y"):
        print("Abgebrochen."); conn.close(); return
    with conn:
        if ident.isdigit():
            conn.execute("DELETE FROM items WHERE id=?", (int(ident),))
        else:
            conn.execute("DELETE FROM items WHERE name LIKE ?", (f"%{ident}%",))
    conn.close(); print("✔ Gelöscht."); generate_dashboard(open_browser=False)


# -------------------------------------- #
# 6) CSV IMPORT / EXPORT (Excel-kompatibel)
# -------------------------------------- #

CSV_FIELDS = ["id","name","category","location","box","qty","unit","notes","uses","tags","min_qty","updated_at"]

def export_items(path="export_items.csv"):
    """Speichert alle Teile in eine CSV-Datei."""
    conn = get_conn()
    rows = conn.execute(f"SELECT {', '.join(CSV_FIELDS)} FROM items ORDER BY id").fetchall()
    conn.close()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(CSV_FIELDS)
        for r in rows:
            w.writerow([r[k] for k in CSV_FIELDS])
    print(f"✔ Exportiert nach {path}")

def import_items(path="import_items.csv"):
    """Liest eine CSV-Datei ein und fügt neue Teile hinzu (bestehende bleiben)."""
    if not os.path.exists(path):
        print(f"Datei nicht gefunden: {path}"); return
    conn = get_conn(); cnt = 0
    with open(path, newline="", encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f)):
            try:
                with conn:
                    conn.execute("""
                        INSERT INTO items(name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)
                    """, (
                        row.get("name"), row.get("category"), row.get("location"), row.get("box"),
                        int(row.get("qty") or 1), row.get("unit"), row.get("notes"), row.get("uses"),
                        row.get("tags"), int(row.get("min_qty") or 0), row.get("updated_at") or now_iso()
                    ))
                cnt += 1
            except Exception as e:
                print(f"Zeile {i+2} übersprungen: {e}")
    conn.close(); print(f"✔ {cnt} Items importiert."); generate_dashboard(open_browser=False)


# ------------------------------------------------ #
# 7) PROJEKTE/BAUGRUPPEN (Assemblies) — Terminal  #
# ------------------------------------------------ #

def list_projects():
    """Liste aller Projekte anzeigen."""
    conn = get_conn()
    rows = conn.execute("SELECT id,name,notes,updated_at FROM assemblies ORDER BY updated_at DESC, id DESC").fetchall()
    if not rows:
        print("Keine Projekte."); conn.close(); return
    print("ID  | Name                         | Geändert")
    print("-"*56)
    for r in rows:
        print(f"{r['id']:>3} | {r['name'][:27]:<27} | {r['updated_at']}")
    conn.close()

def create_project():
    """Neues Projekt/Baugruppe anlegen."""
    name = input("Projektname*: ").strip()
    if not name: print("Name fehlt."); return
    notes = input("Notizen: ").strip()
    conn = get_conn()
    with conn:
        conn.execute("INSERT INTO assemblies(name,notes,created_at,updated_at) VALUES (?,?,?,?)",
                     (name,notes,now_iso(),now_iso()))
    conn.close(); print("✔ Projekt angelegt."); generate_dashboard(open_browser=False)

def delete_project():
    """Projekt (und seine Verknüpfungen) löschen."""
    try: _id = int(input("Projekt-ID löschen: ").strip())
    except: print("Ungültige ID."); return
    conn = get_conn()
    with conn:
        conn.execute("DELETE FROM assembly_items WHERE assembly_id=?", (_id,))
        cur = conn.execute("DELETE FROM assemblies WHERE id=?", (_id,))
        print(f"✔ Gelöscht ({cur.rowcount}).")
    conn.close(); generate_dashboard(open_browser=False)

def show_project():
    """Projekt inkl. verknüpfter Teile anzeigen."""
    try: _id = int(input("Projekt-ID anzeigen: ").strip())
    except: print("Ungültige ID."); return
    conn = get_conn()
    proj = conn.execute("SELECT id,name,notes,updated_at FROM assemblies WHERE id=?", (_id,)).fetchone()
    if not proj:
        print("Projekt nicht gefunden."); conn.close(); return
    print(f"Projekt: {proj['name']}  |  {proj['updated_at']}")
    if proj["notes"]: print(f"Notizen: {proj['notes']}")
    rows = conn.execute("""
        SELECT ai.id, i.name, ai.qty, i.location
        FROM assembly_items ai
        JOIN items i ON ai.item_id = i.id
        WHERE ai.assembly_id=?
        ORDER BY i.name ASC
    """, (_id,)).fetchall()
    conn.close()
    if not rows:
        print("Keine Teile verknüpft."); return
    print("ID  | Teil                           | Menge | Ort")
    print("-"*56)
    for r in rows:
        print(f"{r['id']:>3} | {r['name'][:29]:<29} | {r['qty']:>5} | {r['location'] or '-'}")

def add_part_to_project():
    """Ein Teil (per Item-ID) mit einem Projekt verknüpfen (und Menge angeben)."""
    try:
        asm_id = int(input("Projekt-ID: ").strip())
        item_id= int(input("Teil-ID: ").strip())
        qty    = int(input("Menge (Standard=1): ").strip() or "1")
    except: print("Ungültige Eingabe."); return
    conn = get_conn()
    with conn:
        curA = conn.execute("SELECT id FROM assemblies WHERE id=?", (asm_id,))
        curI = conn.execute("SELECT id FROM items WHERE id=?", (item_id,))
        if not curA.fetchone() or not curI.fetchone():
            print("Projekt oder Teil existiert nicht.")
        else:
            conn.execute("INSERT INTO assembly_items(assembly_id,item_id,qty) VALUES (?,?,?)",
                         (asm_id,item_id,qty))
            conn.execute("UPDATE assemblies SET updated_at=? WHERE id=?", (now_iso(), asm_id))
            print("✔ Teil verknüpft.")
    conn.close(); generate_dashboard(open_browser=False)

def remove_part_from_project():
    """Eine Verknüpfung (Link-ID) aus dem Projekt löschen."""
    try: link_id = int(input("Link-ID (aus Anzeige) löschen: ").strip())
    except: print("Ungültige ID."); return
    conn = get_conn()
    with conn:
        cur = conn.execute("DELETE FROM assembly_items WHERE id=?", (link_id,))
        print(f"✔ Entfernt ({cur.rowcount}).")
    conn.close(); generate_dashboard(open_browser=False)


# ---------------------------------------------- #
# 8) DASHBOARD (HTML-Seite im Retro-Look bauen)  #
# ---------------------------------------------- #

def html_escape(s):
    """Sonderzeichen für HTML sicher machen (damit nichts kaputt geht)."""
    return (s or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def generate_dashboard(open_browser=True):
    """Liest Daten aus der DB und erzeugt die HTML-Datei (dashboard.html)."""
    conn = get_conn()

    # Alle Items
    it = conn.execute("""
        SELECT id,name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at
        FROM items ORDER BY location ASC, name ASC
    """).fetchall()

    # Alle Projekte + die zugehörigen Teile (Stückliste)
    pr = conn.execute("""
        SELECT id,name,notes,updated_at FROM assemblies ORDER BY name ASC
    """).fetchall()
    proj_parts = {}
    for a in pr:
        rows = conn.execute("""
            SELECT i.name, ai.qty, i.location
            FROM assembly_items ai
            JOIN items i ON ai.item_id = i.id
            WHERE ai.assembly_id=?
            ORDER BY i.name ASC
        """, (a["id"],)).fetchall()
        proj_parts[a["id"]] = rows

    # Statistik
    stats_items = conn.execute("SELECT COUNT(*) AS c, MAX(updated_at) AS last FROM items").fetchone()
    conn.close()

    total_items = stats_items["c"] or 0
    total_proj  = len(pr)
    last_update = stats_items["last"] or now_iso()
    now_str = dt.datetime.now().strftime("%d.%m.%Y %H:%M")

    # CSS = Aussehen (grün/schwarz)
    css = """
    body { background:#000; color:#00ff00; font-family: 'Cascadia Mono', Consolas, 'Lucida Console', 'Courier New', monospace; position:relative; }
    .wrap { position:relative; z-index:1; max-width: 1240px; margin: 24px auto; }
    .title { text-align:center; color:#00ff00; font-weight:bold; letter-spacing:2px; }
    .stats { border-top:1px solid #00ff00; border-bottom:1px solid #00ff00; padding:8px 0; margin:12px 0 22px; text-align:center; }
    h2 { color:#00ff00; border-bottom:1px dashed #00ff00; padding-bottom:4px; }
    table { width:100%; border-collapse:collapse; margin:10px 0 24px; }
    th, td { border:1px solid #00aa00; padding:6px 8px; vertical-align: top; }
    th { background:#001900; }
    .warn { color:#ff4444; font-weight:bold; }
    .muted { color:#00aa00; }
    td.notes, td.uses, td.tags { max-width: 240px; }
    """

    # HTML zusammenbauen
    html = ["<!doctype html><html><head><meta charset='utf-8'><meta name='google' content='notranslate'><title>BLACKBOX STORAGE — Sekko</title>",
            f"<style>{css}</style></head><body><div class='wrap'>",
            f"<div class='title'>BLACKBOX STORAGE — Sekko</div>",
            f"<div class='stats'>Gesamtteile: {total_items} &nbsp;|&nbsp; Projekte: {total_proj} &nbsp;|&nbsp; Letzte Änderung: {html_escape(last_update)} &nbsp;|&nbsp; Jetzt: {now_str}</div>"]

    # Tabelle: Items
    html.append("<h2>📦 Lagerteile</h2>")
    html.append("<table><tr><th>ID</th><th>Name</th><th>Kategorie</th><th>Ort</th><th>Box</th><th>Menge</th><th>Einheit</th><th>Notizen</th><th>Uses</th><th>Tags</th><th>Min</th><th>Geändert</th></tr>")
    for r in it:
        warn = (r["qty"] or 0) < (r["min_qty"] or 0)
        cls = " class='warn'" if warn else ""
        html.append(
            f"<tr{cls}><td>{r['id']}</td><td>{html_escape(r['name'])}</td><td>{html_escape(r['category'])}</td><td>{html_escape(r['location'])}</td><td>{html_escape(r['box'])}</td><td>{r['qty']}</td><td>{html_escape(r['unit'])}</td><td class='notes'>{html_escape(r['notes'])}</td><td class='uses'>{html_escape(r['uses'])}</td><td class='tags'>{html_escape(r['tags'])}</td><td>{r['min_qty']}</td><td class='muted'>{html_escape(r['updated_at'])}</td></tr>"
        )
    html.append("</table>")

    # Tabelle: Projekte
    html.append("<h2>🧩 Projekte / Baugruppen</h2>")
    html.append("<table><tr><th>ID</th><th>Name</th><th>Teile (Name x Menge @ Ort)</th><th>Geändert</th></tr>")
    for a in pr:
        parts = ", ".join([f"{html_escape(x['name'])} x {x['qty']} @ {html_escape(x['location'])}" for x in proj_parts[a['id']]])
        html.append(f"<tr><td>{a['id']}</td><td>{html_escape(a['name'])}</td><td>{parts}</td><td class='muted'>{html_escape(a['updated_at'])}</td></tr>")
    html.append("</table>")

    html.append("</div></body></html>")

    # Datei schreiben und optional im Browser öffnen
    Path(DASHBOARD).write_text("\n".join(html), encoding="utf-8")
    if open_browser:
        webbrowser.open(f"file://{Path(DASHBOARD).resolve()}")


# ---------------------------------- #
# 9) UNTERMENÜS (CSV & PROJEKTE)     #
# ---------------------------------- #

def csv_menu():
    while True:
        print("\n[CSV]")
        print("1) Exportieren")
        print("2) Importieren")
        print("3) Zurück")
        c = input("> ").strip()
        if c == "1": export_items()
        elif c == "2": import_items()
        elif c == "3": break
        else: print("Ungültig.")

def projects_menu():
    while True:
        print("\n[Projekte / Baugruppen]")
        print("1) Projekte anzeigen")
        print("2) Projekt anlegen")
        print("3) Projekt löschen")
        print("4) Projekt anzeigen (mit Teilen)")
        print("5) Teil zu Projekt hinzufügen")
        print("6) Teil aus Projekt entfernen")
        print("7) Zurück")
        a = input("> ").strip()
        if   a == "1": list_projects()
        elif a == "2": create_project()
        elif a == "3": delete_project()
        elif a == "4": show_project()
        elif a == "5": add_part_to_project()
        elif a == "6": remove_part_from_project()
        elif a == "7": break
        else: print("Ungültig.")


# ------------------------------ #
# 🔟 HAUPTMENÜ & PROGRAMMSTART    #
# ------------------------------ #

def main_menu():
    """Startet alles: DB anlegen, Bestand befüllen, Dashboard bauen, Hauptmenü anzeigen."""
    init_db()
    seed_initial_inventory()
    generate_dashboard(open_browser=True)
    while True:
        print("\n1) Lager anzeigen")
        print("2) Suchen")
        print("3) Neues Teil hinzufügen")
        print("4) Menge ändern")
        print("5) Teil bearbeiten")
        print("6) Teil löschen")
        print("7) Dashboard öffnen")
        print("8) Projekte / Baugruppen")
        print("9) CSV Export/Import")
        print("10) Beenden")
        a = input("> ").strip()
        if a == "1": list_inventory()
        elif a == "2": search_items()
        elif a == "3": add_item()
        elif a == "4": change_quantity()
        elif a == "5": edit_item()
        elif a == "6": delete_item()
        elif a == "7": generate_dashboard(open_browser=True)
        elif a == "8": projects_menu()
        elif a == "9": csv_menu()
        elif a == "10": print("Bye."); break
        else: print("Ungültig.")

# Einstiegspunkt: Wenn du die Datei startest, geht es hier los.
if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\nAbbruch.")

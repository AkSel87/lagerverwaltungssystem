#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BLACKBOX STORAGE v4 — Sekko
BOX-Layout (BOX 1–4), vollständiges Inventar, Retro-Dashboard,
Erweitertes Terminal + Projekte/Baugruppen (ohne Werkzeuge)

Neu in v4
- Werkzeuge komplett entfernt
- Projekte/Baugruppen voll integriert (DB + Menü):
  • Projekte anzeigen
  • Projekt anlegen / löschen
  • Projekt anzeigen (mit Teilen)
  • Teil zu Projekt hinzufügen / entfernen
- Dashboard zeigt Projekte/Baugruppen inkl. Stücklisten (Teil × Menge @ Ort)
- Statistikzeile: Gesamtteile | Projekte | Letzte Änderung | Jetzt
"""

import os, sqlite3, webbrowser, datetime as dt, csv
from pathlib import Path

DB_FILE   = os.environ.get("BBS_DB", "storage.db")
DASHBOARD = os.environ.get("BBS_DASH", "dashboard.html")

# -------------------- Helpers --------------------
def now_iso():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

# -------------------- Schema --------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS items(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  category TEXT,
  location TEXT,
  box TEXT,
  qty INTEGER NOT NULL DEFAULT 1,
  unit TEXT,
  notes TEXT,
  uses TEXT,
  tags TEXT,
  min_qty INTEGER NOT NULL DEFAULT 0,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_items_name ON items(name);
CREATE INDEX IF NOT EXISTS idx_items_loc  ON items(location);

CREATE TABLE IF NOT EXISTS assemblies(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  notes TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS assembly_items(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  assembly_id INTEGER NOT NULL,
  item_id INTEGER NOT NULL,
  qty INTEGER NOT NULL DEFAULT 1,
  FOREIGN KEY(assembly_id) REFERENCES assemblies(id) ON DELETE CASCADE,
  FOREIGN KEY(item_id) REFERENCES items(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_ai_asm ON assembly_items(assembly_id);
CREATE INDEX IF NOT EXISTS idx_ai_itm ON assembly_items(item_id);
"""

def init_db():
    conn = get_conn()
    with conn: conn.executescript(SCHEMA)
    conn.close()

# -------------------- Initial Items (aus Fotos) --------------------
INITIAL_ITEMS = [
    # BOX 1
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
    # BOX 2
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
    # BOX 3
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
    # BOX 4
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

def seed_initial_inventory():
    conn = get_conn()
    with conn:
        c = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        if c == 0:
            now = now_iso()
            for n, cat, loc in INITIAL_ITEMS:
                conn.execute("""
                    INSERT INTO items(name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """, (n,cat,loc,loc,1,"Stk","", "", "", 0, now))
    conn.close()

# -------------------- Terminal: Items --------------------
def list_inventory():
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
        conn.execute("""INSERT INTO items(name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                     (name,category,location,box,qty,unit,notes,uses,tags,min_qty,now_iso()))
    conn.close(); print("✔ Gespeichert."); generate_dashboard(open_browser=False)

def change_quantity():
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
        conn.execute("""UPDATE items
                        SET name=?, category=?, location=?, box=?, unit=?, notes=?, uses=?, tags=?, min_qty=?, updated_at=?
                        WHERE id=?""",
                     (name,cat,loc,box,unit,notes,uses,tags,min_qty,now_iso(),_id))
    conn.close(); print("✔ Aktualisiert."); generate_dashboard(open_browser=False)

def delete_item():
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

# -------------------- CSV I/O --------------------
CSV_FIELDS = ["id","name","category","location","box","qty","unit","notes","uses","tags","min_qty","updated_at"]

def export_items(path="export_items.csv"):
    conn = get_conn()
    rows = conn.execute(f"SELECT {', '.join(CSV_FIELDS)} FROM items ORDER BY id").fetchall()
    conn.close()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(CSV_FIELDS)
        for r in rows: w.writerow([r[k] for k in CSV_FIELDS])
    print(f"✔ Exportiert nach {path}")

def import_items(path="import_items.csv"):
    if not os.path.exists(path):
        print(f"Datei nicht gefunden: {path}"); return
    conn = get_conn(); cnt = 0
    with open(path, newline="", encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f)):
            try:
                with conn:
                    conn.execute("""INSERT INTO items(name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at)
                                    VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                                 (row.get("name"),row.get("category"),row.get("location"),row.get("box"),
                                  int(row.get("qty") or 1), row.get("unit"), row.get("notes"), row.get("uses"),
                                  row.get("tags"), int(row.get("min_qty") or 0), row.get("updated_at") or now_iso()))
                cnt += 1
            except Exception as e:
                print(f"Zeile {i+2} übersprungen: {e}")
    conn.close(); print(f"✔ {cnt} Items importiert."); generate_dashboard(open_browser=False)

# -------------------- Projekte / Baugruppen --------------------
def list_projects():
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
    name = input("Projektname*: ").strip()
    if not name: print("Name fehlt."); return
    notes = input("Notizen: ").strip()
    conn = get_conn()
    with conn:
        conn.execute("INSERT INTO assemblies(name,notes,created_at,updated_at) VALUES (?,?,?,?)",
                     (name,notes,now_iso(),now_iso()))
    conn.close(); print("✔ Projekt angelegt."); generate_dashboard(open_browser=False)

def delete_project():
    try: _id = int(input("Projekt-ID löschen: ").strip())
    except: print("Ungültige ID."); return
    conn = get_conn()
    with conn:
        conn.execute("DELETE FROM assembly_items WHERE assembly_id=?", (_id,))
        cur = conn.execute("DELETE FROM assemblies WHERE id=?", (_id,))
        print(f"✔ Gelöscht ({cur.rowcount}).")
    conn.close(); generate_dashboard(open_browser=False)

def show_project():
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
    try: link_id = int(input("Link-ID (aus Anzeige) löschen: ").strip())
    except: print("Ungültige ID."); return
    conn = get_conn()
    with conn:
        cur = conn.execute("DELETE FROM assembly_items WHERE id=?", (link_id,))
        print(f"✔ Entfernt ({cur.rowcount}).")
    conn.close(); generate_dashboard(open_browser=False)

# -------------------- Dashboard --------------------
def html_escape(s):
    return (s or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def generate_dashboard(open_browser=True):
    conn = get_conn()
    it = conn.execute("""
        SELECT id,name,category,location,box,qty,unit,notes,uses,tags,min_qty,updated_at
        FROM items ORDER BY location ASC, name ASC
    """).fetchall()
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
    stats_items = conn.execute("SELECT COUNT(*) AS c, MAX(updated_at) AS last FROM items").fetchone()
    conn.close()

    total_items = stats_items["c"] or 0
    total_proj  = len(pr)
    last_update = stats_items["last"] or now_iso()
    now_str = dt.datetime.now().strftime("%d.%m.%Y %H:%M")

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

    html = ["<!doctype html><html><head><meta charset='utf-8'><meta name='google' content='notranslate'><title>BLACKBOX STORAGE v4 — Sekko</title>",
            f"<style>{css}</style></head><body><div class='wrap'>",
            f"<div class='title'>BLACKBOX STORAGE v4 — Sekko</div>",
            f"<div class='stats'>Gesamtteile: {total_items} &nbsp;|&nbsp; Projekte: {total_proj} &nbsp;|&nbsp; Letzte Änderung: {html_escape(last_update)} &nbsp;|&nbsp; Jetzt: {now_str}</div>"]

    # Items
    html.append("<h2>📦 Lagerteile</h2>")
    html.append("<table><tr><th>ID</th><th>Name</th><th>Kategorie</th><th>Ort</th><th>Box</th><th>Menge</th><th>Einheit</th><th>Notizen</th><th>Uses</th><th>Tags</th><th>Min</th><th>Geändert</th></tr>")
    for r in it:
        warn = (r["qty"] or 0) < (r["min_qty"] or 0)
        cls = " class='warn'" if warn else ""
        html.append(
            f"<tr{cls}><td>{r['id']}</td><td>{html_escape(r['name'])}</td><td>{html_escape(r['category'])}</td><td>{html_escape(r['location'])}</td><td>{html_escape(r['box'])}</td><td>{r['qty']}</td><td>{html_escape(r['unit'])}</td><td class='notes'>{html_escape(r['notes'])}</td><td class='uses'>{html_escape(r['uses'])}</td><td class='tags'>{html_escape(r['tags'])}</td><td>{r['min_qty']}</td><td class='muted'>{html_escape(r['updated_at'])}</td></tr>"
        )
    html.append("</table>")

    # Projekte / Baugruppen
    html.append("<h2>🧩 Projekte / Baugruppen</h2>")
    html.append("<table><tr><th>ID</th><th>Name</th><th>Teile (Name x Menge @ Ort)</th><th>Geändert</th></tr>")
    for a in pr:
        parts = ", ".join([f"{html_escape(x['name'])} x {x['qty']} @ {html_escape(x['location'])}" for x in proj_parts[a['id']]])
        html.append(f"<tr><td>{a['id']}</td><td>{html_escape(a['name'])}</td><td>{parts}</td><td class='muted'>{html_escape(a['updated_at'])}</td></tr>")
    html.append("</table>")

    html.append("</div></body></html>")
    Path(DASHBOARD).write_text("\n".join(html), encoding="utf-8")
    if open_browser:
        webbrowser.open(f"file://{Path(DASHBOARD).resolve()}")

# -------------------- Menüs --------------------
def csv_menu():
    while True:
        print("\n[CSV] 1) Export  2) Import  3) Zurück")
        c = input("> ").strip()
        if c == "1": export_items()
        elif c == "2": import_items()
        else: break

def projects_menu():
    while True:
        print("\n[Projekte] 1) anzeigen  2) anlegen  3) löschen  4) anzeigen (mit Teilen)  5) Teil hinzufügen  6) Teil entfernen  7) Zurück")
        a = input("> ").strip()
        if   a == "1": list_projects()
        elif a == "2": create_project()
        elif a == "3": delete_project()
        elif a == "4": show_project()
        elif a == "5": add_part_to_project()
        elif a == "6": remove_part_from_project()
        else: break

def main_menu():
    init_db()
    seed_initial_inventory()
    generate_dashboard(open_browser=True)
    while True:
        print("\n1) Lager anzeigen\n2) Suchen\n3) Neues Teil hinzufügen\n4) Menge ändern\n5) Teil bearbeiten\n6) Teil löschen\n7) Dashboard öffnen\n8) Projekte / Baugruppen\n9) CSV Export/Import\n10) Beenden")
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

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\nAbbruch.")

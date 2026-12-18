"""
Lager- und Rechnungsverwaltung (Konsolenprogramm)
Technologien: Python 3, SQLite (Modul sqlite3, schon in Python eingebaut)

Funktionen:
- Produkte anlegen und anzeigen (mit Bestand)
- Kunden anlegen und anzeigen
- Rechnung erstellen (der Bestand wird automatisch reduziert)
- Rechnung anzeigen
"""

import sqlite3
from datetime import date

DB_NAME = "lager.db"


# ---------------------------------------------------------------
# 1. Datenbank
# ---------------------------------------------------------------
def verbinden():
    """Öffnet die Datenbank und erstellt die Tabellen, falls sie fehlen."""
    verbindung = sqlite3.connect(DB_NAME)
    verbindung.execute("PRAGMA foreign_keys = ON")  # Fremdschlüssel aktivieren
    verbindung.execute(
        """CREATE TABLE IF NOT EXISTS produkte (
               id      INTEGER PRIMARY KEY AUTOINCREMENT,
               name    TEXT NOT NULL,
               preis   REAL NOT NULL CHECK (preis >= 0),
               bestand INTEGER NOT NULL CHECK (bestand >= 0)
           )"""
    )
    verbindung.execute(
        """CREATE TABLE IF NOT EXISTS kunden (
               id   INTEGER PRIMARY KEY AUTOINCREMENT,
               name TEXT NOT NULL
           )"""
    )
    verbindung.execute(
        """CREATE TABLE IF NOT EXISTS rechnungen (
               id       INTEGER PRIMARY KEY AUTOINCREMENT,
               kunde_id INTEGER NOT NULL REFERENCES kunden(id),
               datum    TEXT NOT NULL
           )"""
    )
    verbindung.execute(
        """CREATE TABLE IF NOT EXISTS positionen (
               id           INTEGER PRIMARY KEY AUTOINCREMENT,
               rechnung_id  INTEGER NOT NULL REFERENCES rechnungen(id),
               produkt_id   INTEGER NOT NULL REFERENCES produkte(id),
               menge        INTEGER NOT NULL CHECK (menge > 0),
               einzelpreis  REAL NOT NULL
           )"""
    )
    verbindung.commit()
    return verbindung


# ---------------------------------------------------------------
# 2. Hilfsfunktionen für die Eingabe
# ---------------------------------------------------------------
def zahl_eingeben(text, typ=int, minimum=0):
    """Fragt so lange nach einer Zahl, bis die Eingabe gültig ist."""
    while True:
        eingabe = input(text).strip().replace(",", ".")
        try:
            wert = typ(eingabe)
        except ValueError:
            print("Bitte eine gültige Zahl eingeben.")
            continue
        if wert < minimum:
            print(f"Der Wert muss mindestens {minimum} sein.")
            continue
        return wert


# ---------------------------------------------------------------
# 3. Produkte
# ---------------------------------------------------------------
def produkt_anlegen(db):
    name = input("Produktname: ").strip()
    if not name:
        print("Der Name darf nicht leer sein.")
        return
    preis = zahl_eingeben("Preis (EUR): ", float)
    bestand = zahl_eingeben("Bestand (Stück): ", int)
    db.execute(
        "INSERT INTO produkte (name, preis, bestand) VALUES (?, ?, ?)",
        (name, preis, bestand),
    )
    db.commit()
    print(f"Produkt '{name}' wurde angelegt.")


def produkte_anzeigen(db):
    zeilen = db.execute("SELECT id, name, preis, bestand FROM produkte").fetchall()
    if not zeilen:
        print("Noch keine Produkte vorhanden.")
        return
    print(f"{'ID':<4}{'Name':<25}{'Preis':>10}{'Bestand':>10}")
    for produkt_id, name, preis, bestand in zeilen:
        print(f"{produkt_id:<4}{name:<25}{preis:>10.2f}{bestand:>10}")


# ---------------------------------------------------------------
# 4. Kunden
# ---------------------------------------------------------------
def kunde_anlegen(db):
    name = input("Kundenname: ").strip()
    if not name:
        print("Der Name darf nicht leer sein.")
        return
    db.execute("INSERT INTO kunden (name) VALUES (?)", (name,))
    db.commit()
    print(f"Kunde '{name}' wurde angelegt.")


def kunden_anzeigen(db):
    zeilen = db.execute("SELECT id, name FROM kunden").fetchall()
    if not zeilen:
        print("Noch keine Kunden vorhanden.")
        return
    for kunde_id, name in zeilen:
        print(f"{kunde_id}: {name}")


# ---------------------------------------------------------------
# 5. Rechnungen
# ---------------------------------------------------------------
def rechnung_erstellen(db):
    kunden_anzeigen(db)
    kunde_id = zahl_eingeben("Kunden-ID: ", int, 1)
    if db.execute("SELECT 1 FROM kunden WHERE id = ?", (kunde_id,)).fetchone() is None:
        print("Diesen Kunden gibt es nicht.")
        return

    # Positionen sammeln, aber noch nichts in die Datenbank schreiben
    positionen = []
    while True:
        produkte_anzeigen(db)
        produkt_id = zahl_eingeben("Produkt-ID (0 = fertig): ", int, 0)
        if produkt_id == 0:
            break
        produkt = db.execute(
            "SELECT name, preis, bestand FROM produkte WHERE id = ?", (produkt_id,)
        ).fetchone()
        if produkt is None:
            print("Dieses Produkt gibt es nicht.")
            continue
        name, preis, bestand = produkt

        # Schon in dieser Rechnung reservierte Menge berücksichtigen
        reserviert = sum(m for p, m, _ in positionen if p == produkt_id)
        verfuegbar = bestand - reserviert
        menge = zahl_eingeben(f"Menge (verfügbar: {verfuegbar}): ", int, 1)
        if menge > verfuegbar:
            print("Nicht genug Bestand!")
            continue
        positionen.append((produkt_id, menge, preis))

    if not positionen:
        print("Keine Positionen, die Rechnung wird nicht erstellt.")
        return

    # Alles in einer Transaktion: entweder ganz oder gar nicht
    try:
        cursor = db.execute(
            "INSERT INTO rechnungen (kunde_id, datum) VALUES (?, ?)",
            (kunde_id, date.today().isoformat()),
        )
        rechnung_id = cursor.lastrowid
        for produkt_id, menge, preis in positionen:
            db.execute(
                "INSERT INTO positionen (rechnung_id, produkt_id, menge, einzelpreis) "
                "VALUES (?, ?, ?, ?)",
                (rechnung_id, produkt_id, menge, preis),
            )
            db.execute(
                "UPDATE produkte SET bestand = bestand - ? WHERE id = ?",
                (menge, produkt_id),
            )
        db.commit()
    except sqlite3.Error as fehler:
        db.rollback()
        print("Fehler, die Rechnung wurde nicht gespeichert:", fehler)
        return

    print(f"Rechnung Nr. {rechnung_id} wurde erstellt.")
    rechnung_anzeigen(db, rechnung_id)


def rechnung_anzeigen(db, rechnung_id=None):
    if rechnung_id is None:
        rechnung_id = zahl_eingeben("Rechnungsnummer: ", int, 1)
    kopf = db.execute(
        """SELECT r.id, r.datum, k.name
           FROM rechnungen r JOIN kunden k ON k.id = r.kunde_id
           WHERE r.id = ?""",
        (rechnung_id,),
    ).fetchone()
    if kopf is None:
        print("Diese Rechnung gibt es nicht.")
        return

    print("\n" + "=" * 52)
    print(f"RECHNUNG Nr. {kopf[0]}    Datum: {kopf[1]}")
    print(f"Kunde: {kopf[2]}")
    print("-" * 52)
    zeilen = db.execute(
        """SELECT p.name, pos.menge, pos.einzelpreis
           FROM positionen pos JOIN produkte p ON p.id = pos.produkt_id
           WHERE pos.rechnung_id = ?""",
        (rechnung_id,),
    ).fetchall()
    summe = 0.0
    for name, menge, preis in zeilen:
        gesamt = menge * preis
        summe += gesamt
        print(f"{name:<22}{menge:>5} x {preis:>8.2f} = {gesamt:>8.2f}")
    print("-" * 52)
    print(f"{'Summe (EUR):':<40}{summe:>12.2f}")
    print("=" * 52 + "\n")


# ---------------------------------------------------------------
# 6. Hauptmenü
# ---------------------------------------------------------------
MENUE = """
=== Lager- und Rechnungsverwaltung ===
1) Produkt anlegen
2) Produkte anzeigen
3) Kunde anlegen
4) Kunden anzeigen
5) Rechnung erstellen
6) Rechnung anzeigen
0) Beenden
"""


def main():
    db = verbinden()
    aktionen = {
        "1": produkt_anlegen,
        "2": produkte_anzeigen,
        "3": kunde_anlegen,
        "4": kunden_anzeigen,
        "5": rechnung_erstellen,
        "6": rechnung_anzeigen,
    }
    while True:
        print(MENUE)
        wahl = input("Ihre Wahl: ").strip()
        if wahl == "0":
            print("Auf Wiedersehen!")
            break
        aktion = aktionen.get(wahl)
        if aktion is None:
            print("Ungültige Auswahl.")
        else:
            aktion(db)
    db.close()


if __name__ == "__main__":
    main()

import sqlite3
from datetime import date

from flask import Flask, flash, g, redirect, render_template, request, url_for

DB_NAME = "lager.db"

app = Flask(__name__)
app.secret_key = "bitte-aendern"


def verbinden():
    verbindung = sqlite3.connect(DB_NAME)
    verbindung.execute("PRAGMA foreign_keys = ON")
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


def get_db():
    if "db" not in g:
        g.db = verbinden()
    return g.db


@app.teardown_appcontext
def close_db(_fehler):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.route("/")
def start():
    return redirect(url_for("produkte"))


@app.route("/produkte", methods=["GET", "POST"])
def produkte():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        try:
            preis = float(request.form.get("preis", "").replace(",", "."))
            bestand = int(request.form.get("bestand", ""))
        except ValueError:
            flash("Preis und Bestand müssen Zahlen sein.", "fehler")
            return redirect(url_for("produkte"))
        if not name or preis < 0 or bestand < 0:
            flash("Bitte gültige Werte eingeben.", "fehler")
        else:
            db.execute(
                "INSERT INTO produkte (name, preis, bestand) VALUES (?, ?, ?)",
                (name, preis, bestand),
            )
            db.commit()
            flash(f"Produkt '{name}' wurde angelegt.", "ok")
        return redirect(url_for("produkte"))

    liste = db.execute("SELECT id, name, preis, bestand FROM produkte").fetchall()
    return render_template("produkte.html", produkte=liste)


@app.route("/kunden", methods=["GET", "POST"])
def kunden():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Der Name darf nicht leer sein.", "fehler")
        else:
            db.execute("INSERT INTO kunden (name) VALUES (?)", (name,))
            db.commit()
            flash(f"Kunde '{name}' wurde angelegt.", "ok")
        return redirect(url_for("kunden"))

    liste = db.execute("SELECT id, name FROM kunden").fetchall()
    return render_template("kunden.html", kunden=liste)


ANZAHL_ZEILEN = 5


@app.route("/rechnung/neu", methods=["GET", "POST"])
def rechnung_neu():
    db = get_db()
    kunden_liste = db.execute("SELECT id, name FROM kunden").fetchall()
    produkte_liste = db.execute(
        "SELECT id, name, preis, bestand FROM produkte"
    ).fetchall()

    if request.method == "POST":
        kunde_id = request.form.get("kunde_id", type=int)
        if kunde_id is None:
            flash("Bitte einen Kunden auswählen.", "fehler")
            return redirect(url_for("rechnung_neu"))


        mengen = {}
        for i in range(ANZAHL_ZEILEN):
            produkt_id = request.form.get(f"produkt_{i}", type=int)
            menge = request.form.get(f"menge_{i}", type=int)
            if produkt_id and menge and menge > 0:
                mengen[produkt_id] = mengen.get(produkt_id, 0) + menge

        if not mengen:
            flash("Bitte mindestens eine Position eingeben.", "fehler")
            return redirect(url_for("rechnung_neu"))


        positionen = []
        for produkt_id, menge in mengen.items():
            produkt = db.execute(
                "SELECT name, preis, bestand FROM produkte WHERE id = ?",
                (produkt_id,),
            ).fetchone()
            if produkt is None:
                flash("Unbekanntes Produkt.", "fehler")
                return redirect(url_for("rechnung_neu"))
            name, preis, bestand = produkt
            if menge > bestand:
                flash(f"Nicht genug Bestand für '{name}' (verfügbar: {bestand}).", "fehler")
                return redirect(url_for("rechnung_neu"))
            positionen.append((produkt_id, menge, preis))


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
            flash(f"Fehler: {fehler}", "fehler")
            return redirect(url_for("rechnung_neu"))

        flash(f"Rechnung Nr. {rechnung_id} wurde erstellt.", "ok")
        return redirect(url_for("rechnung_zeigen", rechnung_id=rechnung_id))

    return render_template(
        "rechnung_neu.html",
        kunden=kunden_liste,
        produkte=produkte_liste,
        zeilen=range(ANZAHL_ZEILEN),
    )


@app.route("/rechnungen")
def rechnungen():
    liste = get_db().execute(
        """SELECT r.id, r.datum, k.name,
                  COALESCE(SUM(pos.menge * pos.einzelpreis), 0)
           FROM rechnungen r
           JOIN kunden k ON k.id = r.kunde_id
           LEFT JOIN positionen pos ON pos.rechnung_id = r.id
           GROUP BY r.id
           ORDER BY r.id DESC"""
    ).fetchall()
    return render_template("rechnungen.html", rechnungen=liste)


@app.route("/rechnung/<int:rechnung_id>")
def rechnung_zeigen(rechnung_id):
    db = get_db()
    kopf = db.execute(
        """SELECT r.id, r.datum, k.name
           FROM rechnungen r JOIN kunden k ON k.id = r.kunde_id
           WHERE r.id = ?""",
        (rechnung_id,),
    ).fetchone()
    if kopf is None:
        return "Diese Rechnung gibt es nicht.", 404
    zeilen = db.execute(
        """SELECT p.name, pos.menge, pos.einzelpreis, pos.menge * pos.einzelpreis
           FROM positionen pos JOIN produkte p ON p.id = pos.produkt_id
           WHERE pos.rechnung_id = ?""",
        (rechnung_id,),
    ).fetchall()
    summe = sum(z[3] for z in zeilen)
    return render_template("rechnung.html", kopf=kopf, zeilen=zeilen, summe=summe)


if __name__ == "__main__":
    app.run(debug=True)

# Lager- und Rechnungsverwaltung

Ein kleines Konsolenprogramm in **Python 3** mit **SQLite**, mit dem man Produkte, Kunden und Rechnungen verwalten kann. Beim Erstellen einer Rechnung wird der Lagerbestand automatisch reduziert.

## Funktionen
- Produkte anlegen und anzeigen (Name, Preis, Bestand)
- Kunden anlegen und anzeigen
- Rechnungen mit mehreren Positionen erstellen
- Bestandsprüfung (keine Rechnung über mehr als den verfügbaren Bestand)
- Rechnung anzeigen (Positionen und Summe)

## Starten

**Konsolenversion** (nichts muss installiert werden):
```bash
python lager.py
```

**Weboberfläche mit Flask:**
```bash
pip install flask
python app.py
```
Danach im Browser öffnen: http://127.0.0.1:5000

Beide Versionen benutzen dieselbe Datenbank `lager.db`, die beim ersten Start automatisch erstellt wird.

## Projektstruktur
- `lager.py`: Datenbank (Tabellen) und Konsolenprogramm
- `app.py`: Weboberfläche mit Flask (funktioniert auch ohne `lager.py`)
- `templates/`: HTML-Seiten (Jinja2-Templates)

## Datenbankmodell
- `produkte` (id, name, preis, bestand)
- `kunden` (id, name)
- `rechnungen` (id, kunde_id, datum)
- `positionen` (id, rechnung_id, produkt_id, menge, einzelpreis)

## Was ich dabei gelernt habe
- Arbeiten mit SQL (CREATE, INSERT, SELECT, UPDATE, JOIN)
- Fremdschlüssel und Transaktionen (commit / rollback)
- Eingabeprüfung und Fehlerbehandlung in Python
- Programme in kleine Funktionen aufteilen
- Webanwendung mit Flask: Routen, Formulare (GET/POST), Jinja2-Templates

## Mögliche Erweiterungen
- Rechnung als PDF oder Textdatei speichern
- Produkte bearbeiten und löschen
- Produkte bearbeiten und löschen in der Weboberfläche
- Suchfunktion und Login

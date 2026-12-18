# Lager- und Rechnungsverwaltung

Ein kleines Konsolenprogramm in **Python 3** mit **SQLite**, mit dem man Produkte, Kunden und Rechnungen verwalten kann. Beim Erstellen einer Rechnung wird der Lagerbestand automatisch reduziert.

## Funktionen
- Produkte anlegen und anzeigen (Name, Preis, Bestand)
- Kunden anlegen und anzeigen
- Rechnungen mit mehreren Positionen erstellen
- Bestandsprüfung (keine Rechnung über mehr als den verfügbaren Bestand)
- Rechnung anzeigen (Positionen und Summe)

## Starten
```bash
python lager.py
```
Es muss nichts installiert werden. Die Datenbank `lager.db` wird beim ersten Start automatisch erstellt.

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

## Mögliche Erweiterungen
- Rechnung als PDF oder Textdatei speichern
- Produkte bearbeiten und löschen
- Eine Weboberfläche mit Flask

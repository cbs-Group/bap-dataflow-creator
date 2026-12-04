# BW Dataflow Creator – Projektkontext für Claude Code

Desktop-Tool zum Erstellen **grafischer SAP-BW-Datenflüsse**. Der Nutzer gibt Quell- und
Zielobjekte samt BW-Objekttyp (TLOGO) und Layer ein. Das Tool zeichnet daraus ein
Diagramm mit Icons und Pfeilen und exportiert es als PNG und SVG.

Zielgruppe: SAP-BW-Berater (BW/4HANA, BW on HANA, teils 3.x-Altobjekte).

## Tech-Stack (verbindlich)

- **Python 3.15** (Entwicklung und Builds; Mindestversion laut `pyproject.toml`: 3.12), **PySide6** (Qt 6) für die Oberfläche
- Diagramm: eigene Darstellung über `QGraphicsScene`/`QGraphicsView`, Icons als SVG via `QSvgRenderer`
- Export: SVG über `QSvgGenerator`, PNG über `QImage`/`QPainter` (hohe Auflösung, transparenter oder weißer Hintergrund wählbar)
- Packaging: **PyInstaller**
  - Windows → `.exe` (onefile oder onedir), gebaut auf Windows bzw. GitHub Actions `windows-latest`
  - macOS → `.app` + `.dmg` (via `hdiutil`/`create-dmg`), gebaut auf macOS bzw. GitHub Actions `macos-latest`
  - Apple Silicon (arm64) zuerst; Universal2 / Intel optional später
  - Signierung/Notarisierung (macOS) ist noch nicht geklärt → nicht einbauen, nur vorbereiten
- Tests: **pytest** (+ `pytest-qt` für UI-nahe Tests)
- Abhängigkeiten in `requirements.txt` (Laufzeit) und `requirements-dev.txt` (Build/Test)

## Fachliche Anforderungen

### Eingabe (programmgestützt, tabellarisch)
Eine Zeile = eine Verbindung Quelle → Ziel. Felder:

| Feld | Beschreibung |
|------|--------------|
| Technischer Name Quelle | z. B. `2LIS_11_VAITM` |
| Beschreibung Quelle | Freitext |
| TLOGO Quelle | z. B. `RSDS`, `ADSO`, `IOBJ` (siehe Icon-Mapping) |
| Technischer Name Ziel | z. B. `ZSD_O01` |
| Beschreibung Ziel | Freitext |
| TLOGO Ziel | z. B. `ADSO` |
| Layer | Layer des Ziels im gewählten Layer-Modell, Standard: Staging, Harmonization, Transformation, Propagation, Reporting Layer |
| Level | Position des Layers im Layer-Modell, Standard: 1 = Staging Layer … 5 = Reporting Layer |
| Kommentar | Freitext, optional im Diagramm anzeigbar |

- Beliebig viele Quellen und Ziele (1..n), ein Objekt kann mehrfach vorkommen (gleicher technischer Name = gleicher Knoten).
- Layer und Level sind gekoppelt: Auswahl des einen setzt das andere.
- **Layer-Modelle** sind wählbar (vorab, pro Projekt): `src/dataflow_creator/resources/layer_models.json`.
  Standard = 5 Layer (oben); dazu LSA++ und klassische LSA als Vorschläge (`"verified": false`, von Daniel zu bestätigen).
  Level = Position des Layers im Modell. Eigene Modelle haben dieselbe JSON-Struktur.
- Erfassung direkt in einer Tabelle in der UI; zusätzlich **Import/Export als CSV und Excel (.xlsx)** sowie Speichern/Laden eines Projekts (JSON).
- Validierung: Pflichtfelder, unbekannter TLOGO → Warnung + Default-Icon.

### Diagramm
- Knoten = BW-Objekt: Icon (über TLOGO) + technischer Name + Beschreibung.
- Pfeile zwischen Quelle und Ziel; Layer-übergreifende Verbindungen klar sichtbar.
- Layout: **immer von oben nach unten**; waagerechte Bänder je Level (1 → n des Layer-Modells), Quellen ohne Level (z. B. DataSources, Quellsysteme) ganz oben.
- Layer-Bänder farblich hinterlegt und beschriftet.
- Kreuzungen von Pfeilen möglichst vermeiden (einfache Sortierung der Knoten je Spalte genügt für V1).
- Modernes, ruhiges Erscheinungsbild; die Icons haben bereits einen einheitlichen Stil.

### Sprache
- UI auf **Deutsch und Englisch**, umschaltbar zur Laufzeit.
- Alle UI-Texte über `src/dataflow_creator/i18n/{de,en}.json`, keine fest eingebauten Strings.
- Objekttyp-Bezeichnungen kommen zweisprachig aus `tlogo_icons.json`, Layer-Bezeichnungen aus `layer_models.json`.

## Icons und TLOGO-Mapping
- Icons: `src/dataflow_creator/resources/icons/*.svg` (50 Stück, 64×64-ViewBox, Dateinamen = SAP-Originalnamen).
- Mapping: `src/dataflow_creator/resources/tlogo_icons.json`
  - Schlüssel: `tlogo` + optional `subtype` (z. B. `IOBJ`/`KYF`, `LSYS`/`ODP`).
  - Auflösung: erst `tlogo`+`subtype`, dann nur `tlogo`, sonst `default`.
  - Einträge mit `"verified": false` sind fachlich noch zu bestätigen. Nicht stillschweigend ändern, sondern Daniel fragen.
- Übersicht aller Icons: `docs/icon-preview.png`.

## Konventionen
- **Code-Kommentare und Docstrings auf Englisch.** Kommunikation mit Daniel auf Deutsch.
- Paketstruktur unter `src/dataflow_creator/`, Einstieg `python -m dataflow_creator`.
- Trennung: Datenmodell (`model`), Layout (`layout`), Darstellung/Export (`render`), UI (`ui`). Modell und Layout ohne Qt-Abhängigkeit, damit sie gut testbar sind.
- Ressourcen immer über einen Helper laden, der auch im PyInstaller-Bundle funktioniert (`sys._MEIPASS`).
- Type Hints, `ruff` für Linting/Formatierung.
- Keine Build-Artefakte (`build/`, `dist/`, `*.spec`-Ausgaben) committen.
- Nicht selbstständig pushen. Committen nur nach Rückfrage.

## Roadmap (Vorschlag)
1. Datenmodell + TLOGO-Icon-Auflösung + Tests
2. Layer-Modelle (wählbar) + Layout-Algorithmus (Level-Bänder, oben → unten) + Tests
3. Diagramm-Darstellung in der UI + SVG/PNG-Export
4. Eingabetabelle, Validierung, CSV/Excel-Import/-Export, Projekt speichern/laden
5. DE/EN-Umschaltung
6. PyInstaller-Builds (.exe, .app/.dmg) + GitHub-Actions-Workflow

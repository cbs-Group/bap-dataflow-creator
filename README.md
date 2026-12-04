# BW Dataflow Creator

Desktop-Tool (Python/PySide6) zum Erstellen grafischer SAP-BW-Datenflüsse mit Export als PNG und SVG.
Läuft auf Windows (`.exe`) und macOS (`.dmg`), UI auf Deutsch und Englisch.

## Entwicklung

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m dataflow_creator
pytest
```

## Struktur

```
src/dataflow_creator/
  resources/icons/        SVG-Icons der BW-Objekttypen
  resources/tlogo_icons.json   TLOGO -> Icon-Zuordnung
  i18n/                   UI-Texte DE/EN
tests/                    pytest
docs/                     Icon-Übersicht u. a.
scripts/                  Build-Skripte
```

Projektkontext und Anforderungen für Claude Code: siehe `CLAUDE.md`.

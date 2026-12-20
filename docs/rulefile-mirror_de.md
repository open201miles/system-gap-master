# Spiegelung lokaler Regeldateien (Rule-file mirror)

[English](rulefile-mirror.md) | [Deutsch](rulefile-mirror_de.md)

`scripts/rulefile_mirror.py` hält die im Yard abgelegten Snapshots lokaler
Agenten-Regeldateien (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, …) aktuell und
macht Abweichungen (Drift) sichtbar.

## Warum

Regeldateien liegen üblicherweise in lokalen, nicht synchronisierten Pfaden.
Andere Rechner sehen sie nur, wenn jemand sie von Hand in den Yard kopiert — und
ein manuell kopierter Snapshot veraltet stillschweigend: Die Datei liegt weiter
dort, ist aber überholt. Die Yard-Vorlage sieht Snapshots unter `agents/`
bereits vor; dieses Skript überführt diese Konvention in einen gemessenen,
wiederholbaren Prüfschritt.

## Arbeitsteilung

| Was | Wo | Gepflegt durch |
|---|---|---|
| Welche Datei zu welchem Akteur gehört und welche zentral ist | `agents/registry/<slot>.json` | Mensch (bewusste Entscheidung) |
| Hash, Größe, Alter, Drift | `agents/registry/<slot>.state.json` | das Skript (gemessen) |
| Übersicht über alle Slots | `agents/RULEFILES.md` | das Skript (`report`) |
| Snapshots | der `mirror`-Pfad jedes Eintrags, stets unter `agents/` | das Skript (`mirror`) |

Ausgangspunkt ist [`examples/rulefile-registry.example.json`](../examples/rulefile-registry.example.json).
Genau ein Eintrag trägt `role: "central"`; andernfalls schlägt die Prüfung fehl.
Ein Eintrag ohne `mirror` wird gemessen, aber nicht kopiert.

## Verwendung

```bash
export SYSTEM_GAP_MASTER_DIR=/path/to/SYNC     # oder --yard-root übergeben
export SYSTEM_GAP_SLOT=laptop-1                # oder --slot übergeben

python scripts/rulefile_mirror.py check        # messen, Zustandsdatei schreiben
python scripts/rulefile_mirror.py mirror --dry-run
python scripts/rulefile_mirror.py mirror       # veraltete/fehlende Snapshots auffrischen
python scripts/rulefile_mirror.py all          # mirror + report
python scripts/rulefile_mirror.py check --fail-on-drift   # Exit 2 für Hooks/CI
```

Exit-Codes: `0` ok, `1` Aufruf- oder Registry-Fehler bzw. fehlende/mehrdeutige
zentrale Datei, `2` Drift mit `--fail-on-drift`, `3` Snapshot wurde abgewiesen
(Verdacht auf Geheimnisse oder fehlender Kopfmarker). Fehlende Argumente enden
mit Exit `1`, sodass `2` immer eindeutig Drift signalisiert.

Zustände: `current`, `drift`, `mirror-missing`, `source-missing`,
`source-invalid` (größer als 512 KiB oder Binärdatei), `no-mirror-wanted`,
`no-source`.

## Vertrauensgrenze

Die Registry legt fest, welche lokalen Dateien gelesen und in einen auf alle
Rechner synchronisierten Yard kopiert werden. Wer Schreibzugriff auf
`agents/registry/` hat, kann dieses Skript veranlassen, jede lesbare Textdatei
(bis 512 KiB) des lokalen Benutzers in den Yard zu kopieren; dahinter greift
lediglich der Secret-Scan als Filter. Behandle Schreibzugriff auf `agents/`
daher wie Schreibzugriff auf die Regeldateien selbst und prüfe jede
Registry-Änderung vor einem `mirror`-Lauf.

## Sicherheitseigenschaften

- **Einseitig (One-way).** Lokale Datei -> Yard-Snapshot, niemals zurück.
  Regeldateien enden häufig mit einem aktiven Nachrichtenbereich; das
  Zurückkopieren eines fremden Snapshots würde offene Nachrichten löschen.
  Fremde Snapshots werden manuell zusammengeführt.
- **Eingegrenzt (Contained).** Ein `mirror`-Pfad muss relativ sein und unterhalb
  von `agents/` bleiben; `..`, absolute Pfade und andere Verzeichnisse werden
  ebenso abgewiesen wie die reservierten Namen `registry/`, `_previous/`,
  `RULEFILES.md` und `README.md`. Zwei Einträge dürfen sich keinen `mirror`-Pfad
  teilen. Ist `agents/` selbst ein Link oder eine Junction, wird der Lauf
  verweigert. Eine Slot- oder Eintrags-ID darf ausschließlich `A-Za-z0-9._-`
  enthalten.
- **Größenbeschränkte Eingabe.** Quellen über 512 KiB oder mit NUL-Bytes werden
  als `source-invalid` gemeldet und niemals kopiert. Ein unbekannter `mode` ist
  ein harter Fehler, kein stiller Rückfall auf `copy`.
- **Keine Geheimnisse im Yard (Best Effort).** Enthält eine Quelle ein reales
  Geheimnis-*Format* (Provider-API-Keys, klassische und feingranulare
  GitHub-Tokens, npm-/Hugging-Face-/Slack-/Google-/AWS-Schlüssel, JWTs,
  Bearer-Tokens, Private-Key-Header), wird sie nicht gespiegelt; ausgegeben
  werden ausschließlich Zeilennummern und Typ, niemals der Wert selbst. Bloße
  Wörter wie `password` werden bewusst nicht gematcht, sodass der Scan
  Geheimnisse übersehen kann: Prüfe jede Regeldatei vor der Aufnahme in einen
  gemeinsamen Yard.
- **Kein stiller Datenverlust.** Würde ein Überschreiben Zeilen entfernen, die
  nur im bisherigen Snapshot stehen, wird der alte Snapshot mit Datum und
  Uhrzeit unter `agents/_previous/` gesichert (bei Kollision mit Zähler, sodass
  kein Backup überschrieben wird) und die Zeilenanzahl gemeldet.
- **Atomar.** Dateien werden vorab kodiert, in eine benachbarte temporäre Datei
  geschrieben, geflusht und per `os.replace` atomar eingesetzt.
- **Handgeschriebene Köpfe.** Mit `"mode": "annotated"` behält ein Snapshot
  seinen Kopfbereich, und nur der Rumpf unterhalb der Zeile
  `<!-- MIRROR-BODY BELOW -->` wird ersetzt. Fehlt dieser Marker, erfolgt kein
  Schreibvorgang und der Lauf endet mit Exit `3`.
- **Dry-Run schreibt nichts.** `--dry-run` legt weder Snapshots noch Backups,
  Zustandsdateien oder Berichte an.
- **Fehlertoleranter Bericht.** `report` ignoriert unlesbare oder fehlerhafte
  Zustandsdateien (und führt sie gesondert auf) und entschärft Pipes sowie
  Backticks aus fremden Zustandsdaten.

## Abgrenzung

- Das Skript erstellt, repariert oder installiert keine Regeldateien und
  entscheidet nicht, welche Anbieter-Datei kanonisch ist. Das ist Aufgabe eines
  Installers oder einer Agent-Bridge; siehe den Abgrenzungshinweis in
  [`instance-manager_de.md`](instance-manager_de.md) ([EN](instance-manager.md)).
- Es prüft nicht, ob ein anderer Rechner einen Snapshot tatsächlich gelesen hat.
- Starte es aus dem täglichen Ritual oder über einen Hook; einen eigenen
  Scheduler besitzt es nicht.

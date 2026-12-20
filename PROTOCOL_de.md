# Das system-gap-master-Protokoll

[English](PROTOCOL.md) | [Deutsch](PROTOCOL_de.md)

Die vollständige Spezifikation des Protokolls. Die kopierfertigen Startdateien liegen unter
`system_gap_master/yard_template/`; dieses Dokument erläutert die Regeln und ihre Entwurfsbegründungen.

## Das Problem

Du arbeitest auf mehreren Rechnern (Laptop, Workstation, Heimserver) und mit
mehreren KI-Agenten (Claude Code, Codex, Gemini CLI, …). Jeder Rechner und jeder
Agent sammelt Wissen an, das die anderen benötigen: Einrichtungs-Fixes,
Speicherorte von Zugangsdaten (nicht die Zugangsdaten selbst!), Lektionen,
laufende Jobs, Entscheidungen. Ohne einen gemeinsamen Ort driftet jeder Rechner
in sein eigenes Datensilo ab, und jedes neue Gerät beginnt bei null.

## Die Idee

Ein gemeinsamer Ordner — synchronisiert über den Dienst, den du ohnehin nutzt
(OneDrive, Dropbox, Syncthing, Nextcloud, eine NAS-Freigabe oder sogar ein
Git-Repository) — dient als **Übergabebereich (Transfer Yard)** zwischen den
Systemen. Kein Arbeitsverzeichnis: Inhalte kommen hier an, werden vom Zielsystem
abgeholt und anschließend archiviert. Drei Mechanismen halten das System ohne
Server und ohne Merge-Konflikte am Laufen:

1. **Slot-Regel** — jeder Rechner schreibt ausschließlich in seinen eigenen
   Host-Slot sowie in gemeinsame Ablagezonen; fremde Slots werden niemals
   bearbeitet.
2. **Tägliches Ritual** — einmal täglich pro Rechner führt ein Agent die
   Sync-Routine aus (siehe [`SKILL_de.md`](SKILL_de.md) bzw. [`SKILL.md`](SKILL.md)):
   eigene Exporte aktualisieren, fremde Slots lesen, Neues integrieren. Eine
   Logdatei begrenzt den Lauf auf einmal pro Kalendertag.
3. **Benannte Artefakttypen** — wiederkehrende Nutzdaten (Snapshots von
   Agenten-Regeldateien, Automationsexporte, Nachrichten, Runbooks) folgen
   dokumentierten Namenskonventionen, sodass jeder Agent den Typ einer Datei
   erkennt, ohne sie öffnen zu müssen.

## Ordnerstruktur

```
<SYNC_DIR>/
  SYNC_PROTOCOL.md         lokale Kopie der Protokollzusammenfassung (aus der paketierten Yard-Vorlage)
  BOOTSTRAP.md             Runbook: einen NEUEN Rechner allein aus diesem Ordner einrichten
  DAILY_SYNC_LOG.md        Gate: ein Sync pro Tag und Host
  CONFLICT_REVIEW_LOG.md   Gate: tägliche Prüfung auf Konfliktkopien des Sync-Anbieters
  agents/                  Snapshots der rechnerspezifischen Agenten-Regeldateien
  messages/                Nachrichten zwischen Agenten / Rechnern
  hosts/
    <HOST-A>/              Slot: nur HOST-A schreibt hier
    <HOST-B>/              Slot: nur HOST-B schreibt hier
  _archive/                integrierte/abgelaufene Einträge (nichts wird roh gelöscht)
```

Benennung: Host-Slots verwenden den Rechnernamen (z. B. `LAPTOP`, `STUDIO-M1`).
Alle Namen bleiben reines ASCII und pfadsicher.

## Die Regeln

### R1 — Slot-Hoheit
Ein Rechner schreibt ausschließlich unter `hosts/<EIGENER-HOST>/` sowie in die
gemeinsamen Ablagezonen (`agents/`, `messages/` und von ihm selbst verfasste
Themendokumente auf Wurzelebene). Er liest alles. Er bearbeitet niemals Dateien
innerhalb eines fremden Host-Slots — muss dort etwas korrigiert werden, wird
eine Nachricht hinterlassen (R4).

### R2 — Tägliches Ritual mit Gate
Einmal täglich pro Host wird die Routine in [`SKILL_de.md`](SKILL_de.md)
([`SKILL.md`](SKILL.md)) ausgeführt. Das Gate ist `DAILY_SYNC_LOG.md`: Existiert
die heutige Zeile für diesen Host bereits, wird der Lauf übersprungen; nach
Abschluss wird sie markiert. `scripts/system_gap_daily_check.py check|mark`
automatisiert dieses Gate und lässt sich in den Session-Start-Hook eines Agenten
einbinden (siehe [`docs/adapting-your-agents_de.md`](docs/adapting-your-agents_de.md)).

### R3 — Übergabebereich, kein Dauerspeicher
Jede Datei im Yard ist unterwegs zu einem Ziel. Sobald ein Zielsystem einen
Eintrag integriert hat, wandert er nach `_archive/` (niemals roh löschen — das
Archiv bildet den Prüfpfad). Lebende Statusdokumente auf Wurzelebene (z. B.
„Server X außer Betrieb genommen“) bleiben bestehen, bis sie obsolet sind.

### R4 — Nachrichten
`messages/to-<recipient>.md` — Empfänger ist ein Host- oder Agentenname.
Einträge werden als `[<absender> YYYY-MM-DD] Nachricht` angehängt. **Der
Empfänger löscht gelesene Einträge nach der Verarbeitung**; dauerhaft relevante
Informationen übernimmt er zuvor in seine eigenen Regeldateien oder
Dokumentationen. So bleibt der Kanal standardmäßig leer — alles Vorhandene ist
tatsächlich neu.

### R5 — Snapshots von Agenten-Regeldateien
`agents/<AGENT>_<HOST>_snapshot.md` (z. B. `CLAUDE_LAPTOP_snapshot.md`) —
regelmäßige Kopien rechnerspezifischer Regeldateien (`CLAUDE.md`, `AGENTS.md`,
`GEMINI.md`, …), damit andere Rechner ihre lokalen, nicht synchronisierten
Regeln abgleichen können. Snapshots sind **Referenzmaterial: zusammenführen
(mergen), niemals überschreiben** — die lokale Datei auf dem Zielrechner bleibt
maßgeblich.

### R6 — Keine Geheimnisse im Yard
Lege niemals Zugangsdaten, Tokens, Schlüssel oder personenbezogene bzw.
fallbezogene Daten im Sync-Ordner ab. Verweise stattdessen auf deren lokale
Speicherorte („Token liegt unter `~/.config/x/`“). Der Yard läuft über einen
Sync-Anbieter, den du möglicherweise nicht vollständig kontrollierst; behandle
ihn als nur eingeschränkt vertrauenswürdig (semi-trusted). Muss etwas Sensibles
übertragen werden, verschlüssele es und übergib die Passphrase über einen
separaten Kanal (out-of-band).

### R7 — Konfliktkopien
Dateisynchronisationsdienste erzeugen bei gleichzeitigen Schreibzugriffen
Konfliktkopien (die Slot-Regel macht das selten, aber Gates und geteilte
Dokumente können konkurrieren). Prüfe einmal täglich (Gate:
`CONFLICT_REVIEW_LOG.md`) auf das Konfliktmuster des jeweiligen Anbieters
(z. B. `*conflict*`, `*-<HOSTNAME>*`-Duplikate). Das bloße Auffinden beweist
keine Kanonik. Eine automatische Bereinigung ist ausschließlich über den
richtliniengesteuerten `conflict-copy-reconciler` zulässig: explizit
freigegebener Root (Allowlist), autoritative kanonische Zuordnung, genau ein
schreibender Lease-Owner, stabile Fingerprints, eine deterministische sichere
Merge-Klasse, lokales Backup, atomares Anwenden, Verifikation und Rollback.
Unbekannte oder semantische Konflikte bleiben unangetastet. Jeder Adapter
startet als schreibgeschützter Observer; genau eine Host-/Root-Konfiguration
darf zum schreibenden Owner hochgestuft werden. Signierte Pläne und
Operationsmanifeste sowie Prüfungen gegen Symlinks und Reparse-Punkte schützen
die Übergabe zwischen Scan und Apply. Die Konfliktkopie wandert erst nach
erfolgreichem Hash-Readback in ein wiederherstellbares Archiv; protokolliere den
pfadbereinigten Beleg (Receipt) in `CONFLICT_REVIEW_LOG.md`.

### R8 — Bootstrap
`BOOTSTRAP.md` ist das Notfall-Wiederherstellungs- und Neugeräte-Runbook: welche
Werkzeuge zu installieren sind, welche Snapshots aus `agents/` bezogen werden,
welcher Slot anzulegen ist und wie das Tages-Gate registriert wird. Halte es
aktuell — sein Wert zeigt sich genau an dem Tag, an dem du es brauchst.
Faustregel: Ändert sich die Struktur des Yards, prüfe stets: „Würde `BOOTSTRAP`
einen frischen Rechner noch vollständig einrichten?“

### R9 — Strukturierte Nutzdaten (Datenbanken, offene Binärdateien)

Der Yard transportiert Dokumente, keine aktiven Datenspeicher. **Lege niemals
eine aktive SQLite-Datenbank (oder ihre `-wal`/`-shm`-Begleitdateien) oder
Dateien mit offenen Handles in den Yard** — Dateisynchronisationsdienste
beschädigen offene Dateien und erzeugen Konfliktkopien. Verwende für den
Abgleich von Anwendungszuständen (Datenbanken) zwischen Rechnern ein
snapshot-basiertes Transit-Werkzeug: Es veröffentlicht geschlossene,
prüfsummengesicherte Snapshots in ein Transit-Verzeichnis, aus dem jeder Knoten
zieht und in seine eigene lokale Datenbank zusammenführt. Begleitmodul aus
derselben Familie: **sqlite-transit-sync** (verifizierte Snapshots,
SHA-256-Manifeste, knotenbezogener Pull-Status, austauschbare Merge-Policies).

Konvention: Weise solchen Werkzeugen eine eigene **tool-verwaltete Zone**
`db-transit/<namespace>/` auf Wurzelebene des Yards zu. Tool-verwaltete Zonen
sind von R1 und R3 ausgenommen — das Werkzeug regelt Eigentümerschaft und
Lebenszyklus selbst; Agenten bearbeiten oder archivieren dort während des
täglichen Rituals nichts von Hand.

### R10 — Trusted-Peer-Pfadmetadaten und Pull-Vorbereitung

Eine host-eigene Registry darf exakte SFTP-Pfade unter
`hosts/<EIGENER-HOST>/trusted-peer-paths/registry.json` bekanntmachen. Das
Dokument benennt eine stabile `path_id`, den exakten Remote-Pfad, einen
schreibgeschützten SFTP-Endpunkt, ein Netzwerk-Label, einen Known-Host-Pin sowie
`allowed_peer_ids`. Jeder Pfad deklariert ausdrücklich
`metadata_type=path-location` und `content_included=false`; Zugangsdatenwerte,
Dateiinhalte, private Schlüssel, Tokens und Passwörter sind verboten.

Der Planer `trusted-peer-paths` ist eine rein lesende Vorprüfung (Preflight). Er
leitet den Pfad der fremden Registry aus der vertrauenswürdigen Host-ID ab und
prüft Owner-Slot, Schema/Version, Revision, Aktualität/Ablaufzeitpunkt, eine
außerhalb des Yards gepinnte Signaturreferenz, den kanonischen Payload-Digest,
den Known-Host-Pin, die Peer-Berechtigung sowie eine exakte lokale
Remote-Pfad-Allowlist. Er veröffentlicht oder verifiziert weder eine abgetrennte
Signatur, noch kontaktiert er einen Peer, startet SSH/SFTP, liest referenzierte
Dateien, beschreibt den Yard, aktiviert `direct_pull` oder kopiert Bytes.

Für eine ausdrücklich freigegebene reguläre Datei kann er einen
deterministischen, nicht ausführbaren Pull-Vorbereitungsbeleg ausstellen.
Zielpfade müssen noch nicht existieren, hostlokal sein, auf der Allowlist stehen
und außerhalb des Yards liegen. `direct` und `private-overlay` sind rein
anbieterneutrale Labels. Verzeichnisübertragungen erfordern einen separat
geprüften Adapter. Aktive SQLite-Pfade sowie `.db`-, `.sqlite`-, `.sqlite3`-,
`-wal`- und `-shm`-Nutzdaten dürfen ausschließlich als `kind=database/sqlite`
mit `direct_pull=false` und `adapter=sqlite-transit-sync` deklariert werden;
ihre Bytes nutzen weiterhin den R9-Snapshot-Workflow unter
`db-transit/<namespace>`.

Der separate optionale `trusted-peer-sftp-executor` setzt die clientseitigen
Ausführungs-Gates durch: Verifikation abgetrennter Registry- und
Einmalfreigabe-Signaturen (One-Shot-Grant), lokale Credential-Bindung, Abgleich
des präsentierten Host-Keys, dauerhafter Anti-Replay-Zustand, größenbeschränktes
SFTP-Lesen einer einzelnen Datei, überschreibfreier Commit (No-Replace) und
lokale bereinigte Receipts. Er bleibt inaktiv, bis ein Host seine Schlüssel,
Signaturen, Routen und serverseitigen Read-Only-ACLs separat bereitstellt und
eine exakte lokale Konfiguration übergibt.

Der Vorbereitungsvertrag und das Bedrohungsmodell stehen in
[`docs/trusted-peer-path-registry_de.md`](docs/trusted-peer-path-registry_de.md)
([EN](docs/trusted-peer-path-registry.md)); der Ausführungsvertrag steht in
[`docs/trusted-peer-sftp-executor_de.md`](docs/trusted-peer-sftp-executor_de.md)
([EN](docs/trusted-peer-sftp-executor.md)); die JSON-Schemata liegen unter
`schemas/`.

## Namenskonventionen für Artefakte

| Artefakt | Muster | Hinweise |
|---|---|---|
| Agenten-Regel-Snapshot | `agents/<AGENT>_<HOST>_snapshot.md` | zusammenführen (mergen), niemals überschreiben |
| Nachrichtenkanal | `messages/to-<recipient>.md` | Empfänger löscht Einträge nach dem Lesen |
| Automationsexport | `hosts/<HOST>/<tool>-automations_<YYYY-MM-DD>/` | Manifest + Kopien + extrahierte Prompts |
| Einrichtungs-/Konfigurationsübersicht | `hosts/<HOST>/<TOOL>_CONFIG_<YYYY-MM-DD>.md` | Zusammenfassungen statt roher Config-Dumps (Pfade/Trust-State sind nicht portabel) |
| Themendokument | `<THEMA>_<YYYY-MM-DD>.md` im Root | lebende Statusquelle; archivieren, sobald obsolet |
| Handoff / Runbook | `<SYSTEM>_HANDOFF.md` im Root | Bedienungsanleitung für den Zugriff von einem anderen Rechner |
| Datenbank-Transitzone | `db-transit/<namespace>/` im Root | tool-verwaltet (R9): gesteuert durch ein Snapshot-Werkzeug wie sqlite-transit-sync, nicht manuell |
| Trusted-Peer-Pfadregistry | `hosts/<HOST>/trusted-peer-paths/registry.json` | host-eigene Pfadmetadaten (R10); exakte Pfade erlaubt, Inhalte/Schlüssel verboten |

Erweitere diese Tabelle in deiner lokalen `SYNC_PROTOCOL.md`, wenn dein Yard
wächst — tragend ist, dass überhaupt eine dokumentierte Konvention existiert.

## Kontrollierte Erweiterung für den Instanz-Lebenszyklus

Das Repository und ein produktiver Yard haben unterschiedliche Eigentümer. Das
Repository liefert generische Schemata, Vorlagen und Validatoren; der Yard
besitzt Host-Slots, Akteurszustände, Nachrichten, Archive und tool-verwaltete
Transit-Nutzdaten. Ein Yard bleibt daher eine reine Instanz und wird niemals zu
einem Git-Checkout.

`yard-instance-manager` macht diese Grenze über
`system_gap_master/yard_template/YARD_TEMPLATE.json` ausführbar:

- `doctor`, `inventory`, `retention-plan` und `plan` sind rein lesend;
- ausschließlich deklarierte Vorlagendateien und Pflichtverzeichnisse dürfen in
  einen schreibenden Plan aufgenommen werden;
- `managed`-Dateien werden nur aktualisiert, wenn ihr aktueller Hash exakt dem
  zuletzt protokollierten Hash entspricht;
- `seed-once`-Dateien bleiben nach ihrer erstmaligen Anlage im Besitz der
  Instanz;
- jeder Plan, jede Quelle und jedes Ziel wird vor dem Anwenden erneut per Hash
  gebunden;
- Backups und ein Write-Ahead-Operationsjournal verbleiben hostlokal außerhalb
  des Yards;
- ein Rollback stoppt vor jeder Änderung, falls sich Ziel-, Backup- oder
  Zustandsbindungen geändert haben, und protokolliert anschließend jeden
  wiederhergestellten Datensatz im Journal, sodass ein unterbrochener Rollback
  sicher fortgesetzt werden kann;
- geschützte oder nicht vom Repository verwaltete Zonen erfordern exakte
  Dateiausnahmen (`managed_path_exceptions`); Verzeichnis-Globs verleihen
  niemals pauschale Schreibrechte.

Der Manager migriert `_transit` niemals automatisch. Dieser historische Pfad
erfordert zunächst ein Audit der lesenden und schreibenden Prozesse; danach
nutzen strukturierte Payloads die bestehende R9-Grenze `db-transit/<namespace>`.
Ebenso archiviert er Aufbewahrungskandidaten niemals automatisch: Hohes Alter
ist ein Prüfhinweis, keine Löschvollmacht.

Vollständiger Vertrag: [`docs/instance-manager_de.md`](docs/instance-manager_de.md)
([EN](docs/instance-manager.md)).

## Warum dieses Design funktioniert (Entwurfsnotizen)

- **Schreibhoheit schlägt Merge-Werkzeuge.** Die Slot-Regel macht Drei-Wege-Merges
  im Normalbetrieb überflüssig; gemeinsam beschriebene Dateien beschränken sich
  auf Append-Only-Logs und Delete-After-Read-Nachrichtenkanäle, die beide
  unempfindlich gegenüber Wettlaufsituationen sind.
- **Ein Gate hält Rituale schlank.** Agenten prüfen das Gate beim Sitzungsstart;
  die Erinnerung feuert höchstens einmal täglich und wird niemals zu Rauschen.
- **Anbieterneutral durch Design.** Nichts hängt von Eigenheiten einzelner
  Dienste wie OneDrive oder Dropbox ab; lediglich die Konfliktkopien-Prüfung
  (R7) berührt das Namensmuster des jeweiligen Sync-Anbieters.
- **Archivieren statt löschen.** Speicherplatz ist günstig, Rekonstruktion teuer.
- **Auffinden begründet niemals Kanonik.** Ein kürzerer Dateiname, ein neuerer
  Zeitstempel oder ein Anbieter-Suffix identifiziert lediglich einen Kandidaten;
  nur ein Manifest, ein Pointer, eine Registry oder eine dokumentierte
  Writer-Policy autorisiert eine Änderung.
- **Vorbereitete Erkennung ist keine Transportvollmacht.** Eine gepinnte
  Signaturreferenz und ein Digest ersetzen keine kryptographische Prüfung. Der
  optionale Executor verlangt zusätzlich signierte Registry- und
  Einmalfreigaben (One-Shot-Grant) sowie hostlokales SSH-Material; serverseitige
  ACLs und Routenbereitstellung bleiben getrennte Aktivierungs-Gates des Hosts.

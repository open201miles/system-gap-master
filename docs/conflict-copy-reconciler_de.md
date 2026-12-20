# Konfliktkopien-Reconciler

[English](conflict-copy-reconciler.md) | [Deutsch](conflict-copy-reconciler_de.md)

`conflict-copy-reconciler` ist die zentrale, nutzerneutrale Mutations-Engine für
Konfliktkopien von Dateisynchronisationsdiensten. Desktop-Agenten-Automationen
und Host-Scheduler fungieren lediglich als Adapter: Sie dürfen Konflikte
erkennen, planen, beobachten und eine Übernahme anfordern, implementieren jedoch
keine eigene Merge-Logik.

## Sicherheitsgrenze

Die Engine führt Änderungen nur dann aus, wenn jedes einzelne Gate grün ist:

1. Das Ziel liegt unterhalb eines ausdrücklich per Allowlist freigegebenen Roots.
2. Eine kanonische Zuordnung benennt beide Dateien und belegt genau eine
   Autoritätsquelle: `manifest`, `pointer`, `registry` oder `writer-policy`.
3. Für den Root liegt eine positive Cloud-Bereitschaftsbestätigung
   (`cloud_ready`) vor, und keine der beiden Dateien ist ein Offline- oder
   Recall-Platzhalter.
4. Es sind weder `LOCK*.txt`, laufende Git-Operationen, uncommittete Git-Pfade,
   instabile Writer, Datenbanken, Archive, Binärdateien oder Secret-Pfade noch
   geheimnisähnliche Inhalte beteiligt.
5. Der Scan-Fingerprint stimmt zum Zeitpunkt des Apply weiterhin überein.
6. Genau ein Adapter hält den Root-Lease.
7. Eine deterministische Merge-Klasse liefert ein syntaktisch valides Ergebnis.
8. Sowohl die kanonische Datei als auch das wiederherstellbare Archiv bestehen
   den Hash-Readback.
9. Jede Pfadkomponente ist eine reguläre Datei bzw. ein reguläres Verzeichnis:
   Symlinks, Windows-Reparse-Punkte, Junctions, Alternate Data Streams und
   reservierte Gerätenamen brechen fail-closed ab.
10. Der Plan und das lokale Operationsmanifest tragen einen an das Host-Secret
    gebundenen HMAC und stimmen mit aktuellem Akteur, Modus und vollständigem
    Konfigurations-Digest überein.

Alle übrigen Kandidaten bleiben mit einem eindeutigen Blocker-Code unverändert
an Ort und Stelle. Ein LLM darf eine Prüfzusammenfassung vorbereiten, doch
Freitext ist niemals eine hinreichende Mutationsvollmacht.

## Automatische Merge-Klassen

| Klasse | Nachweis |
|---|---|
| `exact` | Beide SHA-256-Hashes sind identisch. Der kanonische Inhalt wird nicht neu geschrieben. |
| `append-only-text` | Die UTF-8-Konfliktkopie beginnt bytegenau mit dem kanonischen Inhalt und ergänzt ausschließlich ein zeilenbündiges Suffix. |
| `three-way-text` | Die Richtlinie liefert einen gemeinsamen Basispfad samt SHA-256; Änderungen beider Seiten überlappen sich nicht. |
| `json-object` | Expliziter Adapter; rekursive Objektschlüssel sind identisch oder disjunkt. Abweichende Skalar- oder Listenwerte brechen fail-closed ab. |

Für YAML, TOML auf Laufzeiten ohne `tomllib`, beliebigen Quellcode, opake
Binärformate und Datenbanken existiert kein generischer Merge-Adapter. Ergänze
bei Bedarf einen Domänenadapter mit Test-Fixtures und Konsumentenvalidierung,
statt das generische Gate aufzuweichen.

Ein Dateinamensmuster beweist nicht, dass zwei Dateien dasselbe Dokument
darstellen. Bevor ein `json-object`-Merge versucht wird, prüft
`json_schema_mismatch()` die Felder `schema_version` und `generated_by`: Ist
eines dieser Felder auf beiden Seiten mit unterschiedlichem Wert vorhanden,
bricht das Paar fail-closed mit `structural-schema-mismatch:<field>` ab — selbst
wenn disjunkte Top-Level-Schlüssel ansonsten konfliktfrei zusammengeführt werden
könnten. Ist ein Feld nur auf einer Seite vorhanden, gilt das nicht als
Konflikt, sondern entspricht dem Normalfall einer echten Konfliktkopie, bei der
eine Seite ein neu eingeführtes Generatorfeld noch nicht übernommen hat. Diese
Prüfung ist bewusst enger gefasst als „Top-Level-Schlüssel unterscheiden sich“:
Ausgaben zweier unabhängiger Generatoren ohne gemeinsamen Schlüssel (und ohne
gemeinsames `schema_version` oder `generated_by`) werden weiterhin nach der
dokumentierten Regel disjunkter Schlüssel zusammengeführt, da der Adapter sie
nicht von legitimen, disjunkten Einstellungszusätzen zweier Hosts unterscheiden
kann. Ob `json-object` stattdessen zwingend einen übereinstimmenden
Schema-Marker verlangen soll, entscheidet der jeweilige Konfigurations-Owner des
Roots, nicht diese Engine.

## Konfiguration

Ausgangspunkt ist [`examples/conflict-reconciler.config.example.json`](../examples/conflict-reconciler.config.example.json).
Das Zustandsverzeichnis muss lokal und außerhalb des synchronisierten Roots
liegen. Es enthält Leases, Operationsmanifeste, Backups und pfadbereinigte
Receipts.

`cloud_ready` ist eine Instanzbestätigung und kein automatischer
Discovery-Standardwert. Setze das Feld erst auf `true`, nachdem der Host-Adapter
bestätigt hat, dass der konfigurierte Root lokal verfügbar ist. Windows-Recall-/
Offline-Attribute sowie macOS-`.icloud`-Platzhalter werden unabhängig davon
zusätzlich blockiert.

Zuordnungen (Mappings) sind bewusst explizit gehalten. Ein Dateinamensdetektor
kann weitere Kandidaten finden, meldet diese ohne Zuordnung jedoch als
`canonical-authority-missing`.

Manche Yards führen konstruktionsbedingt hostspezifische Artefakte, deren Namen
auf ein Host-Token enden (etwa ein hostbezogenes Statusprotokoll, ein
Registry-Snapshot oder ein Scan-Manifest mit angehängtem Host-Suffix). Ein
reiner `-HOST`-Suffix-Detektor würde diese Dateien als Konfliktkopien-Kandidaten
melden und die Prüfung mit Fehlalarmen belasten, obwohl sie das Gate der
kanonischen Zuordnung ohnehin nie passieren könnten. Über `exempt_name_patterns`
(eine Liste regulärer Ausdrücke gegen den root-relativen POSIX-Pfad) lässt sich
die eigene Namenskonvention des Yards vollständig vom Scan ausnehmen, statt nur
unzugeordnet zu bleiben. Verzeichnisse mit dem exakten Namen `_archive`
(unabhängig von Groß-/Kleinschreibung) werden unabhängig von der Konfiguration
immer übersprungen.

`max_files` und `max_file_bytes` begrenzen jeden Lauf. Übergroße Kandidaten
werden zur Identifikation gehasht, aber niemals in die Merge-Engine geladen.

`mode` steht standardmäßig auf `observer`. Observer-Konfigurationen dürfen
scannen und einen signierten Plan erzeugen, werden von `apply`, `reconcile` und
`rollback` jedoch abgewiesen. Genau eine Konfiguration pro Host/Root darf
`mutating-owner` nutzen. Alle Adapter auf diesem Host müssen dasselbe
hostlokale Konfigurations- und Zustandsverzeichnis teilen, da sie andernfalls
den pfadabgeleiteten Lease nicht gemeinsam nutzen können.

`receipt_salt` ist verpflichtend, persistent und mindestens 16 Zeichen lang.
Erzeuge bei der Host-Einrichtung einen Wert mit hoher Entropie, bewahre ihn
außerhalb des synchronisierten Yards auf und schütze die Konfiguration mit
hostlokalen Dateirechten. Der Wert dient sowohl zum Signieren von Plänen und
Operationsmanifesten als auch zum Salzen der Pfadkennungen in Receipts.

Lease-Erstellung, Übernahme abgelaufener Leases, Verlängerung und Freigabe
teilen sich eine persistente hostlokale Guard-Datei. Deren Betriebssystemsperre
wird bei einem Prozessabsturz direkt vom Kernel freigegeben; der harmlose
Guard-Inode bleibt bestehen und benötigt daher keine Bereinigung verwaister
Locks. Eine Verlängerung schreibt und synchronisiert per `fsync` eine eindeutige,
überschreibfreie temporäre Datei, prüft Guard, aktuellen Lease-Fingerprint,
Token und Ablaufzeit gegen und ersetzt den Lease erst danach atomar. Ein
unterbrochener temporärer Schreibvorgang lässt den aktiven Lease somit intakt;
eine verwaiste Temp-Datei bleibt wirkungslos.

Ein fehlerhaft formatierter Lease bricht fail-closed ab, solange er frisch ist.
In Quarantäne verschoben werden darf er nur dann, wenn der Adapter ausdrücklich
zur Übernahme abgelaufener Leases autorisiert ist und die stabile `mtime` der
Datei älter als die konfigurierte Lease-TTL ist. Dieses Alters-Gate erlaubt die
Erholung nach einem älteren abgestürzten Writer, ohne aktive oder frische
Korruption fälschlich als abgelaufenen Lease zu behandeln.

Ein Rollback prüft vorab jeden Datensatz und bindet Lease, Pfade, kanonische
Datei, Konfliktkopie, Archiv und Backups unmittelbar vor jeder einzelnen
Mutation erneut. Eine fehlende Konfliktkopie wird überschreibfrei neu angelegt.
Wiederherstellbare Archive bleiben als unveränderliche Rollback-Belege erhalten
und werden durch einen Rollback niemals bereinigt.

## CLI und API

```bash
conflict-copy-reconciler scan --config ./conflict-reconciler.config.json
conflict-copy-reconciler plan --config ./conflict-reconciler.config.json \
  --output ./plan.json
conflict-copy-reconciler apply --config ./conflict-reconciler.config.json \
  --plan ./plan.json
conflict-copy-reconciler reconcile --config ./conflict-reconciler.config.json
conflict-copy-reconciler verify --config ./conflict-reconciler.config.json \
  --operation-id <OPERATION_ID>
conflict-copy-reconciler rollback --config ./conflict-reconciler.config.json \
  --operation-id <OPERATION_ID>
conflict-copy-reconciler canary
```

Derselbe Ablauf steht programmatisch über `ConflictCopyReconciler.scan()`,
`.plan()`, `.apply()`, `.verify()` und `.rollback()` bereit.

`reconcile` plant und wendet ausschließlich `ready`-Einträge an. Blockierte
Einträge bleiben unangetastet. Der ausgegebene Beleg (Receipt) enthält weder
absolute Pfade noch Dateiinhalte oder unverschlüsselte relative Dateinamen,
sondern verwendet gesalzene Pfad-Hashes. Das lokale Operationsmanifest bewahrt
root-relative Pfade auf, da ein Rollback sie benötigt. Kopiere dieses private
lokale Manifest niemals in einen gemeinsamen Yard.

## Automationsvertrag für Desktop-Agenten

Verwende die Aufgabenvorlage unter
`system_gap_master/yard_template/runners/desktop-agent/conflict-copy-reconciler.task.json`.

- Titel: `<APP_DISPLAY_NAME> — Conflict Copy Reconciler`.
- Jede installierte Desktop-Agenten-App darf eine Observer-Aufgabe führen.
- Genau ein Adapter pro Host-/Root-Scope läuft im Modus `mutating-owner`.
- Eine zweite App darf erst nach Ablauf des Leases sowie gemäß einer
  Instanzrichtlinie übernehmen, die die Übernahme abgelaufener Leases
  ausdrücklich freigibt.
- Native Automations-APIs bzw. -Oberflächen des jeweiligen Anbieters sind
  verpflichtend. Bietet ein Anbieter keinen unterstützten Headless-Updateweg,
  hinterlasse einen hostlokalen Einrichtungsauftrag, statt seine private
  Registry direkt zu bearbeiten.
- Eine Scheduler-Registrierung ist noch kein erfolgreicher Lauf. Bewahre sowohl
  für den Registrierungs-Readback als auch für einen echten Canary-/Probelauf
  jeweils einen Beleg auf.
- Observer-Aufgaben führen `plan` aus und rufen niemals `reconcile` auf. Die
  Aufgabenvorlage enthält getrennte Befehle für beide Modi.

## macOS-Runner

`system_gap_master/yard_template/runners/macos/` enthält einen nutzerneutralen
Shell-Runner sowie eine LaunchAgent-Vorlage. Ersetze die Platzhalter bei der
Host-Einrichtung und halte den tatsächlichen Root, das Zustandsverzeichnis, den
Zeitplan und die Log-Pfade in einer hostlokalen Konfiguration. Der Runner
enthält weder eingebettete Benutzernamen noch Volume-Namen und ruft dieselbe
Engine auf wie unter Windows. Standardmäßig läuft er im Observer-Modus; der
hostlokale LaunchAgent darf erst nach Erfüllung der folgenden Gates — und erst
nachdem alle übrigen Adapter für diesen Root nachweislich als Observer laufen —
auf `mutating-owner` umgestellt werden.

Installation erst nach Erfüllung dieser fünf Voraussetzungen:

1. ein temporärer `canary`-Lauf auf diesem Mac ist grün;
2. die Konfiguration definiert einen expliziten Root und genau einen Owner;
3. Festplattenvollzugriff (Full Disk Access) ist erteilt, sofern der gewählte
   Root dies erfordert;
4. `plutil -lint` und der Readback via `launchctl print` sind grün;
5. ein Observer-Lauf hat vor Aktivierung des automatischen Apply einen gültigen
   Receipt erzeugt.

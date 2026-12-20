# Lebenszyklus-Manager für Yard-Instanzen

[English](instance-manager.md) | [Deutsch](instance-manager_de.md)

`yard-instance-manager` bildet die kontrollierte Bereitstellungsgrenze zwischen
einem lokalen `system-gap-master`-Repository-Klon und einem produktiven
gemeinsamen Yard. Der Yard ist kein Git-Checkout. Generische Vorlagen werden im
lokalen Klon entwickelt und getestet; anschließend darf ein gespeicherter Plan
ausschließlich die in `system_gap_master/yard_template/YARD_TEMPLATE.json`
deklarierten Pfade erstmalig anlegen oder aktualisieren.

## Eigentumsmodell (Ownership)

Das Vorlagenmanifest unterscheidet vier maßgebliche Eigentumsklassen:

- `repo`: generische Struktur oder Dokumentation aus diesem Repository;
- `instance`: lokal kuratierte Inhalte der jeweiligen Yard-Instanz;
- `host` oder `actor`: Inhalte, die von genau einem Host oder Zugangsweg
  geschrieben werden;
- `tool`: eine tool-verwaltete Lebenszykluszone wie `db-transit/<namespace>`.

Dateien nutzen zusätzlich einen von zwei Modi:

- `managed`: eine spätere Vorlagenversion darf die Datei nur aktualisieren, wenn
  ihr aktueller Hash noch exakt mit dem Hash übereinstimmt, den die letzte
  erfolgreiche Operation protokolliert hat;
- `seed-once`: Datei bei Fehlen einmalig anlegen und danach die Instanzkopie
  unangetastet bewahren.

Jede nicht erfasste oder lokal geänderte `managed`-Datei blockiert den Plan. Ein
passender Dateiname, ein neuerer Zeitstempel oder ein Host-Suffix begründet
niemals Änderungsautorität. Verwaltete Dateien unterhalb geschützter oder nicht
vom Repository besessener Verzeichnisse verlangen einen exakten Eintrag unter
`managed_path_exceptions` im Vorlagenmanifest; ein breites Glob-Muster kann
Host-, Nachrichten-, Archiv- oder Tool-Nutzdaten niemals stillschweigend in
verwaltete Vorlagendaten verwandeln.

## Schreibgeschützte Prüfung

```bash
yard-instance-manager doctor \
  --yard-root /path/to/shared/SYNC

yard-instance-manager inventory \
  --yard-root /path/to/shared/SYNC

yard-instance-manager retention-plan \
  --yard-root /path/to/shared/SYNC \
  --legacy-host-slot laptop --legacy-host-slot workstation
```

`doctor` prüft die deklarierte Struktur, Eigentumskollisionen, die Integrität
des Instanzzustands, veraltete Vorlagenstände, Link-Grenzen sowie den
historischen `_transit`-Marker. `inventory` klassifiziert Einträge der obersten
Ebene ohne jede Änderung. `retention-plan` identifiziert alte Host-Artefakte,
liegengebliebene Nachrichten, alte Archive und flache Host-Slots, setzt jedoch
für jeden Kandidaten `safe_to_apply=false`: Leser, Schreiber, Referenzen und
Empfangsbestätigungen müssen separat nachgewiesen werden. Wiederholbare
`--legacy-host-slot`-Argumente ermöglichen es älteren Instanzen, vor v1 auf
Wurzelebene angelegte Slots offenzulegen, ohne private Rechnernamen im
öffentlichen Werkzeug hartzukodieren.

Der historische Pfad `_transit/<publisher>` wird niemals automatisch verschoben.
Zuerst müssen seine lesenden und schreibenden Prozesse identifiziert werden;
danach wechseln strukturierte Nutzdaten auf den bestehenden R9-Adapter
`db-transit/<namespace>` von `sqlite-transit-sync`.

## Planen, Aktualisieren und Verifizieren

```bash
yard-instance-manager plan \
  --yard-root /path/to/shared/SYNC \
  --output /host-local/review/yard-plan.json

# JSON prüfen. Upgrade verweigert jeden Plan mit Blockern.
yard-instance-manager upgrade \
  --plan /host-local/review/yard-plan.json \
  --state-dir /host-local/system-gap-master-state

# Ein zweiter Plan darf keine create/update-Aktionen mehr enthalten.
yard-instance-manager plan \
  --yard-root /path/to/shared/SYNC
```

Der Plan ist per SHA-256 an seinen Inhalt und an das Vorlagenmanifest gebunden.
Der Apply-Schritt prüft jeden Quell- und Ziel-Hash erneut, weist Symlink-,
Junction- und Reparse-Grenzen ab, erstellt lokale Backups vor Aktualisierungen,
schreibt vor der ersten Änderung am Yard ein integritätsgeschütztes hostlokales
Write-Ahead-Operationsjournal, ersetzt Dateien atomar und schreibt eine kompakte
Zustandsdatei `.system-gap-instance.json` in den Yard. Operationsmanifeste und
Backups verbleiben im hostlokalen Zustandsverzeichnis außerhalb sowohl des Yards
als auch des Repository-Klons. Die paketierte Vorlage ist der Standard;
`--template-root` wählt eine ausdrücklich geprüfte Entwicklungsvorlage.

Der gemeinsame Instanzzustand enthält eine zufällige stabile `instance_id`,
Vorlagen-Hashes und relative verwaltete Pfade, jedoch keinen absoluten lokalen
Yard-Pfad. Dadurch bleibt der Zustand zwischen Windows, macOS und Linux
portabel. Sein exakter Vor-Plan-Hash wird vor dem Apply erneut gegengeprüft.
Schreibende Läufe erfordern weiterhin genau einen extern abgestimmten
Rollout-Owner für den Yard; ein Dateisynchronisationsdienst ist kein verteilter
Lock-Service.

### Hostübergreifende POSIX-Modus-Drift

`plan` liest den tatsächlichen POSIX-Modus jeder verwalteten Datei (`os.stat`;
unter Windows übersprungen, da Dateimodi dort nicht portabel abgebildet werden).
Spielt ein Dateisynchronisationsdienst eine ansonsten byteidentische verwaltete
Datei auf einem zweiten POSIX-Host mit einem anderen Modus ein als in der
Vorlage deklariert (etwa `0644` statt deklariertem `0755`), blockiert `plan` mit
`untracked-or-modified-managed-mode`, statt die Abweichung stillschweigend zu
akzeptieren. Das ist Absicht und kein Fehler: Ein reiner Inhaltsvergleich kann
ein harmloses Sync-Artefakt nicht von einer echten Berechtigungsregression
unterscheiden (ein ausführbares Hilfsskript, das sein Ausführungsbit verliert,
zeigt exakt dieses Muster); der Manager behandelt beide Fälle identisch und
bricht fail-closed ab.

Um den Blocker aufzulösen, stelle den deklarierten Modus auf dem betroffenen
Host wieder her und führe `plan` erneut aus:

```bash
chmod <declared-posix-mode> /path/to/shared/SYNC/<relative-path>
yard-instance-manager plan --yard-root /path/to/shared/SYNC
```

Der deklarierte Modus jeder verwalteten Datei steht im Vorlagenmanifest
(`posix_mode`, z. B. `"0755"`); ein blockierter `doctor`-Lauf weist ihn im
Blocker-Eintrag direkt als `source_mode` neben dem abweichenden `target_mode`
aus. Schwäche diese Prüfung niemals zu einer bloßen Warnung ab — Modus-Drift ist
selten genug, dass ein manuelles `chmod` kaum Aufwand bedeutet, während die
Herabstufung einer echten Berechtigungsänderung genau jene schleichende Erosion
zuließe, die diese Fail-Closed-Prüfung verhindert.

## Rollback

```bash
yard-instance-manager rollback \
  --operation-id <hex-operation-id> \
  --yard-root /path/to/shared/SYNC \
  --state-dir /host-local/system-gap-master-state
```

Ein Rollback verifiziert zunächst das vollständige Operationsmanifest, jedes
aktualisierte oder bereits wiederhergestellte Ziel, jedes Backup sowie den
aktuellen Instanzzustand. Vor der ersten Änderung protokolliert er den Zustand
`rolling-back` im Journal und schreibt das Journal nach jedem Datensatz fort.
Bricht ein Prozess zwischen einer Dateiwiederherstellung und dem
Journaleintrag ab, setzt derselbe Befehl anhand der gemessenen Vorher-/Nachher-
Hashes nahtlos auf. Durch die Operation neu angelegte Dateien werden nur
entfernt, wenn ihre Hashes unverändert sind; aktualisierte Dateien und
POSIX-Modi werden wiederhergestellt; Verzeichnisse werden nur entfernt, wenn die
Operation sie angelegt hat und sie leer geblieben sind. Auch ein `applying`-
Journal eines abgebrochenen Upgrades kann demselben Rollback-Befehl übergeben
werden.

<a id="partner-handoff-read-only"></a>
## Partner-Handoff (schreibgeschützt)

Ein externes Installer- oder Partnersystem kann eine hashgebundene
Zusammenfassung eines Yards anfordern, ohne dadurch irgendwelche Rechte am Yard
zu erlangen:

```bash
yard-instance-manager installer-handoff \
  --yard-root /path/to/shared/SYNC \
  --profile-path /review/system-profile.json --profile-sha256 <64-hex> \
  --observation-path /review/deployment-observation.json --observation-sha256 <64-hex> \
  --target-host <stable-host-id> --inventory-host <stable-host-id>
```

Der Befehl gibt genau ein JSON-Dokument nach dem Schema
`system-gap.installer-export.v1` aus. Es enthält ein `handoff`-Objekt
(`ellmos.system-gap.handoff.v1`) sowie `sync_evidence`
(`ellmos.installer.sync-evidence.v1`), jeweils mit eigenem `content_hash`.

Vor dem Export wird geprüft:

- Beide Eingabedateien sind über einen vollständigen SHA-256-Hash gepinnt, sind
  JSON-Objekte und höchstens 64 KiB groß. Jede Byte- oder Pin-Abweichung bricht
  den Lauf ab.
- Das Systemprofil muss das native Schema `ellmos.system.v1` mit der ID
  `bach-agent-system` verwenden, die Deployment-Beobachtung das Schema
  `codex.bach.deployment-observation.v1`. Jedes andere Profil- oder
  Beobachtungsschema erfordert einen expliziten Adapter und wird abgewiesen.
- Der Host der Beobachtung muss exakt `--target-host` entsprechen; beide
  Host-IDs dürfen ausschließlich `A-Za-z0-9._-` enthalten.
- Die Beobachtung muss eine Zeitzone führen, darf nicht aus der Zukunft stammen
  (5 Minuten Toleranz), darf höchstens 24 Stunden alt sein und muss einen
  unveränderlichen 40-stelligen Hex-Quellcommit benennen.
- Auf Yard-Seite läuft dieselbe nicht-mutierende Inventur wie bei `inventory`;
  aufgenommen werden ausschließlich Metadaten und Zählwerte, niemals
  Dateiinhalte.
- Der Export enthält absolute lokale Pfade (`yard_root` sowie `path` beider
  gepinnten Quellen). Behandle ihn als privat und veröffentliche ihn nicht
  ungefiltert.

Was der Befehl bewusst nicht tut: Er führt keine Laufzeitprobe, Übernahme
(Adoption), Freigabe oder Berechtigungserteilung (Grant) aus, verifiziert keinen
entfernten Yard und macht aus einer externen Beobachtung kein Auditergebnis. Das
Feld `limits` des Handoffs wiederholt diese Grenzen ausdrücklich, und
`mutation_performed`, `approval_created` sowie `grant_created` stehen immer auf
`false`. Der Exporter schreibt niemals in den Yard.

## Abgrenzung

- Der Manager führt niemals `git` innerhalb des Yards aus.
- Er bearbeitet niemals nicht deklarierte Pfade, Host-Inhalte, Nachrichten,
  Archive oder `db-transit`-Nutzdaten.
- Er richtet weder ein neues Betriebssystem noch Anbieter-Regeldateien ein. Das
  gehört in einen Installer oder eine Agent-Bridge; dieses Modul hält lediglich
  einen bestehenden Multi-System-Yard konsistent.
- Ein Digest erkennt versehentliche Plan- oder Zustandskorruption; er ist weder
  eine kryptographische Signatur noch ein Autorisierungstoken. Zugriffskontrolle
  und Release-Freigaben bleiben externe Gates.

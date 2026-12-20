# Trusted-Peer-Pfadregistry: reine Vorbereitung

[English](trusted-peer-path-registry.md) | [Deutsch](trusted-peer-path-registry_de.md)

`trusted-peer-paths` validiert cloud-sichere Pfadmetadaten und erzeugt einen
deterministischen Pull-Vorbereitungsbeleg. Das Modul ist ausdrücklich **kein
Transfer-Client**. Es veröffentlicht keine Registry, öffnet keine
Netzwerkverbindung, startet kein SSH/SFTP, liest keine referenzierte
Credential-, Key-, Signatur- oder Known-Hosts-Datei, kopiert keine Bytes und
legt kein Ziel an.

Der Vertrag trennt Pfadmetadaten von Inhalten:

- Eine Registry darf einen exakt freigegebenen SFTP-Pfad enthalten.
- Jeder Eintrag trägt `metadata_type=path-location` und
  `content_included=false`.
- Credential-Werte, Dateiinhalte, private Keys, Tokens und Passwörter werden
  abgelehnt.
- Signaturreferenz, Payload-Digest und Known-Host-Pin sind Metadaten. Sie
  beweisen nicht, dass ein externer Verifier oder SSH-Client sie verwendet
  hat.

Das ist die V4-Preflight-Grenze. Eine echte Zwei-Host-Aktivierung bleibt eine
separate, geprüfte Änderung.

## Eigentum und Dateien

Der Validator leitet genau einen Lesepfad ab:

```text
<YARD>/hosts/<TRUSTED_HOST_ID>/trusted-peer-paths/registry.json
```

Die `host_id` im Dokument muss zum Slot passen. Die CLI kennt weder
`publish`, `pull`, `--apply` noch `--output`; Ergebnisse erscheinen nur auf
stdout. Diese Capability ändert daher weder den Yard noch einen fremden Slot.

Die lokale Policy liegt außerhalb des Yards und enthält ausschließlich
Trust-Metadaten:

- lokale Host- und Peer-ID;
- exakte Trusted-Host-ID und minimale Revision;
- gepinnte Signaturmethode, Key-ID und Signaturreferenz-URN;
- exakte Remote-Pfad-Allowlist;
- erlaubte Netzlabels `direct` und/oder `private-overlay`;
- Zuordnung Endpoint zu Known-Host-SHA-256-Pin;
- host-lokale Zielroots und Grenzen für Alter/TTL der Registry.

Authentisierungsidentität, Key-Pfad, Credential-Pfad für einen Client,
SSH-Executable und Transferbefehl gehören nicht hinein.

## Registry-Gates

Die Validierung bricht fail-closed ab, sofern nicht alle zehn Bedingungen gelten:

1. striktes UTF-8-JSON ohne doppelte Schlüssel oder nicht-endliche Zahlenwerte;
2. exakte v2-Schemafelder und kanonische IDs;
3. der Pfad entspricht dem abgeleiteten host-eigenen Slot ohne Symlink-,
   Junction- oder Reparse-Durchquerung, und das geöffnete Handle bewahrt die
   geprüfte Dateiidentität;
4. `host_id`, Mindest-Revision, Veröffentlichungsalter und Ablauf/TTL sind gültig;
5. Signaturalgorithmus, Key-ID und Signaturreferenz-URN stimmen exakt mit den
   außerhalb des Yards gesetzten lokalen Pins überein;
6. `payload_sha256` entspricht dem kanonischen JSON ohne `signature_reference`;
7. jeder Endpunkt ist schreibgeschütztes SFTP mit dem Label `direct` oder
   `private-overlay`;
8. jeder Endpunkt-Pin stimmt exakt mit dem lokalen Known-Host-Pin überein;
9. jeder veröffentlichte Remote-Pfad steht exakt auf der lokalen Allowlist;
10. die Metadaten enthalten weder Secret-/Content-Felder noch erkennbare
    Geheimnismuster.

Der Payload-Digest erkennt versehentliche oder ungeprüfte Dokumentänderungen,
authentisiert jedoch **keinen** Publisher. Deshalb meldet der Beleg ausdrücklich
`cryptographic_signature_verified=false`; für die Aktivierung ist ein separat
geprüfter Verifier für abgetrennte Signaturen Pflicht.

## Pull-Plan-Gates

`pull-plan` verlangt zusätzlich:

- der konfigurierte lokale Peer steht in `allowed_peer_ids`;
- `direct_pull` steht in der validierten Registry bereits auf `true` (das Modul
  setzt es nie);
- ausschließlich `kind=file` ist zulässig;
- das exakte Ziel existiert noch nicht, sein Elternordner existiert, es liegt in
  einem konfigurierten host-lokalen Ziel-Root außerhalb des Yards und quert
  keinen Symlink-, Junction- oder Reparse-Punkt;
- SQLite-artige Pfade bleiben ausnahmslos `kind=database/sqlite`,
  `direct_pull=false`, `adapter=sqlite-transit-sync`;
- Verzeichnisse bleiben nicht-direkt und benötigen einen separat geprüften Adapter.

Der entstehende Beleg ist für dieselbe Registry, Policy und dasselbe Ziel
deterministisch. Seine `plan_id` ist der SHA-256-Hash des kanonischen
Belegrumpfs. Er meldet stets:

```json
{
  "status": "prepared-no-transfer",
  "executable": false,
  "network_contacted": false,
  "file_transfer_performed": false,
  "referenced_files_read": false
}
```

Er gibt weder einen Shell-Befehl noch eine Anbieterauswahl aus.

## CLI

```bash
trusted-peer-paths validate --config <HOST_LOCAL_CONFIG> --host-id HOST-A
trusted-peer-paths list --config <HOST_LOCAL_CONFIG> --host-id HOST-A
trusted-peer-paths resolve --config <HOST_LOCAL_CONFIG> \
  --host-id HOST-A --path-id service-credential-file
trusted-peer-paths pull-plan --config <HOST_LOCAL_CONFIG> \
  --host-id HOST-A --path-id service-credential-file \
  --destination /host-local/imports/credentials.json
```

Die API besteht aus `TrustedPeerPathRegistry.validate`, `list_paths`,
`resolve` und `pull_plan`. Die Kompatibilitätsmethoden `publish` und `pull`
brechen ohne Seiteneffekt ab.

Die Beispiele enthalten bewusst `REPLACE_WITH_...`-Platzhalter. Sie erfinden
keine operativen Pins oder Keys und scheitern zur Laufzeit, bis unabhängig
verifizierte Werte eingesetzt wurden.

## Separate Ausführungsgrenze

Der optionale `trusted-peer-sftp-executor` implementiert jetzt die getrennt
prüfbare clientseitige Ausführungsgrenze, ohne diesen Planer zu verändern.
Siehe [`trusted-peer-sftp-executor_de.md`](trusted-peer-sftp-executor_de.md)
([EN](trusted-peer-sftp-executor.md)). Seine bloße Installation provisioniert,
plant oder autorisiert keinen Host.

## Verbleibende Host-Gates für die echte Zwei-Host-Aktivierung

Vorbereitung ist keine Transferautorisierung. Eine echte Aktivierung erfordert
sämtliche folgenden Schritte mit Nachweisen von beiden Hosts:

1. Publisher-Key provisionieren und abgetrennte Signatur mit einem separat
   geprüften Verifier prüfen.
2. Echten SSH-Host-Key-Fingerprint out of band beziehen, lokal pinnen und im
   gewählten SSH-Client verifizieren.
3. Dedizierten Server-Account mit read-only ACL auf exakt freigegebene Pfade
   einrichten; Schreibzugriff und andere Reads müssen nachweislich scheitern.
4. Route `direct` oder `private-overlay` auswählen, autorisieren und prüfen, ohne
   die providerneutrale Registry umzubauen.
5. Authentisierungsmaterial außerhalb des Yards und dieses Moduls
   provisionieren; der Preflight darf es nie lesen.
6. Separaten shell-freien, Strict-Host-Key-, No-Overwrite- und
   Download-beschränkten Executor samt exakter Hostkonfiguration installieren
   und reviewen.
7. Unmittelbar vor jedem Transfer Registry-Frische, Signatur, Pin,
   Peer-Allowlist und Zielberechtigungen erneut prüfen.
8. Auditierbaren Anti-Replay-State und Transferbelege ergänzen, ohne fremde
   Slots zu schreiben oder sensible Inhalte in den Yard zu legen.
9. Zwei-Host-Negativtests für falschen Pin, stale Registry, gesperrten Pfad,
   gesperrten Peer, Schreib-/Overwrite-Versuch und Routenausfall bestehen.
10. Explizite Aktivierungsfreigabe einholen. Der Planer aktiviert weder
    `direct_pull` noch einen Transfer; der Executor verlangt für jeden Versuch
    eine signierte Einmalfreigabe.

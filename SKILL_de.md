---
name: system-gap-master
description: Tägliches rechnerübergreifendes Synchronisationsritual für Multi-Agenten-Setups. Verwenden, wenn der Nutzer "/sync", "führe den Sync aus" oder "prüfe den Sync-Yard" sagt, wenn eine Erinnerung beim Sitzungsstart meldet, dass der heutige Sync fehlt, oder wenn Wissen über den gemeinsamen Sync-Ordner von einem Rechner oder Agenten auf einen anderen übertragen werden soll.
---

[English](SKILL.md) | [Deutsch](SKILL_de.md)

# system-gap-master — das tägliche Sync-Ritual (v1)

Du führst die tägliche Synchronisation zwischen diesem Rechner und den übrigen
Rechnern und Agenten desselben Nutzers über den gemeinsamen Sync-Ordner (den
„Yard“) durch. Die Regeln stehen in [`PROTOCOL_de.md`](PROTOCOL_de.md)
([EN](PROTOCOL.md)) im Repository bzw. `SYNC_PROTOCOL.md` (Kopie im Yard) — die
Slot-Regel (R1) und das Geheimnisverbot (R6) sind unverhandelbar.

**Konfiguration:** Der Yard-Pfad stammt (in dieser Reihenfolge) aus der
Umgebungsvariable `SYSTEM_GAP_MASTER_DIR`, aus der Regeldatei des Agenten
(`CLAUDE.md`/`AGENTS.md`) oder aus einer einmaligen Rückfrage beim Nutzer.
`<HOST>` bezeichnet den Namen dieses Rechners.

## Ablauf

1. **Gate-Prüfung** — `python scripts/system_gap_daily_check.py check` (oder
   lies `DAILY_SYNC_LOG.md` direkt). Existiert die heutige Zeile für `<HOST>`
   bereits → kurz melden und beenden; das Ritual läuft einmal pro Tag.
2. **Konfliktkopien-Prüfung (R7)** — führe den Scan/Plan von
   `conflict-copy-reconciler` für die ausdrücklich konfigurierten Roots aus.
   Das Auffinden beweist niemals Kanonik. Wende ausschließlich Kandidaten an,
   die durch eine autoritative Zuordnung und eine deterministische sichere
   Merge-Klasse als `ready` markiert sind. Die Engine verantwortet Lease,
   Backup, atomares Schreiben, Verifikation, wiederherstellbares Archiv und
   Rollback. Lasse jeden blockierten Kandidaten unangetastet und protokolliere
   in `CONFLICT_REVIEW_LOG.md` ausschließlich den pfadbereinigten Beleg/Status.
   Führe Observer-Konfigurationen nur mit `plan` aus; rufe niemals `reconcile`
   auf, sofern dieser Host/Root nicht der einzige dokumentierte schreibende
   Owner ist.
3. **Eingang lesen (Inbound)** —
   - `messages/to-<HOST>.md` und `messages/to-<dein-agentenname>.md`: arbeite
     jeden Eintrag ab, überführe dauerhaft relevante Informationen in lokale
     Regeldateien oder Dokumentationen und LÖSCHE anschließend die gelesenen
     Einträge (leerer Kanal = nichts Neues).
   - Slots anderer Hosts (`hosts/<ANDERER-HOST>/`) und Themendokumente im Root:
     sichte neue Einträge seit dem letzten Sync; integriere, was diesen Rechner
     betrifft (installieren, konfigurieren, festhalten), und verschiebe
     vollständig integrierte Punkte nach `_archive/` — jedoch nur Einträge, die
     an diesen Rechner adressiert oder überall als erledigt markiert sind.
   - Trusted-Peer-Registries: verwende `trusted-peer-paths list|resolve` mit der
     hostlokalen Vertrauenskonfiguration. `pull-plan` erzeugt ausschließlich
     Vorbereitungsmetadaten: Es kontaktiert keinen Peer, liest keine
     referenzierten Dateien und führt keinen Transfer durch. Signaturprüfung
     und jeglicher Executor bleiben getrennte Aktivierungs-Gates.
     SQLite-/`-wal`-/`-shm`-Pfade bleiben ausnahmslos auf der R9-Route über
     `sqlite-transit-sync` und `db-transit/<namespace>`.
4. **Ausgang schreiben (Outbound)** —
   - Aktualisiere den eigenen Slot `hosts/<HOST>/` mit allem, was die anderen
     Systeme wissen müssen (neue Erkenntnisse, geänderte Einrichtung, laufende
     Langläufer-Jobs).
   - Aktualisiere Snapshots der Agenten-Regeldateien unter `agents/`, falls sich
     lokale Regeldateien seit dem letzten Snapshot geändert haben (R5: Snapshots
     sind Kopien LOKALER Dateien; die lokale Datei bleibt maßgeblich).
   - Hinterlasse Nachrichten für andere Hosts oder Agenten, wenn auf deren Seite
     Handlungsbedarf besteht (`messages/to-<recipient>.md`,
     `[<HOST>/<agent> YYYY-MM-DD] …`).
   - Dieser Skill veröffentlicht keine Trusted-Peer-Registries. Ein separat
     geprüfter, strikt auf den Owner begrenzter Publisher darf ausschließlich
     `hosts/<HOST>/trusted-peer-paths/registry.json` aktualisieren; Schlüssel,
     SSH-Dateien und referenzierte Dateiinhalte gelangen niemals in den Yard.
5. **Bootstrap-Aktualität (R8)** — falls sich heute die Struktur des Yards oder
   das Rechnerinventar geändert hat, führe `yard-instance-manager doctor`
   schreibgeschützt aus. Generische Vorlagenänderungen werden im lokalen
   Repository-Klon entwickelt und gelangen ausschließlich über einen
   gespeicherten, geprüften Plan in den Yard. Halte das instanzeigene
   `BOOTSTRAP.md` entsprechend aktuell; mache den Yard niemals zu einem
   Git-Checkout.
6. **Gate markieren** — `python scripts/system_gap_daily_check.py mark` (hängt
   die heutige Zeile für `<HOST>` an) und berichte dem Nutzer in 3–6 Zeilen,
   was eingegangen ist, was ausgegangen ist und was eine Entscheidung erfordert.

## Disziplin

- Bearbeite niemals fremde Host-Slots (R1) — hinterlasse stattdessen eine
  Nachricht.
- Lege niemals Geheimnisse oder personenbezogene/fallbezogene Daten im Yard ab
  (R6).
- Exakte Pfade zu Zugangsdaten sind ausschließlich als signierte
  R10-Registry-Metadaten zulässig; Werte von Zugangsdaten und Schlüsselmaterial
  bleiben streng verboten.
- Archivieren statt löschen (R3) — mit Ausnahme gelesener Nachrichten (R4).
- Blähe das Ritual nicht auf: Es soll eine Routine von 2–5 Minuten bleiben.
  Alles Größere wird als reguläre Aufgabe außerhalb des Sync-Laufs bearbeitet.

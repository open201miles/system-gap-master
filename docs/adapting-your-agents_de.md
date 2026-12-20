# Agenten an den Yard anbinden

[English](adapting-your-agents.md) | [Deutsch](adapting-your-agents_de.md)

`system-gap-master` besteht aus klaren Konventionen und einem kompakten
Gate-Skript; die eigentliche Arbeit erledigen die Agenten, die du betreibst.
Die Anbindung erfolgt an drei Stellen.

## 1. Abschnitt in der Regeldatei (alle Agenten)

Ergänze in der Agenten-Regeldatei jedes Rechners (`CLAUDE.md`, `AGENTS.md`,
`GEMINI.md`, `.codex/GPT.md`, …) einen Abschnitt wie diesen — passe Pfade und
Rechnernamen entsprechend an:

```markdown
## Rechnerübergreifender Sync (system-gap-master)

- Yard: <Pfad zu deinem synchronisierten Ordner>   ·   Slot dieses Rechners: hosts/<HOST>/
- Regeln: SYNC_PROTOCOL.md im Yard. Slot-Regel: schreibe nur in den eigenen Slot +
  agents/ + messages/; bearbeite niemals fremde Slots. Keine Geheimnisse im Yard.
- Führe einmal täglich das Sync-Ritual aus (system-gap-master SKILL_de.md / SKILL.md):
  Gate über `python <repo>/scripts/system_gap_daily_check.py check|mark`
  (oder Umgebungsvariable SYSTEM_GAP_MASTER_DIR). Lies messages/to-<HOST>.md und
  messages/to-<agent>.md und lösche gelesene Einträge nach der Verarbeitung.
```

## 2. Erinnerung beim Sitzungsstart (optional, empfohlen)

Binde das Gate in den Session-Start-Hook deines Agenten ein, damit die
Erinnerung höchstens einmal täglich ausgelöst wird. Beispiel für Claude Code
(`~/.claude/settings.json`):

```json
{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python <path-to-repo>/scripts/system_gap_daily_check.py check --dir <path-to-yard>"
          }
        ]
      }
    ]
  }
}
```

Das Skript beendet sich mit Exit `0` und einer stillen Statusmeldung, wenn der
heutige Sync bereits erledigt ist (oder die Gate-Datei noch nicht existiert),
und gibt eine dezente Erinnerung aus, sobald der Sync fällig ist. Für andere
Agenten funktioniert jeder beliebige „Befehl beim Sitzungsstart ausführen“-
Mechanismus identisch; eine Zeile im Shell-Profil ist ein solider
Low-Tech-Fallback.

## 3. Konkrete Einrichtungsbeispiele je Agentenfamilie

### A. Claude Code (Anthropic-Familie)

1. **Globale/lokale Regeldatei (`CLAUDE.md`):**
   ```markdown
   ## System Gap Master (Rechnerübergreifender Sync)
   - Yard-Pfad: `<SYNC_DIR>`
   - Host-Slot: `hosts/<HOST>/`
   - Tages-Gate: Führe beim Sitzungsstart `python <LOCAL_REPO>/scripts/system_gap_daily_check.py check` aus.
   ```

2. **SessionStart-Hook (`~/.claude/settings.json`):**
   ```json
   {
     "hooks": {
       "SessionStart": [
         {
           "hooks": [
             {
               "type": "command",
               "command": "python <LOCAL_REPO>/scripts/system_gap_daily_check.py check"
             }
           ]
         }
       ]
     }
   }
   ```

3. **Skill-Installation:**
   Kopiere `SKILL_de.md` bzw. `SKILL.md` nach
   `~/.claude/skills/system-gap-master/SKILL.md`, um das Ritual per
   `/system-gap-master` aufzurufen.

---

### B. Codex CLI & Codex Desktop (OpenAI-Familie)

1. **Globale Anweisungsdatei (`<HOME>/CLAUDE.md` oder `.codex/GPT.md`):**
   ```markdown
   ## System Gap Sync Protocol
   - Tagesstatus prüfen: `python <LOCAL_REPO>/scripts/system_gap_daily_check.py check`
   - Posteingang lesen: `messages/to-codex.md` und `messages/to-<HOST>.md`.
   - Zustands-Snapshot unter `hosts/<HOST>/STATE.md` aktualisieren.
   ```

2. **Start-Gate für Automationen:**
   Konfiguriere `safe-start-for-codex` oder `.codex/config.toml` so, dass
   `system_gap_daily_check.py check` vor dem Start geplanter Aufgaben ausgeführt
   wird.

---

### C. Gemini / Antigravity (Google- / AGY-Familie)

1. **System-Prompt / Nutzerregeln (`GEMINI.md` / `user_rules`):**
   ```markdown
   ## Cross-Machine Sync Rule
   - Sync-Yard: `<SYNC_DIR>`
   - Prüfe das Tages-Gate über `system_gap_daily_check.py check`.
   - Ist der Sync fällig, lies Nachrichten in `messages/to-gemini.md` und aktualisiere `hosts/<HOST>/STATE.md`.
   ```

2. **Launcher / Startskript (`START-AGY.bat`):**
   ```cmd
   @echo off
   python <LOCAL_REPO>\scripts\system_gap_daily_check.py check
   agy chat
   ```

---

### D. Eigene Python-Skripte & Subagenten-Frameworks

1. **Integration über die Python-API:**
   ```python
   from pathlib import Path
   from system_gap_daily_check import check_sync_due, mark_sync_done

   yard_dir = Path("<SYNC_DIR>")
   if check_sync_due(yard_dir):
       print("Daily sync is due. Processing inbox...")
       # Perform sync tasks
       mark_sync_done(yard_dir)
   ```

---

## Hinweis für mehrere Agenten auf demselben Rechner

Laufen mehrere Agenten auf DEMSELBEN Rechner, teilen sie sich den Host-Slot und
das Tages-Gate (ein Sync pro Tag und Rechner — welcher Agent zuerst startet,
führt ihn aus). Agentenspezifische Nachrichtenkanäle (`messages/to-<agent>.md`)
halten ihre Postfächer dennoch sauber getrennt.

Für die Konfliktkopien-Wartung können alle Desktop-Agenten-Apps die
anbieterneutrale Aufgabe aus
`system_gap_master/yard_template/runners/desktop-agent/conflict-copy-reconciler.task.json`
erhalten, jedoch ist für ein gegebenes Host-/Root-Paar immer nur genau eine App
der mutierende Owner. Alle übrigen Apps laufen als Observer, die bereinigte
Receipts prüfen und bei Bedarf eine richtliniengesteuerte Übernahme anfordern
können. Observer führen ausschließlich den `plan`-Befehl aus; die Engine weist
jede Mutation ab, sobald die Konfiguration `observer` vorgibt. Alle Apps eines
Host-/Root-Paares nutzen dasselbe geschützte hostlokale Konfigurations- und
Zustandsverzeichnis, damit der pfadabgeleitete Lease geteilt wird. Registriere
Automationen ausschließlich über die unterstützte native UI/API des jeweiligen
Anbieters. Eine private Automations-Registry-Datei ist keine öffentliche API und
darf zur Einrichtung nicht direkt editiert werden.

## Trusted-Peer-Pfadregistries

Agenten dürfen eine vorab autorisierte R10-Registry validieren und einen
transferfreien Vorbereitungsbeleg erstellen. Dies ist eine reine
Metadaten-Vorprüfung und keine SFTP-Aktivierung:

```markdown
## Trusted-Peer-Pfade

- Lokale Vertrauenskonfiguration: <HOST_LOCAL_CONFIG_OUTSIDE_THE_YARD>
- Fremde Hosts ausschließlich über `trusted-peer-paths validate|list|resolve` lesen.
- `pull-plan` prüfen; der Beleg ist niemals direkt ausführbar und kontaktiert keinen Peer.
- Niemals Peer-, Pfad-, Pin-, Ablauf- oder Ziel-Gates umgehen. Prüfung abgetrennter
  Signaturen, SSH-ACLs/Authentifizierung, Routenwahl und jeder Executor bleiben
  getrennte Aktivierungs-Gates.
- SQLite/`-wal`/`-shm` dient nur der Erkennung (Discovery) und nutzt ausnahmslos
  `sqlite-transit-sync` über `db-transit/<namespace>`.
```

Diese CLI veröffentlicht nichts und schreibt keinen Slot. Ein separat geprüfter,
auf den Owner beschränkter Publisher liegt außerhalb dieser Fähigkeit.
Authentifizierungsmaterial und referenzierte Inhalte verbleiben hostlokal und
werden von der Vorprüfung niemals gelesen. Die Registry enthält ausschließlich
exakte Pfadmetadaten, Endpunktangaben, Pins und zulässige Peer-IDs.
Vollständige Einrichtung und Bedrohungsmodell:
[`trusted-peer-path-registry_de.md`](trusted-peer-path-registry_de.md)
([EN](trusted-peer-path-registry.md)).

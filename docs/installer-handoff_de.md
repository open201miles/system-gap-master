# Schreibgeschützter Installer-Partner-Handoff

[English](installer-handoff.md) | [Deutsch](installer-handoff_de.md)

`yard-instance-manager installer-handoff` exportiert
`system-gap.installer-export.v1` nach `stdout`. Die darin enthaltenen Objekte
`handoff` und `sync_evidence` bilden die kanonischen Partner-Eingaben für den
Installer. Es werden weder Quell-, Yard- oder Zielpfade verändert noch
Genehmigungen oder Berechtigungen (Grants) geschrieben.

Pflichtoptionen: `--yard-root`, `--profile-path`, `--profile-sha256`,
`--observation-path`, `--observation-sha256`, `--target-host`,
`--inventory-host`. Über `--template-root` lässt sich optional die kanonische
Yard-Vorlage wählen. Das Profil muss das native `ellmos.system.v1`-BACH-Produkt
sein. Der erste Beobachtungsadapter akzeptiert ausschließlich das Schema
`codex.bach.deployment-observation.v1` mit passendem Ziel-Host, unveränderlichem
BACH-Commit und einem Zeitstempel, der höchstens 24 Stunden alt ist (mit fünf
Minuten Zukunftstoleranz).

Der Exporter verifiziert die exakten Eingabebytes und die Identität.
Laufzeitfakten bleiben der externen Beobachtung zugeordnet; der Exporter führt
weder eigene Laufzeitproben noch eine Signaturprüfung durch. Die lokale
Yard-Inventur liest ausschließlich Top-Level-Metadaten sowie die öffentliche
Vorlage und niemals private Dateiinhalte des Yards. Exportiert werden lediglich
Zusammenfassung und Hash. Inventur-Host und Partner-Ziel-Host sind getrennte
Rollen, und eine lokale Inventur verifiziert keinen entfernten Yard. Unerwartete
Felder der Beobachtungsdatei werden nicht übernommen. Quellverweise und
SHA-256-Pins von Profil und Beobachtung bleiben überprüfbar erhalten.

Jedes Objekt wird mit dem nativen kanonischen Digest-Helfer gehasht. Diese
Hashes sind Integritätsbindungen, keine Autoritätsnachweise. Eine separate
Eigentümerfreigabe, ein extern signierter Capability-Grant, die tatsächliche
Quellauflösung sowie sämtliche regulären Mutationsprüfungen des
Installers/Ocean-Kerns bleiben zwingend erforderlich. Diese Ausgabe behauptet
weder ein Audit-`PASS` noch eine Übernahme durch einen Decision-Writer oder eine
vollständige Laufzeitkomposition.

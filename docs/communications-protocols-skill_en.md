---
name: communications-protocols
description: Cross-machine communication protocols for multi-agent collaboration (Ping-Pong, agent-beam, listeners). Use when orders, responses, or agent workflows need to bridge cloud-sync latency across a shared sync yard.
---

[English](communications-protocols-skill_en.md) | [Deutsch](communications-protocols-skill.md)

# communications-protocols-skill

Protocols for coordinating multiple agents across different hosts via the shared
sync yard. The yard is a transport medium, not a workspace: write only to your
own slot, read from peer slots, and emit receipts for every action. The core
rules in [`../PROTOCOL.md`](../PROTOCOL.md) ([DE](../PROTOCOL_de.md)) apply
unconditionally (Slot Rule R1, No-Secrets R6).

## Subchapter 1: Ping-Pong

**Definition.** Two or more workers (agents running on distinct hosts) bridge
cloud-synchronization latency using **staggered cron schedules**: each worker
periodically scans the yard for new orders addressed to itself, executes them,
and writes back its response receipt plus any follow-up orders for its peer.
The Ping-Pong loop emerges because each side builds upon the peer's latest
verified state — Order → Scan → Execution → Response → Scan → Next Step.

**When to use.** Whenever a work package spans two hosts (for example bilateral
verification, mirror setup, or a two-host pilot) and no direct interactive link
exists between the agents.

### Reference evidence (first production deployment)

Trusted-peer rollout `HOST-A` ↔ `HOST-B`, 2026-07-31
(`agent@HOST-A`, `agent@HOST-B`):

- Order placed in peer slot: `.SYNC/laptop/AUFTRAG_TRUSTED_PEER_HOST-B_2026-07-31.md`
- Staggered scans: both sides on a 15-minute cron cadence (one side offset to
  minutes 7/22/37/52 — avoiding top-of-hour and half-hour load spikes).
- Ping-Pong sequence: Order → Registry response (`.SYNC/hosts/HOST-B/…`) →
  bilateral key authorization → cross-checks → diagnostic deltas
  (`DELTA*`/`DELTA-ANTWORT*` in `.SYNC/laptop/`) → cooperative root-cause analysis.
- Receipts: `.SYNC/workstation/AGENT_TRUSTED_PEER_*_2026-07-31.md`.

### Rules

1. **Slot discipline:** Every worker writes exclusively to its own slot; orders
   addressed to other hosts are discrete order files placed in the recipient's
   designated drop zone (e.g. `.SYNC/<peer-slot>/AUFTRAG_*.md`). Never overwrite
   foreign state files.
2. **Scan offset:** Offset cron schedules away from peak minutes `0` and `30`
   (for example `7/22/37/52`). Multiple workers sharing one yard follow the
   same offset discipline without assuming exact clock synchrony.
3. **Mandatory receipts:** Every action triggered by a scan emits a verifiable
   receipt in the worker's own slot (scope, findings, commands, outcome,
   explicit non-claims). Never claim completion without a file receipt.
4. **Idempotency:** Every scan must handle the "already completed" state cleanly
   (existing registry, already authorized key). Never execute twice or blindly
   rewrite unchanged artifacts.
5. **Fail-closed verification:** Writes to locked or ACL-restricted files can
   fail silently — NEVER claim success from your own stdout log alone; verify
   via readback of the target file (lesson learned: `Add-Content` against a
   read-only ACL on 2026-07-31). Always verify against the real endpoint
   (`ssh-keyscan` rather than trusting registry text, `ssh-keygen -lf` rather
   than visual string inspection).
6. **Zero secrets:** Store only public keys, fingerprints, paths and receipts
   in the yard. No credential values, no private keys, no raw session or prompt
   dumps.
7. **Idle Ping-Pong ticks:** A scan finding nothing new costs at most a single
   compact log line. Workers never "push" peers for immediate replies; the
   cadence carries the workflow.
8. **Cooperative fault diagnosis:** Failures are reported as structured deltas
   containing hypothesis + counter-probe (evidence: `DELTA-ANTWORT…` on
   2026-07-31, where the peer's root-cause analysis proved sharper than the
   originating host's). Requesting an independent second opinion is a first-class
   Ping-Pong step.

### Anti-patterns

- "Fire-and-forget" orders with no scanning peer (Ping-Pong requires two clocks).
- Expecting synchronous replies: cloud-sync plus cron latency is part of the
  design; urgent low-latency triggers belong in `agent-beam` (see below).
- Mutating foreign status files directly instead of dropping discrete order
  files.
- **Filtering scan patterns by filename date substrings** (e.g. `*2026-08*`):
  detect new items exclusively via type prefixes (`AUFTRAG_*`, `DELTA_*`) and
  **file modification timestamps / processed-receipt ledgers**, never via date
  substrings in filenames — otherwise valid orders straddling midnight or a
  month boundary are missed (lesson learned 2026-08-01: ~85 min delay because a
  `2026-07-31` order fell outside a `2026-08` filename glob).

### Cadence control: activation and cooldown mechanics (v2, 2026-07-31)

Ping-Pong cadences are **dynamic, not static**. Two complementary mechanisms —
mutual instruction and self-tuning — keep active matches responsive and idle
periods cheap.

**Mechanism A — mutual instruction (`match` / `pause`).**

- **Match start foreseeable** (multiple back-and-forth rounds expected, such as
  a two-host pilot or active troubleshooting): include an explicit cadence
  instruction in the order or delta to sharpen the peer's scan interval (e.g. to
  15 minutes). Format: `CADENCE: match 15m`.
- **Extended local solo work foreseeable:** send a pause instruction stepping
  the cadence down to 1 hour, then to 2 hours after 3 consecutive empty scans
  (`CADENCE: pause 1h -> 2h after 3 empty`).
- Any worker applying a cadence change confirms its new active interval in its
  next delta receipt (the readback principle applies to clocks as well).

**Mechanism B — self-tuning (autonomous activation / cooldown).**

- **Activation:** As soon as a Ping-Pong cron picks up a new actionable order,
  it sharpens its own window **immediately to 15 minutes**.
- **Cooldown ladder:** 4 consecutive empty runs → 30 minutes; 2 further empty
  runs → 1 hour; thereafter double on each empty streak (`2 h`, `4 h`, `8 h`) up
  to a **24-hour ceiling** (never longer).
- **State persistence:** The empty-run counter lives in a small host-local state
  file owned by the worker (e.g. `pingpong-cron-state.json`) updated on each
  tick. A cadence transition replaces the scheduled interval while preserving
  the counter state.
- **The yard remains authoritative:** Cadence tuning adjusts response latency
  only, never governance rules (slot discipline, mandatory receipts, no-secrets).

**Channel 2 — mutual wake messages (`WAKE`).**

Regardless of the current cadence, either side may drop a lightweight wake hint
into the peer's slot (`WAKE: <reason>`) prompting the peer to trigger an
**immediate** scan on its next check without waiting out a long cooldown. `WAKE`
is an attention hint, never an authorization override: scope, authority and
safety boundaries remain strictly governed by the underlying order. Wake notes
follow delete-after-read discipline.

**Fail-safe:** If cadence peers lose contact across multiple sharpened periods,
fall back to the standard 48-hour vacancy rule of the sync system rather than
emitting an escalating flood of wake messages.

## Subchapter 2: agent-beam (Draft, not yet active)

**Concept.** For urgent work: instead of a passive text note alone, a package
consisting of prompt + starter script (e.g. `.bat`/`.ps1`) is delivered to the
peer drop zone. A watcher on the receiving host detects the package and
**launches a dedicated local agent run** — the agent "lands" with its brief and
begins immediately.

**Open design gates (must be resolved before any implementation):**

- Signature & trust anchor: accept only cryptographically signed starters from
  authorized peers anchored in the trusted-peer registry (host-key pins).
- Execution sandbox: never execute foreign scripts directly without a local
  quarantine and explicit verification gate.
- Return channel: the beamed agent writes its completion receipt strictly into
  ITS OWN host slot; the sender verifies via normal yard scan.
- Coexistence with Ping-Pong: `agent-beam` does not replace scheduled cadences;
  it fast-tracks explicitly prioritized urgent packages only.

**Status:** Concept phase. No production use without a dedicated security
contract and explicit user approval.

## Subchapter 3: listeners / ear-to-ear-listening (Draft, not yet active)

**Concept.** Automated file listeners watch specific trigger patterns in the
yard (file arrivals, naming prefixes, flag files) and invoke local agent handlers
on the target host. "Ear-to-ear": each host's listener watches the inbound ear
(inbox slot) addressed to it.

**Proposed trigger classes:**

- `TRIGGER_<target>_<kind>_<date>.flag` inside the target's inbox slot
  (explicit, auditable)
- Arrival of new `AUFTRAG_*` order files (replaces pure cron polling for
  low-latency tasks)
- Registry updates (e.g. new trusted-peer entries → read-only verification run)

**Open design gates:**

- Sync debouncing: cloud-sync clients materialize files incrementally; listeners
  must detect completed writes reliably (e.g. companion `.done` marker or atomic
  rename).
- Abuse prevention: listeners never spawn agents from unverified triggers;
  enforce strict per-slot trigger allowlists.
- Relationship to `agent-beam`: listeners provide the local watcher
  infrastructure, while `agent-beam` defines the signed package format —
  designed together, gated independently.

**Status:** Concept phase. No production use without a dedicated security
contract and explicit user approval.

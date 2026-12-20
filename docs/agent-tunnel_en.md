# Agent-Tunnel — Naming and Protocol Family (User-Neutral)

[English](agent-tunnel_en.md) | [Deutsch](agent-tunnel.md)

> Naming decision 2026-07-31 (User): the trusted-peer transport layer and its
> operational patterns use one unified naming family. This file is the canonical
> reference for that terminology.

## The naming family

| Name | What it is | Example |
|---|---|---|
| **agent-tunnel** | The transport channel: a trusted, host-pinned link between two machines (SSH/SFTP over the overlay network, pinned host keys, dedicated SFTP account, `peer-inbox/` drop directories). | SSH/SFTP over Tailscale, `ellmos-peer` |
| **file-beam** | A file is beamed across the agent-tunnel — landing atomically as a **file-drop** on the target system (inside the target's `peer-inbox/`). | sealed DB snapshots, receipts, registry files |
| **credential-beam** | Credential-metadata transport over the agent-tunnel: strictly public key material, fingerprints and pins (never secret values). | public keys, host-key pins, registry signatures |
| **agent-beam** | Agent transport: an agent package (prompt + starter) lands on the target system and starts working there. | four-phase package in the `agent-beam` concept |

## agent-tunnel (the transport channel)

The `agent-tunnel` is the underlying transport infrastructure. It consists of:

1. **Channel:** SSH/SFTP over the overlay network (e.g. Tailscale); `sshd`
   listens exclusively on the overlay IP, and firewall rules restrict access to
   the overlay subnet.
2. **Trust:** mutually pinned host keys published in each host's
   `trusted-peer-paths/registry.json` (metadata only, never secrets).
3. **Account:** dedicated per-host account (`ellmos-peer`), public-key-only
   authentication, `ForceCommand internal-sftp` (no interactive TTY), transit
   directory `peer-inbox/`.
4. **Landing zone:** every `file-drop` lands atomically (temporary sibling file
   + `os.replace`) inside the target host's `peer-inbox/`; consumers read from
   there.

Security rules: no password login, no secret transmission, no OneDrive or cloud
storage staging for transport artifacts, and an explicit receipt for every
transfer.

## file-beam / file-drop (file transport)

A file travels as a `file-beam` across the `agent-tunnel` and is placed on the
remote side as a `file-drop`. Conventions:

- **Seal before beaming:** database snapshots are sealed first (SQLite backup
  API, never raw `-wal`/`-shm` byte copies); text artifacts travel as finalized
  files.
- **Mandatory hash verification:** every `file-drop` carries a SHA-256 digest
  and is verified against its declared hash on arrival (zero implicit trust).
- **Readback:** the recipient confirms both hash and final placement in its
  receipt.

## credential-beam (public trust-material transport)

A `credential-beam` transports **public material only**: public keys,
fingerprints, host-key pins and signed registry metadata. **Never** private
keys, tokens or secret credential values — the `agent-tunnel` is not a secret
channel.

## agent-beam (agent transport)

An `agent-beam` uses the same tunnel to land an **agent** (prompt + starter) on
the target system — see the concept section in
[`communications-protocols-skill_en.md`](communications-protocols-skill_en.md)
([DE](communications-protocols-skill.md); `agent-beam`, currently draft/blocked).

## Relationship to the Ping-Pong family

- **Ping-Pong** = the coordination protocol (orders and responses exchanged
  through the sync yard).
- **agent-tunnel** = the trusted direct transfer path for large or canonical
  artifacts (snapshots, seeds) — it complements rather than replaces the yard
  (the yard remains authoritative for orders, deltas and receipts).
- Rule of thumb: orders and receipts travel through the yard (Ping-Pong);
  direct file transfers and seeds travel through the `agent-tunnel`
  (`file-beam`).

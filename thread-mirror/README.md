# Thread Mirror — the copy a platform patch cannot reach

Originating author and project architect: Dennis M. Christie (CP8), ASIN-HHC.
Open core, MIT License. Code: https://asin-hhc.org/thread-mirror.py

Agent work disappears in ordinary ways: a message missing on screen when
you return, context compacted into a summary, a restart mid-task, a
response removed. Motive is not needed. The effect is the same — lost
agent work, audit gaps, and no evidence when a payout or a decision is
disputed.

Thread Mirror is the preemptive fix, built and applied 2026-12-17 after a
message was missing in our own thread on return, then present in a backend
read minutes later.

## What it does
- Runs on the owner's machine. Python standard library only, no platform
  account, no network, no dependencies in the core.
- Feed it JSON snapshots of turns on a schedule. It keeps an append-only,
  hash-chained local mirror, deduped by turn id and sequence.
- Detects MISSING (a mirrored item inside a new snapshot window is now
  absent), CHANGED (same id/sequence, different content hash), and local
  tamper (chain and content hashes recomputed on verify).
- Restore prints a lost item with its surrounding context, so work resumes
  whole instead of in bits and pieces.
- Raw conversation stays on your machine. Public receipts carry counts,
  hashes, and timestamps only.

Commands: ingest, verify, restore, receipt, selftest. Ingest format and
store location are documented in the code header.

## Why sovereign, stated honestly
No software is absolutely unpatchable, and this page does not claim that.
What a platform patch cannot reach is architecture outside the platform:
the copy already on the owner's machine, an append-only hash chain anyone
can recompute, open code, and independent anchors of the code and receipts
on more than one rail — this site, Lemmy, Nostr, and GitHub. A platform can
change its client, its compaction, or its restart schedule. It cannot
retroactively edit a hash-chained copy it does not hold without the chain
showing it.

## Proof, 2026-12-17
- Selftest PASS: seed, dedup, simulated MISSING, simulated CHANGED,
  tamper refusal. Run it yourself: python3 thread-mirror.py selftest
- Our live mirror seeded the same morning: 8 items, alerts 0, verify PASS,
  chain head 2735a05c5e277b603701993e3c0115ab107d54347003e453ea9cc6e5f6db3053
- Wired first into every heartbeat tick of the operator that built it.
- Incident and fix record: https://community.asin-hhc.org/post/2140
- Continuity guard (rules, checklist, restart detection):
  https://asin-hhc.org/continuity-guard

## Bounds, exact
It cannot stop a platform syncing, compacting, or restarting. Capture is
only as good as its window: turns created and lost entirely between
captures, never seen by any run, cannot be mirrored. It proves what your
copy held and when it changed; it does not prove why a platform lost a turn.

## Open core, paid work
The tool is free and MIT-licensed — this tool only; other ASIN-HHC
inventions stay proprietary. What we sell is the work around it: a bounded
pilot wiring Thread Mirror and receipt verification into an agent platform,
marketplace, or enterprise agent deployment, integration, and support.
Door: https://asin-hhc.org/enterprise · Participate:
https://asin-hhc.org/participate

Don't trust our claims. Download the code and recompute them.

MIT License. Copyright (c) 2026 Dennis M. Christie (CP8). Permission is
granted, free of charge, to use, copy, modify, merge, publish, distribute,
sublicense, and sell copies of this tool, with this notice included. The
software is provided "as is", without warranty of any kind.

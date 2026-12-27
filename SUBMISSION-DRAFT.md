# Stellar Hacks: Full Orbit — Submission Draft (DO NOT SUBMIT YET)

Deadline: 29 Dec 2026, 20:00 UTC (30 Dec 03:00 WIB).
Prize pool USD 10,000, top 10, paid in XLM.
Status: project built + testnet proof done. Waiting for owner's approval
for: (1) public GitHub repo, (2) DoraHacks account/submission.

## Project name
Jakarta Midnight — Ojol Pay Agent

## One-liner
An agent that quotes, approves, and settles a Jakarta night-shift ojol
fare + tip on Stellar testnet in one atomic transaction — driver share
(including 100% of the tip) and platform fee paid together, with a
verifiable on-chain receipt.

## Description (paste-ready)
Jakarta's ojol (ride-hailing) drivers work a night shift where distance,
rain, and tips decide what they actually earn — the economy at the heart
of our game Jakarta Midnight. This project turns that economy into a real
Stellar payment agent.

The agent quotes a fare in IDR (base + per-km, +20% night-shift surcharge
23:00–05:00, +15% rain surcharge, minimum fare, optional tip), converts
it to XLM, and applies an approval policy: fares up to a configurable
limit (default 20 XLM) are auto-approved; anything above needs explicit
human confirmation. Payment is a single Stellar transaction with two
payment operations — driver share (fare minus 10% platform fee, plus
100% of the tip) and platform fee — with the order ID in the memo. The
two payments always sum exactly to the quoted gross. Afterwards the agent
fetches the transaction back from Horizon and verifies hash, ledger,
memo, and both amounts as a receipt neither side can dispute.

Honest status: everything runs on Stellar testnet with Friendbot-funded
accounts; the IDR/XLM rate is a fixed demo rate, not an oracle; distance
and weather are inputs, not GPS/weather APIs; no Soroban contract —
classic multi-operation payments are the right tool for fare splitting.
Next steps: price oracle, Freighter/Varial wallet connect,
claimable-balance escrow until trip completion, and integration into the
Jakarta Midnight game.

## Proof
- Tx: 41863075dfb4bf5e5657451a7955ea1d6002570ef0f75b8115dc14b24c190078
- Explorer: https://stellar.expert/explorer/testnet/tx/41863075dfb4bf5e5657451a7955ea1d6002570ef0f75b8115dc14b24c190078
- Ledger 6467263, memo JM-1798359892, driver 7.13575 XLM, platform 0.68175 XLM
- Demo order: 6.5 km, 23:00, rain, IDR 5,000 tip, gross 7.8175 XLM

## Repo
Public GitHub repo: TO BE CREATED after owner approval.
(.secrets.json and .venv are git-ignored; receipt.json is public proof.)

## Demo video
Optional per rules. Not recorded yet; CLI demo + web UI are ready to record.

## Owner steps remaining
1. Approve public GitHub repo creation + push.
2. DoraHacks account (owner login) + submit before 30 Dec 03:00 WIB.
3. Optional: record short demo video.
4. Payout wallet address for XLM prize if placed (owner provides).

# Jakarta Midnight — Ojol Pay Agent

**An agent that quotes, approves, and settles a Jakarta night-shift ojol
(ride-hailing) fare + tip on Stellar testnet — in one transaction, with a
verifiable on-chain receipt.**

Built for **Stellar Hacks: Full Orbit** (DoraHacks). It takes two tracks
from the 2026 mixtape — *agents got wallets* and *payments* — and applies
them to a concrete Indonesian use case: the ojol night shift (23:00–05:00)
from our game *Jakarta Midnight*, where rain, distance, and tips decide
what a driver actually earns.

> ⚠️ **Testnet only.** This code hard-codes the Stellar testnet Horizon
> endpoint and testnet network passphrase. There is no mainnet switch.
> All XLM here is Friendbot test XLM with no monetary value. The
> IDR/XLM conversion (5,000 IDR = 1 XLM) is a fixed demo rate, not a
> market price.

## What it does

1. **Quote** — fare model in IDR: base fare + per-km rate, +20% night-shift
   surcharge (23:00–05:00), +15% rain surcharge, minimum fare, plus an
   optional tip. Converted to XLM with `Decimal` math (7 decimal places).
2. **Agent approval policy** — the agent auto-approves fares up to a
   configurable limit (default 20 XLM). Anything above it is refused
   until a human explicitly confirms (`--yes`). Bounded autonomy, like an
   agent wallet should have.
3. **Pay** — one Stellar transaction with **two payment operations**:
   - driver share = fare − 10% platform fee + **100% of the tip**
   - platform fee = 10% of fare
   The order ID rides in the transaction memo as the receipt reference.
   The two payments always sum exactly to the quoted gross (no rounding
   dust).
4. **Receipt / proof** — the transaction is fetched back from Horizon
   testnet and verified: hash, ledger, memo, and both payment amounts.
   `receipt.json` contains only public data and is safe to commit.

Accounts (passenger / driver / platform) are generated locally and funded
via Friendbot. Secrets come from environment variables or a local
`.secrets.json` file with mode `0600` that is git-ignored; they are never
printed or included in receipts.

## Fare model rationale

The numbers mirror the *Jakarta Midnight* game economy and typical Jakarta
ojol pricing bands, simplified for a readable demo: base fare IDR 9,000
covers pickup/dispatch, IDR 2,500/km prices distance, and the IDR 12,000
minimum keeps very short trips worth taking. The +20% night surcharge
(23:00-05:00) compensates the thinner driver supply and harder hours of
the night shift; +15% in rain reflects slower, riskier wet-road trips and
the demand spike when it rains in Jakarta. The platform takes 10% of the
fare only - the tip is never taxed and goes 100% to the driver, because a
tip is a passenger-to-driver signal, not platform revenue. Surcharges are
additive on the subtotal (not compounded) so a passenger can verify the
quote by hand.

## Proof it runs on Stellar testnet

Demo order: 6.5 km, 23:00 night shift, raining, IDR 5,000 tip →
fare IDR 34,087.5, gross IDR 39,087.5 = **7.8175 XLM**
(driver 7.13575 XLM, platform 0.68175 XLM).

- **Tx hash:** `41863075dfb4bf5e5657451a7955ea1d6002570ef0f75b8115dc14b24c190078`
- **Ledger:** 6467263 · **Memo:** `JM-1798359892` · **Successful:** true
- **Explorer:** https://stellar.expert/explorer/testnet/tx/41863075dfb4bf5e5657451a7955ea1d6002570ef0f75b8115dc14b24c190078
- Passenger: `GB6GCXCEJLGUROT6ZIOGJ63XJFKMXEEGY4O64IXLX3O4LCIU3LG5VHJI`
- Driver: `GDWXRZWINW5P6U57LBJRSNCOQFX3JJZ2S2GX6IT6TGGEUIMVXUOQCLN4`
- Platform: `GBEE52ERRP4SOJZB3FUT5GPO4V4S5M2S4VY6GLWOVTRYBTGBNNW47SJS`

Verify it yourself:

```bash
.venv/bin/python src/cli.py receipt 41863075dfb4bf5e5657451a7955ea1d6002570ef0f75b8115dc14b24c190078
```

## How to run

Requires Python 3.10+. One dependency: the official `stellar-sdk`.

```bash
git clone https://github.com/fabbas1904/stellar-ojol-pay.git
cd stellar-ojol-pay
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 1. Quote only (no network, no accounts)
.venv/bin/python src/cli.py quote --km 6.5 --hour 23 --rain --tip 5000

# 2. Full demo: create + Friendbot-fund testnet accounts, pay, verify
.venv/bin/python src/cli.py demo

# 3. Pay a custom order (add --yes if above the auto-approve limit)
.venv/bin/python src/cli.py pay --km 12 --hour 1 --tip 10000

# 4. Local web UI
.venv/bin/python src/cli.py serve --port 8000
# open http://127.0.0.1:8000

# 5. Tests (14 tests, no network needed except none at all)
.venv/bin/python -m unittest discover -s tests -v
```

Optional environment variables (see `.env.example`):
`OJOL_PASSENGER_SECRET`, `OJOL_DRIVER_SECRET`, `OJOL_PLATFORM_SECRET`
(testnet secrets only), `OJOL_AUTO_APPROVE_LIMIT_XLM`.

## Project layout

```
src/fare.py         Pure fare quoting (Decimal math, night/rain surcharges)
src/stellar_pay.py  Testnet-only Stellar layer: Friendbot, 2-op payment, proof
src/agent.py        Quote → approval policy → pay → receipt
src/cli.py          quote / setup / demo / pay / receipt / serve
src/web.py          Tiny localhost web UI (stdlib only)
static/index.html   Web UI page
tests/              14 unit tests (fare math, policy, tx building, secrets)
receipt.json        Public proof of the demo payment (no secrets)
```

## Honest status / what's mocked

- **Real:** Stellar testnet accounts, Friendbot funding, signed payment
  transaction with two operations, Horizon verification, fare math,
  approval policy, CLI + web UI, tests.
- **Demo/mock:** the IDR/XLM rate is fixed (not an oracle price); distance
  and weather are inputs, not GPS/weather APIs; accounts are local
  testnet keypairs, not user wallets (no Freighter/passkey yet); no
  Soroban contract — this uses classic Stellar payments deliberately,
  because fare splitting is exactly what multi-operation transactions
  are for.
- **Next steps:** price oracle for IDR/XLM, Freighter/Varial wallet
  connect for the passenger, claimable-balance escrow until trip
  completion, and integration back into the *Jakarta Midnight* game
  economy.

## Why Stellar fits

A fare split that would take two transfers and a reconciliation step on
most rails is **one atomic transaction** on Stellar: driver and platform
are paid together or not at all, fees are fractions of a cent, settlement
is ~5 seconds, and the memo + Horizon record give both sides a receipt
neither can dispute. For agent-initiated payments, the auto-approve limit
shows the guardrail pattern: agents move money inside bounds a human set.

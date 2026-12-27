"""Stellar TESTNET payment layer for the ojol payment agent.

Testnet only. This module refuses to talk to mainnet: the Horizon URL and
network passphrase are hard-coded to testnet, and there is no configuration
switch to change them. Secrets are read from environment variables or a
local 0600 JSON file that is git-ignored; they are never printed, logged,
or included in receipts.
"""
from __future__ import annotations

import json
import os
import stat
import urllib.request
from pathlib import Path

from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder
from stellar_sdk.exceptions import NotFoundError

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"
EXPLORER_TX = "https://stellar.expert/explorer/testnet/tx/{}"

ROOT = Path(__file__).resolve().parent.parent
SECRETS_FILE = ROOT / ".secrets.json"   # git-ignored, mode 0600
RECEIPT_FILE = ROOT / "receipt.json"    # public proof, safe to commit

ROLES = ("passenger", "driver", "platform")
ENV_KEYS = {role: f"OJOL_{role.upper()}_SECRET" for role in ROLES}


def _server() -> Server:
    return Server(HORIZON_TESTNET)


def load_or_create_accounts() -> dict[str, Keypair]:
    """Return testnet keypairs for passenger/driver/platform.

    Priority: environment variables, then the local 0600 secrets file.
    Missing accounts are generated locally and stored in that file.
    """
    stored: dict[str, str] = {}
    if SECRETS_FILE.exists():
        stored = json.loads(SECRETS_FILE.read_text())

    accounts: dict[str, Keypair] = {}
    changed = False
    for role in ROLES:
        secret = os.environ.get(ENV_KEYS[role]) or stored.get(role)
        if secret:
            accounts[role] = Keypair.from_secret(secret)
        else:
            accounts[role] = Keypair.random()
            stored[role] = accounts[role].secret
            changed = True
    if changed:
        SECRETS_FILE.write_text(json.dumps(stored, indent=2))
        os.chmod(SECRETS_FILE, stat.S_IRUSR | stat.S_IWUSR)  # 0600
    return accounts


def account_exists(public_key: str) -> bool:
    try:
        _server().accounts().account_id(public_key).call()
        return True
    except NotFoundError:
        return False


def fund_with_friendbot(public_key: str) -> bool:
    """Fund a testnet account via Friendbot. Returns True if funded now."""
    if account_exists(public_key):
        return False
    url = f"{FRIENDBOT}/?addr={public_key}"
    request = urllib.request.Request(
        url, headers={"User-Agent": "jakarta-midnight-ojol-pay/1.0"})
    with urllib.request.urlopen(request, timeout=30) as resp:
        resp.read()
    return True


def xlm_balance(public_key: str) -> str:
    account = _server().accounts().account_id(public_key).call()
    for balance in account["balances"]:
        if balance["asset_type"] == "native":
            return balance["balance"]
    return "0"


def build_payment_tx(passenger: Keypair, driver_public: str,
                     platform_public: str, driver_xlm: str,
                     platform_xlm: str, order_id: str):
    """Build (but do not submit) one tx with two payment operations:
    driver share (fare minus platform fee, plus 100% of tip) and the
    platform fee. The order id rides in the memo as the receipt reference.
    """
    memo = order_id.encode()
    if len(memo) > 28:
        raise ValueError("order_id memo must be <= 28 bytes")
    server = _server()
    source = server.load_account(passenger.public_key)
    tx = (
        TransactionBuilder(source, Network.TESTNET_NETWORK_PASSPHRASE,
                           base_fee=200)  # 100 stroops per operation
        .append_payment_op(driver_public, Asset.native(), driver_xlm)
        .append_payment_op(platform_public, Asset.native(), platform_xlm)
        .add_text_memo(order_id)
        .set_timeout(120)
        .build()
    )
    tx.sign(passenger)
    return tx


def pay_order(quote_dict: dict, order_id: str) -> dict:
    """Submit the fare+tip split payment on testnet and return a receipt
    containing only public data (no secrets)."""
    accounts = load_or_create_accounts()
    for role in ROLES:
        fund_with_friendbot(accounts[role].public_key)

    tx = build_payment_tx(
        accounts["passenger"], accounts["driver"].public_key,
        accounts["platform"].public_key,
        quote_dict["driver_xlm"], quote_dict["platform_fee_xlm"], order_id)
    response = _server().submit_transaction(tx)

    receipt = {
        "network": "stellar-testnet",
        "order_id": order_id,
        "tx_hash": response["hash"],
        "ledger": response.get("ledger"),
        "explorer_url": EXPLORER_TX.format(response["hash"]),
        "passenger": accounts["passenger"].public_key,
        "driver": accounts["driver"].public_key,
        "platform": accounts["platform"].public_key,
        "quote": quote_dict,
    }
    RECEIPT_FILE.write_text(json.dumps(receipt, indent=2))
    return receipt


def verify_receipt(tx_hash: str) -> dict:
    """Fetch a transaction back from Horizon testnet as payment proof."""
    tx = _server().transactions().transaction(tx_hash).call()
    ops = _server().operations().for_transaction(tx_hash).call()
    payments = [
        {"to": op["to"], "amount_xlm": op["amount"]}
        for op in ops["_embedded"]["records"] if op["type"] == "payment"
    ]
    return {
        "tx_hash": tx["hash"],
        "successful": tx["successful"],
        "ledger": tx["ledger"],
        "memo": tx.get("memo"),
        "created_at": tx["created_at"],
        "payments": payments,
    }
